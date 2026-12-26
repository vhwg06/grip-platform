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
    if !text_in(&input.display_name,1,120)||!text_in(&input.phone,0,24) {return Err(bad("Kiểm tra họ tên và số điện thoại."));}
    Ok(Json(sqlx::query_as("UPDATE accounts SET display_name=$2,phone=$3 WHERE id=$1 RETURNING id,email,display_name,phone")
        .bind(owner).bind(input.display_name.trim()).bind(input.phone.trim()).fetch_one(&a.db).await?))
}
async fn addresses(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Address>>>{
    let owner=require_member(&s)?;
    Ok(Json(sqlx::query_as("SELECT id,label,contact,address,is_primary FROM delivery_addresses WHERE owner_id=$1 ORDER BY is_primary DESC,created_at,id")
        .bind(owner).fetch_all(&a.db).await?))
}
async fn create_address(State(a):State<App>,Extension(s):Extension<Session>,Json(data):Json<AddressUpdate>)->Result<(StatusCode,Json<Address>)>{
    data.validate()?;let owner=require_member(&s)?;let mut tx=a.db.begin().await?;
    // Serialize per-owner changes incl. the very first address.
    sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(owner).fetch_one(&mut *tx).await?;
    let n:i64=sqlx::query_scalar("SELECT count(*) FROM delivery_addresses WHERE owner_id=$1").bind(owner).fetch_one(&mut *tx).await?;
    if n>=100{return Err(bad("Sổ địa chỉ đã đầy."));}
    let primary=data.is_primary||n==0;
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
