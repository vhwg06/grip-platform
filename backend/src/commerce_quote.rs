//! Checkout owns selection/validation; never trust prices, labels, or capacity from the browser.
//! A quote is not a reservation. Consuming it and recording the order share one transaction.
use axum::{Extension, Json, Router, extract::{Query, State}, routing::{get,post}};
use chrono::{NaiveDate, Duration, Utc, DateTime};
use serde::{Deserialize,Serialize};
use serde_json::{Value,json};
use sqlx::{FromRow,Postgres,Transaction};
use std::collections::BTreeSet;
use uuid::Uuid;
use crate::{common::*,model::Line,promotions::{self,PricedLine,Quote}};

#[derive(Deserialize,Serialize,Debug,Clone)] pub struct Item {pub product_id:String, pub variant_id: Option<String>,pub quantity:i32}
#[derive(Deserialize,Serialize,Clone)]pub struct QuoteIn{
 pub items:Vec<Item>, pub zone:String,pub option_id:String,pub slot:NaiveDate,
 #[serde(default)] pub assembly:bool,#[serde(default)] pub assembly_consent:bool,
 #[serde(default)] pub assembly_lines:Vec<Item>,
 pub alternate_collector:Option<String>,pub coupon_code:Option<String>,pub business_id:Option<Uuid>,pub handoff_id:Option<Uuid>,
}
#[derive(Serialize,FromRow,Clone)]struct Service{id:String,zone:String,label:String,method:String,fee_vnd:i64,capacity:i32,min_days:i32,max_days:i32,assembly_vnd:Option<i64>,venue:Option<String>}
#[derive(Deserialize)]struct Area{zone:String}
#[derive(FromRow)]struct Resolved{product_id:String,variant_id:String,sku:String,name:String,finish:String,size_label:String,price_vnd:i64,qty:i32}
pub struct Settlement{pub snapshot:Value,pub promotion:Quote}
type Tx<'a> = Transaction<'a,Postgres>;
fn service_sql()->&'static str{"SELECT id,zone,label,method,fee_vnd,capacity,min_days,max_days,assembly_vnd,venue FROM fulfillment_services"}
fn dates_from(s:&Service,today:NaiveDate)->impl Iterator<Item=NaiveDate>{
 (s.min_days..=s.max_days.min(45)).map(move |d|today+Duration::days(d as i64))
}
fn dates(s:&Service)->impl Iterator<Item=NaiveDate>{dates_from(s,Utc::now().date_naive())}
async fn options(State(a):State<App>,Query(q):Query<Area>)->Result<Json<Value>>{
 if !valid_id(&q.zone){return Err(bad("Khu vực không hợp lệ."))}
 let services=sqlx::query_as::<_,Service>(&format!("{} WHERE zone=$1 AND active ORDER BY method,id",service_sql())).bind(&q.zone).fetch_all(&a.db).await?;
 let eligible:Vec<(String,String)>=sqlx::query_as("SELECT v.product_id,v.variant_id FROM sellable_variants v JOIN products p ON p.id=v.product_id WHERE v.active AND v.assembly_eligible AND p.status='published' ORDER BY v.product_id,v.variant_id").fetch_all(&a.db).await?;
 let mut result=vec![];
 for service in services{let days:Vec<NaiveDate>=sqlx::query_scalar("SELECT slot FROM fulfillment_slot_usage WHERE service_id=$1 AND slot>=CURRENT_DATE AND used>=$2").bind(&service.id).bind(service.capacity).fetch_all(&a.db).await?;
   let slots:Vec<_>=dates(&service).filter(|d|!days.contains(d)).collect();result.push(json!({"id":service.id,"label":service.label,"method":service.method,"zone":service.zone,"fee_vnd":service.fee_vnd,"assembly_vnd":service.assembly_vnd,"venue":service.venue,"assembly_eligible_variants":if service.assembly_vnd.is_some(){eligible.iter().map(|(p,v)|json!({"product_id":p,"variant_id":v})).collect::<Vec<_>>()}else{vec![]},"slots":slots}));}
 Ok(Json(json!({"options":result})))
}
async fn resolve(tx:&mut Tx<'_>,req:&QuoteIn)->Result<Vec<Line>>{
 if req.items.is_empty()||req.items.len()>50{return Err(bad("Giỏ hàng phải có 1–50 dòng."))}
 let mut seen=BTreeSet::new();let mut lines=Vec::new();
 for i in &req.items {
  if !valid_id(&i.product_id)||i.variant_id.as_ref().is_some_and(|x|!valid_id(x))||!(1..=99).contains(&i.quantity){return Err(bad("Dòng sản phẩm không hợp lệ."))}
  let vals=sqlx::query_as::<_,Resolved>("SELECT p.id AS product_id,v.variant_id,v.sku,p.name,v.finish,v.size_label,v.price_vnd,i.qty FROM products p JOIN sellable_variants v ON v.product_id=p.id AND v.active JOIN inventory i ON i.product_id=p.id AND i.variant_id=v.variant_id WHERE p.id=$1 AND p.status='published' AND ($2::text IS NULL OR v.variant_id=$2) LIMIT 2 FOR SHARE OF p,v")
    .bind(&i.product_id).bind(&i.variant_id).fetch_all(&mut **tx).await?;
  if vals.len()!=1{return Err(conflict("Hãy chọn lại biến thể hiện có của sản phẩm."))}
  let v=&vals[0];if v.qty<i.quantity{return Err(conflict("Số lượng có thể mua đã thay đổi."))}
  if !seen.insert((v.product_id.clone(),v.variant_id.clone())){return Err(bad("Dòng sản phẩm trùng lặp."))}
  let (pack,pack_details,variant_label)=crate::business::current_pack(tx,&v.product_id,&v.variant_id).await?;
  lines.push(Line{pack_details,line_id:Uuid::new_v4(),product_id:v.product_id.clone(),variant_id:v.variant_id.clone(),sku:v.sku.clone(),name:v.name.clone(),variant_label,finish:v.finish.clone(),size:v.size_label.clone(),pack,quantity:i.quantity,unit_price_vnd:v.price_vnd});
 } Ok(lines)
}
fn line_projection(lines:&[Line])->Vec<Value>{
 let mut sorted:Vec<_>=lines.iter().collect();sorted.sort_by(|a,b|(&a.product_id,&a.variant_id).cmp(&(&b.product_id,&b.variant_id)));
 sorted.into_iter().map(|l|json!({"product_id":l.product_id,"variant_id":l.variant_id,"sku":l.sku,"name":l.name,"variant_label":l.variant_label,"pack":l.pack,"pack_details":l.pack_details,"quantity":l.quantity,"unit_price_vnd":l.unit_price_vnd})).collect()
}
async fn calculate(tx:&mut Tx<'_>,s:&Session,req:&QuoteIn,lines:&[Line],consuming:bool)->Result<Settlement>{
 if req.coupon_code.as_ref().is_some_and(|c|!text_in(c,1,80))||req.alternate_collector.as_ref().is_some_and(|c|!text_in(c,1,100)){return Err(bad("Dữ liệu mã ưu đãi/người nhận không hợp lệ."))}
 let suffix=if consuming{" FOR SHARE"}else{""};let query=format!("{} WHERE id=$1 AND zone=$2 AND active{}",service_sql(),suffix);
 let service=sqlx::query_as::<_,Service>(&query).bind(&req.option_id).bind(&req.zone).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Dịch vụ không khả dụng tại khu vực này."))?;
 if !dates(&service).any(|d|d==req.slot){return Err(conflict("Lịch đã đổi. Hãy chọn lại."))}
 if req.alternate_collector.is_some()&&service.method!="pickup"{return Err(bad("Người nhận thay chỉ áp dụng cho nhận tại điểm."))}
 if req.assembly && req.assembly_lines.is_empty(){return Err(bad("Chọn dòng sản phẩm và số lượng cần lắp đặt."))}
 let mut selected=BTreeSet::new();let mut assembly_lines=Vec::new();let mut assembly=0i64;
 if !req.assembly_lines.is_empty() {
   if service.method!="delivery"||service.assembly_vnd.is_none()||!req.assembly_consent{return Err(bad("Dịch vụ lắp đặt chưa khả dụng hoặc chưa được xác nhận."))}
   if req.assembly_lines.len()>lines.len(){return Err(bad("Số dòng lắp đặt không hợp lệ."))}
   let unit=service.assembly_vnd.unwrap_or(0);
   for choice in &req.assembly_lines {
     let variant=choice.variant_id.as_deref().ok_or_else(||bad("Chọn biến thể cụ thể để lắp đặt."))?;
     let line=lines.iter().find(|l|l.product_id==choice.product_id&&l.variant_id==variant).ok_or_else(||bad("Dòng lắp đặt không thuộc giỏ hàng."))?;
     if choice.quantity<1||choice.quantity>line.quantity||!selected.insert((line.product_id.clone(),line.variant_id.clone())){return Err(bad("Dòng hoặc số lượng lắp đặt không hợp lệ."))}
     let eligible:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM sellable_variants v JOIN products p ON p.id=v.product_id WHERE v.product_id=$1 AND v.variant_id=$2 AND v.active AND v.assembly_eligible AND p.status='published')").bind(&line.product_id).bind(&line.variant_id).fetch_one(&mut **tx).await?;
     if !eligible{return Err(conflict("Biến thể này không hỗ trợ lắp đặt."))}
     let fee=unit.checked_mul(i64::from(choice.quantity)).ok_or_else(||bad("Phí lắp đặt không hợp lệ."))?;
     assembly=assembly.checked_add(fee).ok_or_else(||bad("Tổng phí lắp đặt không hợp lệ."))?;
     assembly_lines.push(json!({"product_id":line.product_id,"variant_id":line.variant_id,"sku":line.sku,"name":line.name,"variant_label":line.variant_label,"quantity":choice.quantity,"unit_fee_vnd":unit,"total_vnd":fee}));
   }
   assembly_lines.sort_by_key(|l|(l["product_id"].as_str().unwrap_or_default().to_owned(),l["variant_id"].as_str().unwrap_or_default().to_owned()));
 }
 let occupied:Option<i32>=sqlx::query_scalar("SELECT used FROM fulfillment_slot_usage WHERE service_id=$1 AND slot=$2").bind(&service.id).bind(req.slot).fetch_optional(&mut **tx).await?;
 if occupied.unwrap_or(0)>=service.capacity{return Err(conflict("Khung lịch đã đầy. Hãy chọn lại."))}
 let mut priced=Vec::new();
 for l in lines{let cat:String=sqlx::query_scalar("SELECT category FROM products WHERE id=$1").bind(&l.product_id).fetch_one(&mut **tx).await?;
  priced.push(PricedLine{product_id:l.product_id.clone(),variant_id:Some(l.variant_id.clone()),category:cat,unit_price_vnd:l.unit_price_vnd,quantity:l.quantity});}
 priced.sort_by(|a,b|(&a.product_id,&a.variant_id).cmp(&(&b.product_id,&b.variant_id)));
 let promo=promotions::evaluate(tx,&priced,service.fee_vnd,req.coupon_code.as_deref(),consuming).await?;
 let pricing=serde_json::to_value(&promo).map_err(|_|bad("Không thể lập tổng tiền."))?;
 if !pricing.get("coupon_error").is_none_or(Value::is_null){return Err(conflict("Mã ưu đãi không còn áp dụng. Vui lòng kiểm tra lại."))}
 
 let total=pricing["total_vnd"].as_i64().and_then(|v|v.checked_add(assembly)).ok_or_else(||bad("Tổng tiền không hợp lệ."))?;
 let business=if let Some(b)=req.business_id{let owner=require_member(s)?;crate::membership::checkout_context(tx,owner,b).await?}else{Value::Null};

 let provenance=if let Some(handoff)=req.handoff_id{
   let owner=require_member(s)?;let business=req.business_id.ok_or_else(||bad("Báo giá cần ngữ cảnh doanh nghiệp."))?;
   let h=crate::business::checkout_handoff(tx,owner,business,handoff).await?;
   let agreed=h["lines"].as_array().ok_or_else(||conflict("Báo giá không có dòng sản phẩm đã chấp nhận."))?;
   if agreed.len()!=lines.len() || !agreed.iter().all(|a|lines.iter().any(|l|a["product_id"].as_str()==Some(&l.product_id)&&a["variant_id"].as_str()==Some(&l.variant_id)&&a["quantity"].as_i64()==Some(l.quantity.into()))) {
     return Err(conflict("Giỏ hàng khác với các sản phẩm/số lượng trong báo giá đã chấp nhận."));
   }
   let repriced=agreed.iter().any(|a|lines.iter().any(|l|a["product_id"].as_str()==Some(&l.product_id)&&a["variant_id"].as_str()==Some(&l.variant_id)&&a["quoted_unit_price_vnd"].as_i64()!=Some(l.unit_price_vnd)));
   let pack_revalidation:Vec<Value>=agreed.iter().filter_map(|a|{
     let l=lines.iter().find(|l|a["product_id"].as_str()==Some(&l.product_id)&&a["variant_id"].as_str()==Some(&l.variant_id))?;
     let historic=a.get("pack").and_then(Value::as_str);
     let current_details=json!(l.pack_details);
     let reason=if historic.is_none(){"legacy_unknown"}else if historic!=Some(l.pack.as_str())||a.get("pack_details").unwrap_or(&Value::Null)!=&current_details{"changed"}else{return None};
     Some(json!({"product_id":l.product_id,"variant_id":l.variant_id,"quoted_pack":historic,"quoted_pack_details":a.get("pack_details"),"current_pack":l.pack,"current_pack_details":current_details,"reason":reason}))
   }).collect();
   let mut p=h; p["revalidation_required"]=Value::Bool(repriced || !pack_revalidation.is_empty() || p["quoted_total_vnd"].as_i64().is_some_and(|quoted|quoted!=total));p["pack_revalidation"]=json!(pack_revalidation);p
 }else{Value::Null};
 let snapshot=json!({"total_vnd":total,"lines":line_projection(lines),"commercial":pricing,"coupon_code":req.coupon_code,
    "fulfillment":{"id":service.id,"zone":service.zone,"label":service.label,"method":service.method,"fee_vnd":service.fee_vnd,"slot":req.slot,"venue":service.venue,"alternate_collector":req.alternate_collector},
    "assembly_vnd":assembly,"assembly_service":if assembly_lines.is_empty(){Value::Null}else{json!({"schedule_mode":"same_day_delivery","slot":req.slot})},"assembly_lines":assembly_lines,"assembly_consent":req.assembly_consent,"business":business,"handoff":provenance});
 Ok(Settlement{snapshot,promotion:promo})
}
async fn make_quote(State(a):State<App>,Extension(s):Extension<Session>,Json(req):Json<QuoteIn>)->Result<Json<Value>>{
 limit(&a,format!("grip:quote:{}",s.owner),60,60).await?;
 let mut tx=a.db.begin().await?;let lines=resolve(&mut tx,&req).await?;let calc=calculate(&mut tx,&s,&req,&lines,false).await?;
 let id=Uuid::new_v4();let expires=Utc::now()+Duration::minutes(10);
 sqlx::query("DELETE FROM checkout_quotes WHERE owner_id=$1 AND expires_at<now()-interval '1 day'").bind(s.owner).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO checkout_quotes(id,owner_id,request,snapshot,expires_at) VALUES($1,$2,$3,$4,$5)").bind(id).bind(s.owner).bind(json!(&req)).bind(&calc.snapshot).bind(expires).execute(&mut *tx).await?;
 tx.commit().await?;Ok(Json(json!({"id":id,"quote_id":id,"expires_at":expires,"snapshot":calc.snapshot})))
}
pub async fn consume(tx:&mut Tx<'_>,_app:&App,s:&Session,id:Uuid,lines:&[Line])->Result<Settlement>{
 let row:Option<(Value,Value,DateTime<Utc>,bool)>=sqlx::query_as("SELECT request,snapshot,expires_at,consumed FROM checkout_quotes WHERE id=$1 AND owner_id=$2 FOR UPDATE").bind(id).bind(s.owner).fetch_optional(&mut **tx).await?;
 let (request,accepted,expires,used)=row.ok_or_else(notfound)?;
 if used||expires<=Utc::now(){return Err(conflict("Báo giá đã hết hạn hoặc đã được sử dụng. Hãy kiểm tra lại."))}
 let req:QuoteIn=serde_json::from_value(request).map_err(|_|bad("Báo giá không hợp lệ."))?;
 let settlement=calculate(tx,s,&req,lines,true).await?;
 if accepted!=settlement.snapshot{return Err(conflict("Giá, sản phẩm hoặc điều kiện giao nhận đã thay đổi. Hãy kiểm tra lại."))}
 let capacity:i32=sqlx::query_scalar("SELECT capacity FROM fulfillment_services WHERE id=$1 AND active FOR SHARE").bind(&req.option_id).fetch_one(&mut **tx).await?;
 let taken=sqlx::query("INSERT INTO fulfillment_slot_usage(service_id,slot,used) VALUES($1,$2,1) ON CONFLICT(service_id,slot) DO UPDATE SET used=fulfillment_slot_usage.used+1 WHERE fulfillment_slot_usage.used<$3")
  .bind(&req.option_id).bind(req.slot).bind(capacity).execute(&mut **tx).await?.rows_affected();
 if taken!=1{return Err(conflict("Khung lịch vừa hết chỗ. Hãy chọn lại."))}
 sqlx::query("UPDATE checkout_quotes SET consumed=true WHERE id=$1").bind(id).execute(&mut **tx).await?;
 Ok(settlement)
}
pub fn customer()->Router<App>{Router::new().route("/checkout/options",get(options)).route("/checkout/quote",post(make_quote))}


#[cfg(test)]
mod quote_projection_tests{
 use super::*;
 fn line(id:u128,product:&str,variant:&str,quantity:i32)->Line{
  Line{line_id:Uuid::from_u128(id),product_id:product.into(),variant_id:variant.into(),sku:variant.into(),name:"Synthetic".into(),variant_label:"Choice · Pack 6".into(),finish:"Choice".into(),size:String::new(),pack:"Pack 6".into(),pack_details:Some(json!({"reference_id":"pack","name":"Pack 6","selling_unit":"pack","base_unit":"piece","quantity":6})),quantity,unit_price_vnd:120}
 }
 fn service(min_days:i32,max_days:i32)->Service{
  Service{id:"synthetic".into(),zone:"zone".into(),label:"Fixture".into(),method:"delivery".into(),fee_vnd:25,capacity:1,min_days,max_days,assembly_vnd:None,venue:None}
 }
 #[test]fn quote_line_projection_sorted_stable_and_preserves_exact_pack_facts(){
  let a=line(1,"a","red",2);let b=line(2,"b","blue",1);
  let first=line_projection(&[b.clone(),a.clone()]);let mut newer_a=a.clone();newer_a.line_id=Uuid::from_u128(9);
  assert_eq!(first,line_projection(&[newer_a,b]));
  assert_eq!(first[0]["product_id"],"a");assert_eq!(first[1]["product_id"],"b");
  assert_eq!(first[0]["quantity"],2);assert_eq!(first[0]["unit_price_vnd"],120);
  assert_eq!(first[0]["pack_details"]["quantity"],6);assert!(first.iter().all(|v|v.get("line_id").is_none()));
 }
 #[test]fn exact_pack_price_or_quantity_drift_changes_canonical_quote_projection(){
  let accepted=line(1,"a","red",2);let original=line_projection(&[accepted.clone()]);
  let mut changed=accepted.clone();changed.pack_details.as_mut().unwrap()["quantity"]=json!(5);assert_ne!(line_projection(&[changed]),original);
  let mut changed=accepted.clone();changed.unit_price_vnd=121;assert_ne!(line_projection(&[changed]),original);
  let mut changed=accepted.clone();changed.quantity=3;assert_ne!(line_projection(&[changed]),original);
  let mut changed=accepted.clone();changed.variant_id="blue".into();assert_ne!(line_projection(&[changed]),original);
  assert_eq!(line_projection(&[accepted]),original);
 }
 #[test]fn service_date_window_is_inclusive_and_capped_without_inventing_availability(){
  let today=NaiveDate::from_ymd_opt(2027,1,30).unwrap();
  let s=service(1,3);let offered:Vec<_>=dates_from(&s,today).collect();
  assert_eq!(offered,vec![NaiveDate::from_ymd_opt(2027,1,31).unwrap(),NaiveDate::from_ymd_opt(2027,2,1).unwrap(),NaiveDate::from_ymd_opt(2027,2,2).unwrap()]);
  let capped=service(44,90);assert_eq!(dates_from(&capped,today).collect::<Vec<_>>(),vec![today+Duration::days(44),today+Duration::days(45)]);
  let outside=service(46,90);assert_eq!(dates_from(&outside,today).count(),0);
 }
}
