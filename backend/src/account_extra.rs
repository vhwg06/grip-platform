//! Account-owned, reusable customer data. Never update orders or business memberships here.
use crate::common::{App, Result, Session, bad, notfound, require_member, text_in};
use axum::{Extension, Json, Router, extract::{Path, State}, http::StatusCode, routing::get};
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

#[derive(Serialize, FromRow)]
struct Profile { id:Uuid, email:String, display_name:String, phone:String }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ProfileUpdate { display_name:String, phone:String }
impl ProfileUpdate {
    fn validate(&self)->Result<()> {
        if !text_in(&self.display_name,1,120)||!text_in(&self.phone,0,24) {return Err(bad("Kiểm tra họ tên và số điện thoại."));}
        Ok(())
    }
}
#[derive(Serialize, FromRow)]
struct Address { id:Uuid, label:String, contact:String, address:String, #[serde(rename="primary")] is_primary:bool }
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct AddressUpdate { label:String, contact:String, address:String, #[serde(default,rename="primary")] is_primary:bool }
impl AddressUpdate {
    fn validate(&self)->Result<()> {
        if !text_in(&self.label,1,60)||!text_in(&self.contact,1,120)||!text_in(&self.address,1,300) {
            return Err(bad("Kiểm tra tên địa chỉ, người nhận và địa chỉ."));
        }
        Ok(())
    }
}
pub fn routes()->Router<App> {
    Router::new().route("/me/profile",get(get_profile).patch(update_profile))
        .route("/me/addresses",get(addresses).post(create_address))
        .route("/me/addresses/{id}",axum::routing::put(update_address).delete(delete_address))
}
async fn get_profile(State(a):State<App>, Extension(s):Extension<Session>)->Result<Json<Profile>> {
    let owner=require_member(&s)?;
    Ok(Json(sqlx::query_as("SELECT id,email,display_name,phone FROM accounts WHERE id=$1")
            .bind(owner).fetch_one(&a.db).await?))
}
async fn update_profile(State(a):State<App>,Extension(s):Extension<Session>,Json(input):Json<ProfileUpdate>)->Result<Json<Profile>> {
    let owner=require_member(&s)?;
    input.validate()?;
    Ok(Json(sqlx::query_as("UPDATE accounts SET display_name=$2,phone=$3 WHERE id=$1 RETURNING id,email,display_name,phone")
        .bind(owner).bind(input.display_name.trim()).bind(input.phone.trim()).fetch_one(&a.db).await?))
}
async fn addresses(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Address>>>{
    let owner=require_member(&s)?;
    Ok(Json(sqlx::query_as("SELECT id,label,contact,address,is_primary FROM delivery_addresses WHERE owner_id=$1 ORDER BY is_primary DESC,created_at,id")
        .bind(owner).fetch_all(&a.db).await?))
}
fn new_address_primary(existing:i64,requested:bool)->Result<bool>{
    if existing>=100{return Err(bad("Sổ địa chỉ đã đầy."));}
    Ok(requested||existing==0)
}
async fn create_address(State(a):State<App>,Extension(s):Extension<Session>,Json(data):Json<AddressUpdate>)->Result<(StatusCode,Json<Address>)>{
    data.validate()?;let owner=require_member(&s)?;let mut tx=a.db.begin().await?;
    // Serialize per-owner changes incl. the very first address.
    sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(owner).fetch_one(&mut *tx).await?;
    let n:i64=sqlx::query_scalar("SELECT count(*) FROM delivery_addresses WHERE owner_id=$1").bind(owner).fetch_one(&mut *tx).await?;
    let primary=new_address_primary(n,data.is_primary)?;
    if primary { sqlx::query("UPDATE delivery_addresses SET is_primary=false WHERE owner_id=$1 AND is_primary").bind(owner).execute(&mut *tx).await?; }
    let record=sqlx::query_as("INSERT INTO delivery_addresses(id,owner_id,label,contact,address,is_primary) VALUES ($1,$2,$3,$4,$5,$6) RETURNING id,label,contact,address,is_primary")
        .bind(Uuid::new_v4()).bind(owner).bind(data.label.trim()).bind(data.contact.trim()).bind(data.address.trim()).bind(primary).fetch_one(&mut *tx).await?;
    tx.commit().await?;Ok((StatusCode::CREATED,Json(record)))
}
async fn update_address(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(data):Json<AddressUpdate>)->Result<Json<Address>> {
    data.validate()?;let owner=require_member(&s)?;let mut tx=a.db.begin().await?;
    sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(owner).fetch_one(&mut *tx).await?;
    if data.is_primary {sqlx::query("UPDATE delivery_addresses SET is_primary=false WHERE owner_id=$1 AND is_primary AND id<>$2")
        .bind(owner).bind(id).execute(&mut *tx).await?;}
    let record=sqlx::query_as("UPDATE delivery_addresses SET label=$3,contact=$4,address=$5,is_primary=$6 WHERE owner_id=$1 AND id=$2 RETURNING id,label,contact,address,is_primary")
        .bind(owner).bind(id).bind(data.label.trim()).bind(data.contact.trim()).bind(data.address.trim()).bind(data.is_primary).fetch_one(&mut *tx).await?;
    tx.commit().await?;Ok(Json(record))
}
async fn delete_address(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<StatusCode> {
    let owner=require_member(&s)?;let mut tx=a.db.begin().await?;
    sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(owner).fetch_one(&mut *tx).await?;
    let count=sqlx::query("DELETE FROM delivery_addresses WHERE owner_id=$1 AND id=$2").bind(owner).bind(id).execute(&mut *tx).await?.rows_affected();
    if count==0{return Err(notfound());}
    // Removing the default deliberately leaves no default; never select another address silently.
    tx.commit().await?;Ok(StatusCode::NO_CONTENT)
}


#[cfg(test)]
mod account_field_contract_tests{
 use super::*;
 use serde_json::json;
 fn profile(name:&str,phone:&str)->ProfileUpdate{ProfileUpdate{display_name:name.into(),phone:phone.into()}}
 fn address(label:&str,contact:&str,street:&str)->AddressUpdate{AddressUpdate{label:label.into(),contact:contact.into(),address:street.into(),is_primary:false}}
 #[test]fn profile_uses_trimmed_unicode_limits_and_optional_contact(){
  assert!(profile("  Minh  ","").validate().is_ok());
  assert!(profile(&"é".repeat(120),&"é".repeat(24)).validate().is_ok());
  assert!(profile("  A  ","  ").validate().is_ok());
  for p in [profile(" ",""),profile(&"é".repeat(121),""),profile("A",&"é".repeat(25)),profile("A","x\0y"),profile("A\0B","")]{
   assert!(p.validate().is_err());
  }
 }
 #[test]fn address_requires_all_three_fields_and_rejects_nul_or_overlong_values(){
  assert!(address(&"é".repeat(60),&"é".repeat(120),&"é".repeat(300)).validate().is_ok());
  assert!(address("  Home  ","  Recipient  ","  Street  ").validate().is_ok());
  for a in [address(" ","Recipient","Street"),address("Home"," ","Street"),address("Home","Recipient"," "),address(&"é".repeat(61),"Recipient","Street"),address("Home",&"é".repeat(121),"Street"),address("Home","Recipient",&"é".repeat(301)),address("Home","Recipient","A\0B")]{
   assert!(a.validate().is_err());
  }
 }
 #[test]fn account_write_dtos_accept_only_owned_fields_and_explicit_default(){
  let p=json!({"display_name":"Synthetic","phone":""});
  assert!(serde_json::from_value::<ProfileUpdate>(p.clone()).is_ok());
  for (key,value) in [("email",json!("synthetic@example.test")),("id",json!(Uuid::from_u128(1))),("account_state",json!("active"))]{
   let mut extra=p.clone();extra[key]=value;assert!(serde_json::from_value::<ProfileUpdate>(extra).is_err());
  }
  let a=json!({"label":"Home","contact":"Recipient","address":"Street"});
  assert!(!serde_json::from_value::<AddressUpdate>(a.clone()).unwrap().is_primary);
  let mut explicit=a.clone();explicit["primary"]=json!(true);
  assert!(serde_json::from_value::<AddressUpdate>(explicit).unwrap().is_primary);
  let mut extra=a;extra["owner_id"]=json!(Uuid::from_u128(1));
  assert!(serde_json::from_value::<AddressUpdate>(extra).is_err());
 }
 #[test]fn address_creation_default_policy_is_first_or_explicit_and_capacity_is_bounded(){
  assert_eq!(new_address_primary(0,false).ok(),Some(true));
  assert_eq!(new_address_primary(0,true).ok(),Some(true));
  assert_eq!(new_address_primary(1,false).ok(),Some(false));
  assert_eq!(new_address_primary(99,true).ok(),Some(true));
  assert_eq!(new_address_primary(99,false).ok(),Some(false));
  assert!(new_address_primary(100,false).is_err());assert!(new_address_primary(100,true).is_err());
 }
 #[test]fn address_read_projection_exposes_primary_not_internal_ownership_metadata(){
  let row=Address{id:Uuid::from_u128(1),label:"Home".into(),contact:"Synthetic".into(),address:"Street".into(),is_primary:true};
  let value=serde_json::to_value(&row).unwrap();
  assert_eq!(value["primary"],true);
  assert_eq!(value.as_object().unwrap().len(),5);
  assert!(value.get("is_primary").is_none());assert!(value.get("owner_id").is_none());
 }
}
