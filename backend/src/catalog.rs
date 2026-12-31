use crate::{common::*,model::*};
use axum::{Extension,Json,extract::{Path,Query,State},http::StatusCode};
use redis::AsyncCommands;
use serde::Deserialize;
use std::collections::HashSet;
use unicode_normalization::UnicodeNormalization;
#[derive(Deserialize,Default)] pub struct Filter{q:Option<String>,category:Option<String>}
// Legacy public compatibility responses must use the same sale-ready identities as /catalog/products.
// Internal 0/1 stock placeholders preserve the existing shopper_projection boolean availability shape;
// no raw quantity is needed in the public compatibility query or its cache.
const PUBLIC_COMPAT:&str="SELECT p.id,p.slug,p.name,p.category,p.description,dv.price_vnd,p.status,p.image,
 CASE WHEN bool_or(coalesce(i.qty,0)>0) THEN 1 ELSE 0 END AS stock,
 jsonb_agg(jsonb_build_object('id',v.variant_id,'label',v.label,'price_vnd',v.price_vnd,
 'stock',CASE WHEN coalesce(i.qty,0)>0 THEN 1 ELSE 0 END,'sku',v.sku,
 'finish',v.finish,'size',v.size_label,'pack',v.pack,'pack_details',v.pack_details) ORDER BY v.variant_id) AS variants,
 p.default_variant_id,p.revision,p.warranty_summary
 FROM products p JOIN catalog_public_ready_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id)
 JOIN catalog_public_ready_variants v ON v.product_id=p.id
 LEFT JOIN inventory i ON (i.product_id,i.variant_id)=(v.product_id,v.variant_id)
 WHERE p.status='published'";
const PUBLIC_COMPAT_GROUP:&str=" GROUP BY p.id,dv.price_vnd ";
pub async fn products(State(a):State<App>,Query(f):Query<Filter>)->Result<Json<Vec<serde_json::Value>>>{
 let mut r=a.cache.clone();let n:Option<u64>=r.get("grip:catalog:generation").await.unwrap_or(None);let key=format!("grip:catalog:all:public-ready-v3:{}",n.unwrap_or(0));
 let cached:Option<String>=r.get(&key).await.unwrap_or(None);
 let mut items=if let Some(v)=cached.and_then(|s|serde_json::from_str::<Vec<Product>>(&s).ok()){v}else{
 let v=sqlx::query_as::<_,Product>(&format!("{PUBLIC_COMPAT}{PUBLIC_COMPAT_GROUP} ORDER BY CASE p.id WHEN 'moc' THEN 0 WHEN 'noma' THEN 1 WHEN 'cella' THEN 2 ELSE 3 END, p.id")).fetch_all(&a.db).await?;
 if let Ok(s)=serde_json::to_string(&v){let _:redis::RedisResult<()>=r.set_ex(key,s,30).await;}v};
 if let Some(q)=f.q{let q=q.to_lowercase();items.retain(|p|p.name.to_lowercase().contains(&q)||p.description.to_lowercase().contains(&q));}if let Some(c)=f.category{items.retain(|p|p.category==c);}Ok(Json(items.into_iter().map(shopper_projection).collect()))
}
fn shopper_projection(p:Product)->serde_json::Value{
 let available=p.stock>0;let mut out=serde_json::to_value(p).unwrap();let obj=out.as_object_mut().unwrap();obj.remove("stock");obj.remove("revision");obj.insert("available".into(),available.into());if let Some(v)=obj.get_mut("variants").and_then(|v|v.as_array_mut()){
 for item in v{if let Some(o)=item.as_object_mut(){let qty=o.remove("stock").and_then(|n|n.as_i64()).unwrap_or(0);o.insert("available".into(),(qty>0).into());}}}out}
pub async fn product(State(a):State<App>,Path(id):Path<String>)->Result<Json<serde_json::Value>>{Ok(Json(shopper_projection(sqlx::query_as(&format!("{PUBLIC_COMPAT} AND (p.id=$1 OR p.slug=$1){PUBLIC_COMPAT_GROUP} ORDER BY (p.id=$1) DESC LIMIT 1")).bind(id).fetch_one(&a.db).await?)))}
pub async fn staff_products(State(a):State<App>)->Result<Json<Vec<Product>>>{Ok(Json(sqlx::query_as("SELECT * FROM catalog_projection ORDER BY name,id").fetch_all(&a.db).await?))}
fn validate(p:&ProductInput)->Result<()>{
 if !valid_id(&p.id)||!p.slug.as_ref().is_none_or(|s|valid_id(s))||!text_in(&p.name,0,160)||!text_in(&p.category,1,120)||!text_in(&p.description,0,5000)||!(0..=1_000_000_000_000).contains(&p.price_vnd)||!(0..=1000000).contains(&p.stock)||!matches!(p.status.as_str(),"draft"|"published"|"archived")||p.variants.len()>64{return Err(bad("Dữ liệu sản phẩm không hợp lệ."))}
 if p.warranty_summary.as_ref().and_then(|s|s.as_deref()).is_some_and(|s|!text_in(s,0,2000)){return Err(bad("INVALID_WARRANTY_SUMMARY"))}
 if let Some(u)=&p.image{if !(u.starts_with('/')&&!u.starts_with("//")&&!u.contains('\\'))||u.len()>512{return Err(bad("Ảnh phải là đường dẫn nội bộ."))}}
 let mut seen=HashSet::new();for v in &p.variants{if !valid_id(&v.id)||!seen.insert(&v.id)||!text_in(&v.label,1,120)||!(0..=1000000).contains(&v.stock)||v.sku.as_ref().is_some_and(|x|!text_in(x,1,120))||v.price_vnd.is_some_and(|x|!(0..=1_000_000_000_000).contains(&x)){return Err(bad("Biến thể không hợp lệ."));}}Ok(())
}
pub enum ProductWriteError{Common(crate::common::Error),NotPublishable(crate::catalog_refs::Readiness)}
impl From<crate::common::Error> for ProductWriteError{fn from(e:crate::common::Error)->Self{Self::Common(e)}}
impl From<sqlx::Error> for ProductWriteError{fn from(e:sqlx::Error)->Self{
 if e.as_database_error().is_some_and(|d|d.is_unique_violation()&&d.constraint()==Some("products_slug_key")){return Self::Common(conflict("PRODUCT_SLUG_ALREADY_EXISTS"))}
 Self::Common(e.into())
}}
impl axum::response::IntoResponse for ProductWriteError{fn into_response(self)->axum::response::Response{
 match self{Self::Common(e)=>e.into_response(),Self::NotPublishable(r)=>(StatusCode::UNPROCESSABLE_ENTITY,Json(serde_json::json!({"error":"PRODUCT_NOT_PUBLISHABLE","issues":r.blockers,"readiness":r}))).into_response()}
}}
/// Match storefront's NFD normalization; Product ID is not its public slug.
fn normalized_slug(value:&str)->String{
 let mut out=String::new();let mut separator=false;
 for c in value.nfd().flat_map(char::to_lowercase){
  if ('\u{0300}'..='\u{036f}').contains(&c){continue}
  let c=if c=='đ'{'d'}else{c};
  if c.is_ascii_alphanumeric(){if separator&&!out.is_empty(){out.push('-')}out.push(c);separator=false;}else{separator=true;}
 }
 out.truncate(out.len().min(90));out.trim_end_matches('-').to_owned()
}
fn checked_slug(raw:&str)->Result<String>{let s=normalized_slug(raw);if !valid_id(&s){return Err(bad("INVALID_PRODUCT_SLUG"))}Ok(s)}
async fn generated_slug(tx:&mut sqlx::Transaction<'_,sqlx::Postgres>,name:&str)->Result<String>{
 let base=checked_slug(name)?;
 sqlx::query("SELECT pg_advisory_xact_lock(hashtextextended($1,42))").bind(&base).execute(&mut **tx).await?;
 for n in 1..=10000{
  let candidate=if n==1{base.clone()}else{let suffix=format!("-{n}");format!("{}{}",base[..base.len().min(90-suffix.len())].trim_end_matches('-'),suffix)};
  let used:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM products WHERE slug=$1)").bind(&candidate).fetch_one(&mut **tx).await?;
  if !used{return Ok(candidate)}
 }
 Err(conflict("PRODUCT_SLUG_ALREADY_EXISTS"))
}
async fn put_product(a:&App,p:ProductInput,create:bool)->std::result::Result<Json<Product>,ProductWriteError>{
 validate(&p)?;if create&&p.status!="draft"{return Err(conflict("INVALID_PRODUCT_LIFECYCLE_TRANSITION").into())}
 let warranty_supplied=p.warranty_summary.is_some();
 let warranty=p.warranty_summary.as_ref().and_then(|s|s.as_deref()).map(str::trim).filter(|s|!s.is_empty());
 let mut tx=a.db.begin().await?;let mut publishing=false;
 if create{let slug=if let Some(raw)=p.slug.as_deref(){checked_slug(raw)?}else{generated_slug(&mut tx,&p.name).await?};crate::catalog_refs::assign_category(&mut tx,&p.id,p.category.trim(),true).await?;sqlx::query("INSERT INTO products(id,slug,name,category,description,price_vnd,status,image,warranty_summary) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)")
 .bind(&p.id).bind(&slug).bind(p.name.trim()).bind(p.category.trim()).bind(p.description.trim()).bind(p.price_vnd).bind(&p.status).bind(&p.image).bind(warranty).execute(&mut *tx).await?;
 }else{let (prev,previous_default,old_slug,version):(String,Option<String>,String,i64)=sqlx::query_as("SELECT status,default_variant_id,slug,revision FROM products WHERE id=$1 FOR UPDATE").bind(&p.id).fetch_optional(&mut *tx).await?.ok_or(Error(StatusCode::NOT_FOUND,"PRODUCT_MODEL_NOT_FOUND"))?;
 if p.status=="archived"&&prev=="draft"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE").into())}
 if prev!="draft"&&!text_in(&p.name,1,160){return Err(bad("MISSING_NAME").into())}
 if prev=="archived" || !(prev==p.status||prev=="draft"&&p.status=="published"||prev=="published"&&p.status=="archived"){return Err(conflict("INVALID_PRODUCT_LIFECYCLE_TRANSITION").into());}
 if p.revision!=Some(version){return Err(conflict("STALE_PRODUCT_MODEL").into())}
 let slug=match p.slug.as_deref(){None=>old_slug.clone(),Some(raw) if raw==old_slug.as_str()=>old_slug.clone(),Some(raw)=>checked_slug(raw)?};
 if prev!="draft"&&slug!=old_slug{return Err(conflict("PRODUCT_MODEL_NOT_DRAFT").into())}
 let typed:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_model_schema WHERE product_id=$1)").bind(&p.id).fetch_one(&mut *tx).await?;
 if typed&&!p.preserve_variants{return Err(conflict("TYPED_PRODUCT_REQUIRES_PRESERVE_VARIANTS").into())}
 if p.preserve_variants&&p.default_variant_id.as_ref().is_some_and(|d|Some(d)!=previous_default.as_ref()){return Err(conflict("DEFAULT_VARIANT_SET_VIA_VARIANT_API").into())}
 publishing=prev=="draft"&&p.status=="published";crate::catalog_refs::assign_category(&mut tx,&p.id,p.category.trim(),false).await?;let save_status=if publishing{"draft"}else{p.status.as_str()};
 sqlx::query("UPDATE products SET revision=revision+1,slug=$2,name=$3,category=$4,description=$5,price_vnd=$6,status=$7,image=$8,default_variant_id=coalesce($9,default_variant_id),warranty_summary=CASE WHEN $10 THEN $11 ELSE warranty_summary END WHERE id=$1").bind(&p.id).bind(&slug).bind(p.name.trim()).bind(p.category.trim()).bind(p.description.trim()).bind(p.price_vnd).bind(save_status).bind(&p.image).bind(p.default_variant_id.as_ref()).bind(warranty_supplied).bind(warranty).execute(&mut *tx).await?;}
 // IDs and SKUs are historical identities; retire instead of deleting.
 if !p.preserve_variants {sqlx::query("UPDATE sellable_variants SET active=false WHERE product_id=$1").bind(&p.id).execute(&mut *tx).await?;
 for v in &p.variants{let sku=v.sku.clone().unwrap_or_else(||format!("{}-{}",p.id,v.id).to_ascii_uppercase());
 let n=sqlx::query("INSERT INTO sellable_variants(product_id,variant_id,sku,label,price_vnd,finish,size_label,pack,active) VALUES($1,$2,$3,$4,$5,$6,$7,$8,true) ON CONFLICT(product_id,variant_id) DO UPDATE SET label=excluded.label,price_vnd=excluded.price_vnd,finish=excluded.finish,size_label=excluded.size_label,pack=excluded.pack,active=true WHERE sellable_variants.sku=excluded.sku")
 .bind(&p.id).bind(&v.id).bind(sku).bind(&v.label).bind(v.price_vnd.unwrap_or(p.price_vnd)).bind(&v.finish).bind(&v.size).bind(&v.pack).execute(&mut *tx).await?.rows_affected();
 if n==0{return Err(conflict("SKU của biến thể không thể thay đổi.").into())}
 sqlx::query("INSERT INTO inventory VALUES($1,$2,$3) ON CONFLICT(product_id,variant_id) DO UPDATE SET qty=excluded.qty").bind(&p.id).bind(&v.id).bind(v.stock).execute(&mut *tx).await?;
 }}if create && p.default_variant_id.is_some(){sqlx::query("UPDATE products SET default_variant_id=$2 WHERE id=$1").bind(&p.id).bind(&p.default_variant_id).execute(&mut *tx).await?;}if publishing{
 let readiness=crate::catalog_refs::readiness_in(&mut tx,&p.id).await?;
 if !readiness.ready{return Err(ProductWriteError::NotPublishable(readiness))}
 sqlx::query("UPDATE products SET status='published' WHERE id=$1").bind(&p.id).execute(&mut *tx).await?;
 }else if p.status=="draft"{
 // A Draft may lack a Default, but an assigned Default must remain sale-ready.
 let invalid:bool=sqlx::query_scalar("SELECT p.default_variant_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM catalog_public_ready_variants v WHERE (v.product_id,v.variant_id)=(p.id,p.default_variant_id)) FROM products p WHERE p.id=$1").bind(&p.id).fetch_one(&mut *tx).await?;
 if invalid{return Err(conflict("DEFAULT_VARIANT_NOT_SALE_READY").into())}
 }else if p.status=="published"{
 let readiness=crate::catalog_refs::readiness_in(&mut tx,&p.id).await?;
 if readiness.blockers.iter().any(|i| i.code=="MISSING_PRIMARY_MEDIA"){return Err(conflict("MISSING_PRIMARY_MEDIA").into())}
 if readiness.blockers.iter().any(|i| i.code=="NO_SALE_READY_VARIANT"){return Err(conflict("VARIANT_NOT_SALE_READY").into())}
 let ready:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM products p JOIN catalog_public_ready_variants v ON (v.product_id,v.variant_id)=(p.id,p.default_variant_id) WHERE p.id=$1 AND length(trim(coalesce(p.image,'')))>0)").bind(&p.id).fetch_one(&mut *tx).await?;
 if !ready{return Err(bad("DEFAULT_VARIANT_NOT_SALE_READY").into())}}
 let out=sqlx::query_as::<_,Product>("SELECT * FROM catalog_projection WHERE id=$1").bind(&p.id).fetch_one(&mut *tx).await?; tx.commit().await?;increment_catalog(a).await;Ok(Json(out))
}
pub async fn create_product(State(a):State<App>,Json(p):Json<ProductInput>)->std::result::Result<(StatusCode,Json<Product>),ProductWriteError>{Ok((StatusCode::CREATED,put_product(&a,p,true).await?))}
pub async fn update_product(State(a):State<App>,Path(id):Path<String>,Json(p):Json<ProductInput>)->std::result::Result<Json<Product>,ProductWriteError>{if id!=p.id{return Err(bad("ID thay đổi không hợp lệ.").into())}put_product(&a,p,false).await}
/// DELETE denotes deletion, illegal in every ProductModel lifecycle.
// Versioned PUT status=archived is the explicit discontinue command.
pub async fn archive(State(a):State<App>,Path(id):Path<String>)->Result<StatusCode>{
 let exists:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM products WHERE id=$1)").bind(id).fetch_one(&a.db).await?;
 if !exists{return Err(Error(StatusCode::NOT_FOUND,"PRODUCT_MODEL_NOT_FOUND"))}
 Err(conflict("INVALID_PRODUCT_LIFECYCLE_TRANSITION"))
}
pub async fn saved(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<String>>>{Ok(Json(sqlx::query_scalar("SELECT product_id FROM saved_products WHERE owner_id=$1 ORDER BY product_id").bind(require_member(&s)?).fetch_all(&a.db).await?))}
pub async fn save(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<String>)->Result<StatusCode>{
 let owner=require_member(&s)?;let _:String=sqlx::query_scalar("SELECT p.id FROM products p JOIN catalog_public_ready_variants v ON (v.product_id,v.variant_id)=(p.id,p.default_variant_id) WHERE p.id=$1 AND p.status='published'").bind(&id).fetch_one(&a.db).await?;
 sqlx::query("INSERT INTO saved_products VALUES($1,$2) ON CONFLICT DO NOTHING").bind(owner).bind(id).execute(&a.db).await?;Ok(StatusCode::NO_CONTENT)
}
pub async fn unsave(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<String>)->Result<StatusCode>{sqlx::query("DELETE FROM saved_products WHERE owner_id=$1 AND product_id=$2").bind(require_member(&s)?).bind(id).execute(&a.db).await?;Ok(StatusCode::NO_CONTENT)}

#[cfg(test)]
mod slug_tests{
 use super::*;
 #[test]fn normalize_vietnamese_name_and_separators(){
  assert_eq!(normalized_slug("  Ghế Đôn — Mộc  "), "ghe-don-moc");
  assert_eq!(normalized_slug("Grip_Handle A"), "grip-handle-a");
  assert_eq!(normalized_slug("A  \n  B"), "a-b");
  assert!(normalized_slug(&"a".repeat(160)).len()<=90);
 }
}

#[cfg(test)]
mod shopper_projection_tests{
 use super::*;
 use serde_json::{json,Value};
 fn product(stock:i32,variant_stocks:[i32;2])->Product{
  serde_json::from_value(json!({
   "revision":7,"default_variant_id":"v-red","id":"model","slug":"model-slug","name":"Product","category":"Category","description":"Description","warranty_summary":"Authored warranty summary",
   "price_vnd":120000,"stock":stock,"status":"published","image":"/assets/model.webp",
   "variants":[
    {"id":"v-red","label":"Red · 200 mm · Bộ 4","stock":variant_stocks[0],"sku":"SKU-RED","finish":"Red","size":"200 mm","pack":"Bộ 4","price_vnd":120000,"pack_details":{"reference_id":"pack-1","name":"Bộ 4","selling_unit":"bộ","base_unit":"chiếc","quantity":4}},
    {"id":"v-blue","label":"Blue","stock":variant_stocks[1],"sku":"SKU-BLUE","finish":"Blue","size":"","pack":"","price_vnd":100000}
   ]
  })).unwrap()
 }
 #[test] fn legacy_shopper_projection_retains_exact_default_and_variant_pack_information(){
  let raw=product(1,[1,0]);let out=shopper_projection(raw);
  assert_eq!(out["id"],"model");assert_eq!(out["slug"],"model-slug");
  assert_eq!(out["default_variant_id"],"v-red");assert_eq!(out["price_vnd"],120000);
  assert_eq!(out["warranty_summary"],"Authored warranty summary");
  let rows=out["variants"].as_array().unwrap();assert_eq!(rows.len(),2);
  assert_eq!(rows[0]["id"],"v-red");assert_eq!(rows[0]["sku"],"SKU-RED");
  assert_eq!(rows[0]["pack_details"],json!({"reference_id":"pack-1","name":"Bộ 4","selling_unit":"bộ","base_unit":"chiếc","quantity":4}));
  assert_eq!(rows[1]["id"],"v-blue");assert_eq!(rows[1]["price_vnd"],100000);
 }
 #[test] fn legacy_shopper_projection_strips_operational_counts_and_internal_revision(){
  for (stock,variant_stocks,available) in [(0,[0,0],false),(1,[0,1],true),(7,[3,4],true)]{
   let out=shopper_projection(product(stock,variant_stocks));
   assert_eq!(out["available"],Value::Bool(available));
   assert!(out.get("stock").is_none());assert!(out.get("revision").is_none());
   for (row,qty) in out["variants"].as_array().unwrap().iter().zip(variant_stocks){
    assert_eq!(row["available"],Value::Bool(qty>0));assert!(row.get("stock").is_none());
   }
  }
 }
}
