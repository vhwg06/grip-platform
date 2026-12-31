//! Typed Catalog vocabulary, optimistic edits and reference-safe deactivation.
use crate::common::{App,Result,bad,conflict,notfound,text_in,valid_id};
use axum::{Json,Router,extract::{Path,State},routing::get};
use serde::{Deserialize,Serialize};
use serde_json::{Value,json};
use sqlx::{FromRow,PgConnection,Postgres,Transaction};
use uuid::Uuid;
type Tx<'a>=Transaction<'a,Postgres>;
#[derive(FromRow,Serialize)]
pub struct Ref{pub id:Uuid,pub kind:String,pub code:String,pub name:String,pub description:String,pub position:i32,pub active:bool,pub parent_id:Option<Uuid>,pub value_kind:Option<String>,pub unit:Option<String>,pub unit_family:Option<String>,pub target_kind:Option<String>,pub swatch:Option<String>,pub selling_unit:Option<String>,pub quantity:Option<i32>,pub base_unit:Option<String>,pub ever_used:bool,pub revision:i64}
#[derive(Deserialize)]struct Input{kind:String,code:String,name:String,#[serde(default)]description:String,#[serde(default)]position:i32,active:Option<bool>,parent_id:Option<Uuid>,value_kind:Option<String>,unit:Option<String>,unit_family:Option<String>,target_kind:Option<String>,swatch:Option<String>,selling_unit:Option<String>,quantity:Option<i32>,base_unit:Option<String>,revision:Option<i64>}
fn validate(v:&Input)->Result<()>{
 if !matches!(v.kind.as_str(),"category"|"definition"|"option"|"material"|"finish"|"pack") || !valid_id(&v.code)||!text_in(&v.name,1,120)||!text_in(&v.description,0,1500){return Err(bad("INVALID_REFERENCE_METADATA"))}
 if v.kind=="definition"{if !matches!(v.value_kind.as_deref(),Some("text"|"number"|"boolean"|"enum"|"master_reference")){return Err(bad("INVALID_VALUE_KIND"))}}else if v.value_kind.is_some(){return Err(bad("INVALID_VALUE_KIND"))}
 if v.unit_family.as_deref().is_some_and(|f|f!="length"||v.value_kind.as_deref()!=Some("number")){return Err(bad("INVALID_LENGTH_UNIT"))}
 if v.value_kind.as_deref()==Some("number"){if !matches!(v.unit.as_deref(),Some("cm"|"mm")){return Err(bad("INVALID_LENGTH_UNIT"))}}else if v.unit.is_some(){return Err(bad("INVALID_LENGTH_UNIT"))}
 if v.value_kind.as_deref()==Some("master_reference"){if !matches!(v.target_kind.as_deref(),Some("material"|"finish"|"pack")){return Err(bad("MASTER_KIND_MISMATCH"))}}else if v.target_kind.is_some(){return Err(bad("MASTER_KIND_MISMATCH"))}
 if v.kind=="option" && v.parent_id.is_none() || v.parent_id.is_some() && !matches!(v.kind.as_str(),"option"|"category"){return Err(bad("INVALID_REFERENCE_PARENT"))}
 if v.kind=="pack"{if !v.selling_unit.as_deref().is_some_and(|s|text_in(s,1,60))||!v.base_unit.as_deref().is_some_and(|s|text_in(s,1,60))||!v.quantity.is_some_and(|n|n>0){return Err(bad("INVALID_PACK_SELLING_UNIT"))}}else if v.selling_unit.is_some()||v.base_unit.is_some()||v.quantity.is_some(){return Err(bad("INVALID_PACK_SELLING_UNIT"))}
 if v.swatch.as_ref().is_some_and(|s|!matches!(v.kind.as_str(),"finish"|"option")||!s.starts_with('/')||s.starts_with("//")||s.contains('\\')||s.len()>512){return Err(bad("INVALID_SWATCH"))}Ok(())
}
// Pure semantic edit guard; DB-dependent parent/scope checks still run in save.
fn validate_reference_edit(o:&Ref,v:&Input)->Result<()>{
 if Some(o.revision)!=v.revision{return Err(conflict("STALE_REFERENCE"))}
 if o.kind!=v.kind{return Err(conflict("REFERENCE_KIND_IMMUTABLE"))}
 if o.ever_used && (o.code!=v.code||o.value_kind!=v.value_kind||o.unit!=v.unit||o.target_kind!=v.target_kind||(o.kind=="option"&&o.parent_id!=v.parent_id)){return Err(conflict("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"))}
 Ok(())
}
async fn save(a:App,id:Option<Uuid>,v:Input)->Result<Json<Ref>>{validate(&v)?;let mut tx=a.db.begin().await?;
 // Pack changes have no hierarchy. Lock affected product rows first (same order as
 // SKU/fixed-reference commands and purchase validation). Do not rewrite variant text.
 let affected:Vec<String>=if v.kind=="pack" {if let Some(id)=id{
  sqlx::query_scalar("SELECT p.id FROM products p WHERE EXISTS(SELECT 1 FROM catalog_current_variants cv WHERE cv.product_id=p.id AND cv.pack_reference_id=$1) ORDER BY p.id FOR UPDATE OF p").bind(id).fetch_all(&mut *tx).await?
 }else{vec![]}}else{
  // Serialize hierarchy changes, including simultaneous opposite reparent commands.
  sqlx::query("LOCK TABLE catalog_refs IN SHARE ROW EXCLUSIVE MODE").execute(&mut *tx).await?;vec![]
 };
 let old=if let Some(id)=id{Some(sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1").bind(id).fetch_one(&mut *tx).await?)}else{None};
 if let Some(o)=&old{
 validate_reference_edit(o,&v)?;
 if o.kind=="definition"&&o.value_kind.as_deref()==Some("enum")&&v.value_kind!=o.value_kind{
 let n:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_refs WHERE parent_id=$1 AND kind='option')").bind(o.id).fetch_one(&mut *tx).await?;if n{return Err(conflict("ATTRIBUTE_OPTION_IN_USE"))}}
 }
 let key=id.unwrap_or_else(Uuid::new_v4);
 if let Some(parent)=v.parent_id{let p=sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1").bind(parent).fetch_one(&mut *tx).await?;
 if !(v.kind=="option"&&p.kind=="definition"&&p.value_kind.as_deref()==Some("enum")||v.kind=="category"&&p.kind=="category")||!p.active&&old.as_ref().and_then(|o|o.parent_id)!=Some(parent){return Err(bad("INVALID_REFERENCE_PARENT"))}
 if v.kind=="category"{let cycle:bool=sqlx::query_scalar("WITH RECURSIVE ancestors AS (SELECT id,parent_id FROM catalog_refs WHERE id=$1 UNION SELECT a.id,a.parent_id FROM catalog_refs a JOIN ancestors b ON a.id=b.parent_id) SELECT EXISTS(SELECT 1 FROM ancestors WHERE id=$2)").bind(parent).bind(key).fetch_one(&mut *tx).await?;if cycle{return Err(bad("CATEGORY_HIERARCHY_CYCLE"))}}
 }
 let r=sqlx::query_as::<_,Ref>("INSERT INTO catalog_refs(id,kind,code,name,description,position,active,parent_id,value_kind,unit,target_kind,swatch,selling_unit,quantity,base_unit) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15) ON CONFLICT(id) DO UPDATE SET code=excluded.code,name=excluded.name,description=excluded.description,position=excluded.position,active=excluded.active,parent_id=excluded.parent_id,value_kind=excluded.value_kind,unit=excluded.unit,target_kind=excluded.target_kind,swatch=excluded.swatch,selling_unit=excluded.selling_unit,quantity=excluded.quantity,base_unit=excluded.base_unit,revision=catalog_refs.revision+1 RETURNING *")
 .bind(key).bind(&v.kind).bind(v.code).bind(v.name.trim()).bind(v.description.trim()).bind(v.position).bind(v.active.unwrap_or(true)).bind(v.parent_id).bind(v.value_kind).bind(v.unit).bind(v.target_kind).bind(v.swatch).bind(v.selling_unit).bind(v.quantity).bind(v.base_unit).fetch_one(&mut *tx).await?;
 if r.kind=="pack"&&!affected.is_empty(){
  sqlx::query("UPDATE products SET revision=revision+1 WHERE id=ANY($1)").bind(&affected).execute(&mut *tx).await?;
  sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=ANY($1)").bind(&affected).execute(&mut *tx).await?;
 }
 if r.kind=="category"&&old.as_ref().is_some_and(|o|o.name!=r.name){sqlx::query("UPDATE products p SET category=$2 FROM catalog_ref_categories c WHERE p.id=c.product_id AND c.category_id=$1").bind(key).bind(&r.name).execute(&mut *tx).await?;}
 tx.commit().await?;if r.kind=="category"||r.kind=="pack"{use redis::AsyncCommands;let mut c=a.cache.clone();let _:redis::RedisResult<u64>=c.incr("grip:catalog:generation",1).await;}Ok(Json(r))
}
async fn list(State(a):State<App>)->Result<Json<Vec<Ref>>>{Ok(Json(sqlx::query_as("SELECT * FROM catalog_refs ORDER BY kind,position,name,id").fetch_all(&a.db).await?))}
async fn create(State(a):State<App>,Json(v):Json<Input>)->Result<Json<Ref>>{save(a,None,v).await}
async fn edit(State(a):State<App>,Path(id):Path<Uuid>,Json(v):Json<Input>)->Result<Json<Ref>>{save(a,Some(id),v).await}
/// Call in the product transaction. When publishing a Draft, always recheck activity.
pub async fn assign_category(tx:&mut Tx<'_>,product:&str,name:&str,check_active:bool)->Result<()>{
 let row:Option<(Uuid,bool)>=sqlx::query_as("SELECT id,active FROM catalog_refs WHERE kind='category' AND name=$1 FOR SHARE").bind(name).fetch_optional(&mut **tx).await?;
 let (id,active)=row.ok_or_else(||bad("CATEGORY_NOT_FOUND"))?;
 let current:Option<Uuid>=sqlx::query_scalar("SELECT category_id FROM catalog_ref_categories WHERE product_id=$1").bind(product).fetch_optional(&mut **tx).await?;
 if !active&&(check_active||current!=Some(id)){return Err(bad("CATEGORY_INACTIVE"))}
 sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1 AND NOT ever_used").bind(id).execute(&mut **tx).await?;
 sqlx::query("INSERT INTO catalog_ref_categories(product_id,category_id) VALUES($1,$2) ON CONFLICT(product_id) DO UPDATE SET category_id=excluded.category_id").bind(product).bind(id).execute(&mut **tx).await?;Ok(())
}
// Fixed Number values use the same length registry as dimensions, technical
// values and measurements. Keep the existing shopper/staff {mm:number} projection.
fn fixed_length_value(input:&Value)->Result<Value>{
 if !matches!(input.get("unit").and_then(Value::as_str),Some("mm"|"cm")){return Err(bad("INVALID_LENGTH_UNIT"))}
 let (scaled,_)=crate::catalog_dimensions::length(input).ok_or_else(||bad("INVALID_LENGTH_VALUE"))?;
 Ok(json!({"mm":canonical_mm_number(scaled)}))
}
#[derive(Deserialize)]struct FixedInput{value:Value,revision:Option<i64>}
async fn fixed_list(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Vec<Value>>>{let found:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM products WHERE id=$1)").bind(&pid).fetch_one(&a.db).await?;if !found{return Err(notfound())}Ok(Json(sqlx::query_scalar("SELECT jsonb_build_object('definition_id',f.definition_id,'label',d.name,'value',f.value,'reference_id',f.reference_id,'reference_name',r.name,'active',d.active) FROM catalog_fixed_values f JOIN catalog_refs d ON d.id=f.definition_id LEFT JOIN catalog_refs r ON r.id=f.reference_id WHERE f.product_id=$1 ORDER BY d.position,d.id").bind(pid).fetch_all(&a.db).await?))}
async fn fixed_set(State(a):State<App>,Path((pid,did)):Path<(String,Uuid)>,Json(v):Json<FixedInput>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let status:Option<(String,i64)>=sqlx::query_as("SELECT status,revision FROM products WHERE id=$1 FOR UPDATE").bind(&pid).fetch_optional(&mut *tx).await?;
 let (status,revision)=status.ok_or_else(notfound)?;if status=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}if v.revision.is_some_and(|r|r!=revision){return Err(conflict("STALE_PRODUCT_MODEL"))}
 let d=sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1 AND kind='definition' FOR UPDATE").bind(did).fetch_optional(&mut *tx).await?.ok_or_else(||bad("ATTRIBUTE_DEFINITION_NOT_FOUND"))?;
 let conflict_scope:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_model_dimensions WHERE product_id=$1 AND definition_id=$2 UNION ALL SELECT 1 FROM catalog_technical_definitions WHERE product_id=$1 AND definition_id=$2)").bind(&pid).bind(did).fetch_one(&mut *tx).await?;if conflict_scope{return Err(bad("ATTRIBUTE_SCOPE_CONFLICT"))}
 if !d.active{return Err(bad("ATTRIBUTE_DEFINITION_INACTIVE"))}let mut target=None;
 let normalized=match d.value_kind.as_deref(){
 Some("text")=>{let s=v.value.as_str().filter(|v|text_in(v,1,500)).ok_or_else(||bad("INVALID_TEXT_VALUE"))?;json!(s.split_whitespace().collect::<Vec<_>>().join(" "))},
 Some("boolean")=>json!(v.value.as_bool().ok_or_else(||bad("INVALID_BOOLEAN_VALUE"))?),
 Some("number")=>fixed_length_value(&v.value)?,
 Some(kind @ ("enum"|"master_reference"))=>{let id=v.value.as_str().and_then(|s|Uuid::parse_str(s).ok()).ok_or_else(||bad("INVALID_REFERENCE_ID"))?;let r=sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1 FOR UPDATE").bind(id).fetch_optional(&mut *tx).await?.ok_or_else(||bad(if kind=="enum"{"ATTRIBUTE_OPTION_NOT_FOUND"}else{"MASTER_NOT_FOUND"}))?;
 if kind=="enum"&&(r.kind!="option"||r.parent_id!=Some(did)){return Err(bad("ATTRIBUTE_OPTION_NOT_FOUND"))}
 if kind=="master_reference"&&Some(&r.kind)!=d.target_kind.as_ref(){return Err(bad("MASTER_KIND_MISMATCH"))}
 if !r.active{return Err(bad(if kind=="enum"{"ATTRIBUTE_OPTION_INACTIVE"}else{"MASTER_INACTIVE"}))}
 target=Some(id);json!(if kind=="enum"{r.code}else{id.to_string()})},
 _=>return Err(bad("INVALID_VALUE_KIND"))
 };
 sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1 OR id=$2").bind(did).bind(target).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO catalog_fixed_values(product_id,definition_id,value,reference_id) VALUES($1,$2,$3,$4) ON CONFLICT(product_id,definition_id) DO UPDATE SET value=excluded.value,reference_id=excluded.reference_id").bind(&pid).bind(did).bind(&normalized).bind(target).execute(&mut *tx).await?;
 let rev:i64=sqlx::query_scalar("UPDATE products SET revision=revision+1 WHERE id=$1 RETURNING revision").bind(&pid).fetch_one(&mut *tx).await?;sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(&pid).execute(&mut *tx).await?;
 tx.commit().await?;crate::common::increment_catalog(&a).await;Ok(Json(json!({"definition_id":did,"value":normalized,"reference_id":target,"revision":rev})))
}
// ProductModel measurements are distinct from fixed attributes and SKU dimensions.
// V1 supports the pinned SRS overallLength only, using the same exact length scale.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct LengthInput{value:serde_json::Number,unit:String}
fn explicit_length<'de,D:serde::Deserializer<'de>>(d:D)->std::result::Result<Option<LengthInput>,D::Error>{Option::<LengthInput>::deserialize(d)}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct MeasurementsInput{revision:i64,#[serde(rename="overallLength",deserialize_with="explicit_length")]overall_length:Option<LengthInput>}
#[derive(Serialize)]
pub struct MeasurementValue{pub value:serde_json::Number,pub unit:&'static str}
#[derive(Serialize)]
pub struct ProductMeasurements{#[serde(rename="overallLength")]pub overall_length:Option<MeasurementValue>}
#[derive(Serialize)]
struct StaffMeasurements{revision:i64,measurements:ProductMeasurements}
fn normalize_overall_length(input:&LengthInput)->Result<i64>{
 if !matches!(input.unit.as_str(),"mm"|"cm"){return Err(bad("INVALID_LENGTH_UNIT"))}
 crate::catalog_dimensions::length(&json!({"amount":input.value,"unit":input.unit})).map(|(n,_)|n).ok_or_else(||bad("INVALID_LENGTH_VALUE"))
}
fn canonical_mm_number(n:i64)->serde_json::Number{
 let whole=n/1_000_000;let fraction=n%1_000_000;
 if fraction==0{serde_json::Number::from(whole)}else{
  let text=format!("{whole}.{fraction:06}");
  text.trim_end_matches('0').parse::<serde_json::Number>().expect("nonnegative canonical length is a JSON number")
 }
}
fn canonical_measurements(scaled:Option<i64>)->ProductMeasurements{
 ProductMeasurements{overall_length:scaled.map(|n|{
  MeasurementValue{value:canonical_mm_number(n),unit:"mm"}
 })}
}
pub async fn product_measurements(db:&mut PgConnection,pid:&str)->Result<ProductMeasurements>{
 let scaled=sqlx::query_scalar::<_,i64>("SELECT overall_length_scaled FROM catalog_product_measurements WHERE product_id=$1").bind(pid).fetch_optional(db).await?;
 Ok(canonical_measurements(scaled))
}
async fn measurements_get(State(a):State<App>,Path(pid):Path<String>)->Result<Json<StaffMeasurements>>{
 let mut tx=a.db.begin().await?;
 let revision=sqlx::query_scalar::<_,i64>("SELECT revision FROM products WHERE id=$1 FOR SHARE").bind(&pid).fetch_optional(&mut *tx).await?.ok_or_else(notfound)?;
 let measurements=product_measurements(&mut tx,&pid).await?;tx.commit().await?;
 Ok(Json(StaffMeasurements{revision,measurements}))
}
async fn measurements_put(State(a):State<App>,Path(pid):Path<String>,Json(input):Json<MeasurementsInput>)->Result<Json<StaffMeasurements>>{
 let scaled=input.overall_length.as_ref().map(normalize_overall_length).transpose()?;
 let mut tx=a.db.begin().await?;
 let (status,current):(String,i64)=sqlx::query_as("SELECT status,revision FROM products WHERE id=$1 FOR UPDATE").bind(&pid).fetch_optional(&mut *tx).await?.ok_or_else(notfound)?;
 if status=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 if current!=input.revision{return Err(conflict("STALE_PRODUCT_MODEL"))}
 if let Some(n)=scaled{
  sqlx::query("INSERT INTO catalog_product_measurements(product_id,overall_length_scaled) VALUES($1,$2) ON CONFLICT(product_id) DO UPDATE SET overall_length_scaled=excluded.overall_length_scaled").bind(&pid).bind(n).execute(&mut *tx).await?;
 }else{sqlx::query("DELETE FROM catalog_product_measurements WHERE product_id=$1").bind(&pid).execute(&mut *tx).await?;}
 let revision:i64=sqlx::query_scalar("UPDATE products SET revision=revision+1 WHERE id=$1 RETURNING revision").bind(&pid).fetch_one(&mut *tx).await?;
 sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(&pid).execute(&mut *tx).await?;
 tx.commit().await?;crate::common::increment_catalog(&a).await;
 Ok(Json(StaffMeasurements{revision,measurements:canonical_measurements(scaled)}))
}
#[cfg(test)]
mod measurement_tests{
 use super::*;
 #[test]fn fixed_length_uses_canonical_mm_and_rejects_invalid_inputs(){
  assert_eq!(fixed_length_value(&json!({"amount":1.25,"unit":"cm"})).ok().unwrap(),json!({"mm":12.5}));
  assert_eq!(fixed_length_value(&json!({"amount":12.5,"unit":"mm"})).ok().unwrap(),json!({"mm":12.5}));
  assert_eq!(fixed_length_value(&json!({"amount":20,"unit":"cm"})).ok().unwrap(),json!({"mm":200}));
  assert_eq!(fixed_length_value(&json!({"amount":0,"unit":"mm"})).ok().unwrap(),json!({"mm":0}));
  for invalid in [json!({"amount":-1,"unit":"mm"}),json!({"amount":0.1234567,"unit":"mm"}),json!({"amount":"12.5","unit":"mm"}),json!({"amount":i64::MAX,"unit":"cm"})]{
   assert!(matches!(fixed_length_value(&invalid),Err(e) if e.1=="INVALID_LENGTH_VALUE"));
  }
  assert!(matches!(fixed_length_value(&json!({"amount":20,"unit":"kg"})),Err(e) if e.1=="INVALID_LENGTH_UNIT"));
 }
 #[test]fn overall_length_is_exact_and_canonical(){
  let mm:LengthInput=serde_json::from_value(json!({"value":12.5,"unit":"mm"})).unwrap();
  let cm:LengthInput=serde_json::from_value(json!({"value":1.25,"unit":"cm"})).unwrap();
  let n=normalize_overall_length(&mm).ok().unwrap();
  assert_eq!(normalize_overall_length(&cm).ok(),Some(n));
  assert_eq!(n,12500000);
  assert_eq!(serde_json::to_value(canonical_measurements(Some(n))).unwrap(),json!({"overallLength":{"value":12.5,"unit":"mm"}}));
  assert_eq!(serde_json::to_value(canonical_measurements(Some(200000000))).unwrap(),json!({"overallLength":{"value":200,"unit":"mm"}}));
  assert_eq!(serde_json::to_value(canonical_measurements(None)).unwrap(),json!({"overallLength":null}));
 }
 #[test]fn measurement_rejects_incompatible_negative_and_implicit_clear(){
  let read=|v|serde_json::from_value::<LengthInput>(v).unwrap();
  assert!(matches!(normalize_overall_length(&read(json!({"value":20,"unit":"kg"}))),Err(e) if e.1=="INVALID_LENGTH_UNIT"));
  assert!(matches!(normalize_overall_length(&read(json!({"value":-1,"unit":"mm"}))),Err(e) if e.1=="INVALID_LENGTH_VALUE"));
  assert!(serde_json::from_value::<MeasurementsInput>(json!({"revision":2})).is_err());
  assert!(serde_json::from_value::<MeasurementsInput>(json!({"revision":2,"overallLength":null})).unwrap().overall_length.is_none());
 }
}
#[derive(Deserialize)]struct PackInput{revision:i64,pack_id:Uuid}
async fn pack_set(State(a):State<App>,Path((pid,vid)):Path<(String,String)>,Json(v):Json<PackInput>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;
 let status:Option<String>=sqlx::query_scalar("SELECT status FROM products WHERE id=$1 FOR UPDATE").bind(&pid).fetch_optional(&mut *tx).await?;
 if status.is_none(){return Err(notfound())}if status.as_deref()==Some("archived"){return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 let revision:Option<i64>=sqlx::query_scalar("SELECT revision FROM catalog_model_schema WHERE product_id=$1").bind(&pid).fetch_optional(&mut *tx).await?;
 if revision!=Some(v.revision){return Err(conflict("STALE_PRODUCT_MODEL"))}
 let exists:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_variant_tuples WHERE product_id=$1 AND variant_id=$2)").bind(&pid).bind(&vid).fetch_one(&mut *tx).await?;
 if !exists{return Err(notfound())}
 let r=sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1 FOR UPDATE").bind(v.pack_id).fetch_optional(&mut *tx).await?.ok_or_else(||bad("MASTER_NOT_FOUND"))?;
 if r.kind!="pack"{return Err(bad("MASTER_KIND_MISMATCH"))}if !r.active{return Err(bad("MASTER_INACTIVE"))}
 let locked:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_model_dimensions WHERE product_id=$1 AND role='pack')").bind(&pid).fetch_one(&mut *tx).await?;
 if locked{return Err(conflict("VARIANT_DIMENSION_LOCKED"))}
 sqlx::query("INSERT INTO catalog_variant_pack_refs(product_id,variant_id,pack_id) VALUES($1,$2,$3) ON CONFLICT(product_id,variant_id) DO UPDATE SET pack_id=excluded.pack_id").bind(&pid).bind(&vid).bind(r.id).execute(&mut *tx).await?;
 sqlx::query("UPDATE sellable_variants SET pack=$3 WHERE product_id=$1 AND variant_id=$2").bind(&pid).bind(&vid).bind(&r.name).execute(&mut *tx).await?;
 sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1").bind(r.id).execute(&mut *tx).await?;
 sqlx::query("UPDATE products SET revision=revision+1 WHERE id=$1").bind(&pid).execute(&mut *tx).await?;
 let revision:i64=sqlx::query_scalar("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1 RETURNING revision").bind(&pid).fetch_one(&mut *tx).await?;
 tx.commit().await?;crate::common::increment_catalog(&a).await;Ok(Json(json!({"revision":revision,"variant_id":vid,"pack_id":r.id,"pack":r.name})))
}
async fn refuse_delete(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{let r=sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1").bind(id).fetch_optional(&a.db).await?.ok_or_else(notfound)?;Err(conflict(if r.kind=="option"&&r.ever_used{"ATTRIBUTE_OPTION_IN_USE"}else{"REFERENCE_DELETE_NOT_SUPPORTED"}))}
pub fn staff()->Router<App>{Router::new().route("/admin/references",get(list).post(create)).route("/admin/references/{id}",axum::routing::put(edit).delete(refuse_delete)).route("/admin/products/{pid}/fixed-values",get(fixed_list)).route("/admin/products/{pid}/fixed-values/{did}",axum::routing::put(fixed_set)).route("/admin/products/{pid}/measurements",get(measurements_get).put(measurements_put)).route("/admin/products/{pid}/typed-variants/{vid}/pack",axum::routing::put(pack_set)).route("/admin/products/{id}/readiness",get(readiness_one)).route("/admin/readiness/products",get(readiness_list))}

#[derive(Clone,Debug,Serialize)]
pub struct ReadinessIssue{pub code:&'static str,pub scope:&'static str,pub target_id:String,pub section:&'static str,pub field:&'static str,pub message:&'static str}
#[derive(Clone,Debug,Serialize)]
pub struct Readiness{pub ready:bool,pub passed_count:usize,pub total_count:usize,pub blockers:Vec<ReadinessIssue>,pub warnings:Vec<ReadinessIssue>}
#[derive(FromRow)]
struct ReadinessFacts{id:String,name_ok:bool,category_ok:bool,primary_ok:bool,default_id:Option<String>,default_ready:bool,sale_ready:bool,dimensions_ok:bool,scope_ok:bool,fixed_ok:bool,option_counts:Vec<i64>}
const READINESS_SQL:&str=r#"SELECT p.id,length(trim(p.name))>0 AS name_ok,
 EXISTS(SELECT 1 FROM catalog_ref_categories pc JOIN catalog_refs c ON c.id=pc.category_id WHERE pc.product_id=p.id AND c.active AND c.kind='category') AS category_ok,
 length(trim(coalesce(p.image,'')))>0 AS primary_ok,p.default_variant_id AS default_id,
 EXISTS(SELECT 1 FROM catalog_public_ready_variants r WHERE r.product_id=p.id AND r.variant_id=p.default_variant_id) AS default_ready,
 EXISTS(SELECT 1 FROM sellable_variants v WHERE v.product_id=p.id AND v.active AND v.price_vnd>0 AND (NOT EXISTS(SELECT 1 FROM catalog_model_schema s WHERE s.product_id=p.id) OR EXISTS(SELECT 1 FROM catalog_typed_ready t WHERE t.product_id=v.product_id AND t.variant_id=v.variant_id))) AS sale_ready,
 NOT EXISTS(SELECT 1 FROM catalog_model_dimensions d WHERE d.product_id=p.id AND NOT EXISTS(SELECT 1 FROM catalog_dimension_options o WHERE o.product_id=d.product_id AND o.definition_id=d.definition_id)) AS dimensions_ok,
 NOT EXISTS(SELECT 1 FROM catalog_fixed_values f WHERE f.product_id=p.id AND (EXISTS(SELECT 1 FROM catalog_model_dimensions d WHERE d.product_id=f.product_id AND d.definition_id=f.definition_id) OR EXISTS(SELECT 1 FROM catalog_technical_definitions t WHERE t.product_id=f.product_id AND t.definition_id=f.definition_id))) AS scope_ok,
 NOT EXISTS(SELECT 1 FROM catalog_fixed_values f JOIN catalog_refs d ON d.id=f.definition_id LEFT JOIN catalog_refs r ON r.id=f.reference_id WHERE f.product_id=p.id AND (d.kind<>'definition' OR (d.value_kind='enum' AND (r.id IS NULL OR r.kind<>'option' OR r.parent_id IS DISTINCT FROM d.id)) OR (d.value_kind='master_reference' AND (r.id IS NULL OR r.kind IS DISTINCT FROM d.target_kind)))) AS fixed_ok,
 ARRAY(SELECT count(o.option_key)::bigint FROM catalog_model_dimensions d LEFT JOIN catalog_dimension_options o ON (o.product_id,o.definition_id)=(d.product_id,d.definition_id) WHERE d.product_id=p.id GROUP BY d.definition_id,d.position ORDER BY d.position) AS option_counts FROM products p"#;
fn from_facts(f:ReadinessFacts)->Readiness{
 let issue=|code,scope,target_id,section,field,message|ReadinessIssue{code,scope,target_id,section,field,message};
 let p=||f.id.clone();let mut blockers=Vec::new();let total_count=8;
 let checks=[
 (f.name_ok,"MISSING_NAME","overview","name","Nhập tên sản phẩm."),
 (f.category_ok,"INVALID_CATEGORY","overview","category","Chọn danh mục đang hoạt động."),
 (f.fixed_ok,"INVALID_FIXED_ATTRIBUTE","fixed-values","fixed_values","Kiểm tra giá trị thuộc tính cố định."),
 (f.scope_ok,"ATTRIBUTE_SCOPE_CONFLICT","fixed-values","definition","Mỗi thuộc tính chỉ được sử dụng trong một vai trò."),
 (f.dimensions_ok,"INVALID_VARIANT_DIMENSION","variants","dimensions","Kiểm tra nhóm tùy chọn và các giá trị hợp lệ."),
 (f.primary_ok,"MISSING_PRIMARY_MEDIA","media","primary_image","Thêm ảnh chính của sản phẩm."),
 (f.sale_ready,"NO_SALE_READY_VARIANT","variants","variants","Thiết lập ít nhất một phiên bản hoạt động với giá bán hợp lệ.")];
 for (passed,code,section,field,message) in checks{if !passed{blockers.push(issue(code,"product_model",p(),section,field,message))}}
 if f.default_id.is_none(){blockers.push(issue("DEFAULT_VARIANT_REQUIRED","product_model",p(),"default-variant","default_variant_id","Chọn phiên bản mặc định đang sẵn sàng bán."));}
 else if !f.default_ready{blockers.push(issue("DEFAULT_VARIANT_NOT_SALE_READY","variant",f.default_id.clone().unwrap_or_default(),"default-variant","default_variant_id","Phiên bản mặc định chưa đủ điều kiện bán."));}
 let mut warnings=vec![];
 if f.option_counts.iter().fold(1i64,|acc,n|acc.saturating_mul(*n))>100{warnings.push(issue("VARIANT_COMBINATION_WARNING","product_model",p(),"variants","dimensions","Có hơn 100 tổ hợp. Kiểm tra các phiên bản cần tạo."))}
 Readiness{ready:blockers.is_empty(),passed_count:total_count-blockers.len(),total_count,blockers,warnings}
}
pub async fn readiness_in(tx:&mut Tx<'_>,pid:&str)->Result<Readiness>{
 let f=sqlx::query_as::<_,ReadinessFacts>(&format!("{READINESS_SQL} WHERE p.id=$1")).bind(pid).fetch_one(&mut **tx).await?;
 Ok(from_facts(f))
}
async fn readiness_one(State(a):State<App>,Path(id):Path<String>)->Result<Json<Readiness>>{let mut tx=a.db.begin().await?;let result=readiness_in(&mut tx,&id).await?;tx.commit().await?;Ok(Json(result))}
async fn readiness_list(State(a):State<App>)->Result<Json<std::collections::BTreeMap<String,Readiness>>>{let facts=sqlx::query_as::<_,ReadinessFacts>(&format!("{READINESS_SQL} WHERE p.status='draft'")).fetch_all(&a.db).await?;Ok(Json(facts.into_iter().map(|f|(f.id.clone(),from_facts(f))).collect()))}

#[cfg(test)]
mod defensive_readiness_tests {
 use super::*;
 fn facts()->ReadinessFacts{ReadinessFacts{id:"draft-checked".into(),name_ok:true,category_ok:true,primary_ok:true,default_id:Some("ready-variant".into()),default_ready:true,sale_ready:true,dimensions_ok:true,scope_ok:true,fixed_ok:true,option_counts:vec![]}}
 // MODEL007 exact structured projection and arithmetic, not physical
 // nonpersistence or SQL predicate execution.
 #[test]
 fn readiness_reports_all_blockers_with_exact_target_and_counts(){
  let mut f=facts();f.name_ok=false;f.category_ok=false;f.primary_ok=false;f.default_id=None;f.default_ready=false;f.sale_ready=false;f.dimensions_ok=false;f.scope_ok=false;f.fixed_ok=false;
  let r=from_facts(f);assert!(!r.ready);assert_eq!((r.passed_count,r.total_count),(0,8));
  assert_eq!(r.blockers.iter().map(|i|i.code).collect::<Vec<_>>(),vec!["MISSING_NAME","INVALID_CATEGORY","INVALID_FIXED_ATTRIBUTE","ATTRIBUTE_SCOPE_CONFLICT","INVALID_VARIANT_DIMENSION","MISSING_PRIMARY_MEDIA","NO_SALE_READY_VARIANT","DEFAULT_VARIANT_REQUIRED"]);
  assert!(r.blockers.iter().all(|i|i.target_id=="draft-checked"&&i.scope=="product_model"&&!i.section.is_empty()&&!i.field.is_empty()&&!i.message.is_empty()));
  assert!(r.warnings.is_empty());
 }
 #[test]
 fn cartesian_warning_is_nonblocking_and_does_not_change_readiness_count(){
  let mut f=facts();f.option_counts=vec![10,10];let r=from_facts(f);assert!(r.ready);assert_eq!((r.passed_count,r.total_count),(8,8));assert!(r.warnings.is_empty());
  let mut f=facts();f.option_counts=vec![10,11];let r=from_facts(f);assert!(r.ready);assert_eq!((r.passed_count,r.total_count),(8,8));
  assert_eq!(r.warnings.len(),1);assert_eq!(r.warnings[0].code,"VARIANT_COMBINATION_WARNING");assert_eq!(r.warnings[0].section,"variants");assert_eq!(r.warnings[0].target_id,"draft-checked");
  let mut f=facts();f.fixed_ok=false;f.scope_ok=false;f.option_counts=vec![10,11];let r=from_facts(f);
  assert!(!r.ready);assert_eq!((r.passed_count,r.total_count),(6,8));assert_eq!(r.blockers.iter().map(|i|i.code).collect::<Vec<_>>(),vec!["INVALID_FIXED_ATTRIBUTE","ATTRIBUTE_SCOPE_CONFLICT"]);assert_eq!(r.warnings.len(),1);
 }
 #[test]
 fn existing_invalid_default_is_a_structured_publication_blocker() {
  let r=from_facts(ReadinessFacts{id:"draft-existing".into(),name_ok:true,category_ok:true,primary_ok:true,default_id:Some("zero-price".into()),default_ready:false,sale_ready:true,dimensions_ok:true,scope_ok:true,fixed_ok:true,option_counts:vec![]});
  assert!(!r.ready); assert_eq!(r.blockers.len(),1); let issue=&r.blockers[0];
  assert_eq!(issue.code,"DEFAULT_VARIANT_NOT_SALE_READY"); assert_eq!(issue.scope,"variant"); assert_eq!(issue.target_id,"zero-price"); assert_eq!(issue.field,"default_variant_id");
 }
}

#[cfg(test)]
mod reference_validation_tests{
 use super::*;
 fn input(kind:&str,value_kind:Option<&str>)->Input{
  serde_json::from_value(json!({"kind":kind,"code":"stable","name":"Display name","value_kind":value_kind,"revision":7})).unwrap()
 }
 fn old_ref(v:&Input,used:bool)->Ref{
  Ref{id:Uuid::from_u128(100),kind:v.kind.clone(),code:v.code.clone(),name:v.name.clone(),description:v.description.clone(),position:v.position,active:v.active.unwrap_or(true),parent_id:v.parent_id,value_kind:v.value_kind.clone(),unit:v.unit.clone(),unit_family:v.unit_family.clone(),target_kind:v.target_kind.clone(),swatch:v.swatch.clone(),selling_unit:v.selling_unit.clone(),quantity:v.quantity,base_unit:v.base_unit.clone(),ever_used:used,revision:7}
 }
 fn error(result:Result<()>)->Option<&'static str>{result.err().map(|e|e.1)}
 // SC-GREEN-MASTER-004: exercise the actual typed vocabulary validator.
 #[test]fn validates_each_definition_kind_and_rejects_incompatible_unit_or_reference_metadata(){
  for kind in ["text","boolean","enum"]{assert!(validate(&input("definition",Some(kind))).is_ok());}
  let mut number=input("definition",Some("number"));number.unit=Some("mm".into());number.unit_family=Some("length".into());
  assert!(validate(&number).is_ok());number.unit=Some("cm".into());assert!(validate(&number).is_ok());
  number.unit=Some("kg".into());assert_eq!(error(validate(&number)),Some("INVALID_LENGTH_UNIT"));
  number.unit=Some("mm".into());number.unit_family=Some("weight".into());assert_eq!(error(validate(&number)),Some("INVALID_LENGTH_UNIT"));
  let mut boolean=input("definition",Some("boolean"));boolean.unit=Some("mm".into());
  assert_eq!(error(validate(&boolean)),Some("INVALID_LENGTH_UNIT"));boolean.unit=None;boolean.target_kind=Some("pack".into());
  assert_eq!(error(validate(&boolean)),Some("MASTER_KIND_MISMATCH"));
  let mut master=input("definition",Some("master_reference"));
  for target in ["material","finish","pack"]{master.target_kind=Some(target.into());assert!(validate(&master).is_ok());}
  master.target_kind=Some("category".into());assert_eq!(error(validate(&master)),Some("MASTER_KIND_MISMATCH"));
  assert_eq!(error(validate(&input("definition",Some("unsupported")))),Some("INVALID_VALUE_KIND"));
  assert_eq!(error(validate(&input("material",Some("text")))),Some("INVALID_VALUE_KIND"));
 }
 // SC-GREEN-MASTER-001/005/008: pure shape only; parent ownership/activity
 // and actual uniqueness remain transactional, not certified by this test.
 #[test]fn parent_and_pack_metadata_are_scoped_to_their_correct_reference_kinds(){
  let parent=Uuid::from_u128(101);
  let mut category=input("category",None);assert!(validate(&category).is_ok());category.parent_id=Some(parent);assert!(validate(&category).is_ok());
  let mut option=input("option",None);assert_eq!(error(validate(&option)),Some("INVALID_REFERENCE_PARENT"));
  option.parent_id=Some(parent);assert!(validate(&option).is_ok());
  let mut material=input("material",None);material.parent_id=Some(parent);assert_eq!(error(validate(&material)),Some("INVALID_REFERENCE_PARENT"));
  material.parent_id=None;material.quantity=Some(1);assert_eq!(error(validate(&material)),Some("INVALID_PACK_SELLING_UNIT"));
  let mut pack=input("pack",None);pack.selling_unit=Some("Bộ".into());pack.base_unit=Some("chiếc".into());pack.quantity=Some(6);
  assert!(validate(&pack).is_ok());pack.quantity=Some(0);assert_eq!(error(validate(&pack)),Some("INVALID_PACK_SELLING_UNIT"));
  pack.quantity=Some(6);pack.base_unit=None;assert_eq!(error(validate(&pack)),Some("INVALID_PACK_SELLING_UNIT"));
 }
 #[test]fn swatches_are_only_valid_for_finish_and_option_with_local_path_metadata(){
  let mut finish=input("finish",None);finish.swatch=Some("/assets/finish.png".into());assert!(validate(&finish).is_ok());
  for bad_path in ["https://example.invalid/swatch.png","//example.invalid/swatch.png","/assets\\bad.png"]{
   finish.swatch=Some(bad_path.into());assert_eq!(error(validate(&finish)),Some("INVALID_SWATCH"));
  }
  let mut option=input("option",None);option.parent_id=Some(Uuid::from_u128(102));option.swatch=Some("/assets/option.webp".into());assert!(validate(&option).is_ok());
  let mut material=input("material",None);material.swatch=Some("/assets/material.png".into());assert_eq!(error(validate(&material)),Some("INVALID_SWATCH"));
 }
 // MASTER005/007/008: test the same edit guard called inside save's
 // transaction, without fabricating a database state/lock test.
 #[test]fn used_reference_allows_display_edits_but_rejects_semantic_change_and_stale_version(){
  let mut v=input("definition",Some("number"));v.unit=Some("mm".into());
  let old=old_ref(&v,true);v.name="Renamed".into();v.description="New description".into();v.position=9;v.active=Some(false);
  assert!(validate_reference_edit(&old,&v).is_ok());
  v.unit=Some("cm".into());assert_eq!(error(validate_reference_edit(&old,&v)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
  v.unit=Some("mm".into());v.code="new-key".into();assert_eq!(error(validate_reference_edit(&old,&v)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
  v.code=old.code.clone();v.value_kind=Some("text".into());assert_eq!(error(validate_reference_edit(&old,&v)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
  v.value_kind=old.value_kind.clone();v.revision=Some(6);assert_eq!(error(validate_reference_edit(&old,&v)),Some("STALE_REFERENCE"));
  let mut reference=input("definition",Some("master_reference"));reference.target_kind=Some("material".into());let old=old_ref(&reference,true);
  reference.target_kind=Some("pack".into());assert_eq!(error(validate_reference_edit(&old,&reference)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
 }
 #[test]fn used_option_cannot_move_definition_and_master_kind_is_always_immutable(){
  let mut option=input("option",None);option.parent_id=Some(Uuid::from_u128(103));let old=old_ref(&option,true);
  option.name="New label".into();option.position=5;option.swatch=Some("/assets/option.png".into());assert!(validate_reference_edit(&old,&option).is_ok());
  option.parent_id=Some(Uuid::from_u128(104));assert_eq!(error(validate_reference_edit(&old,&option)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
  option.parent_id=old.parent_id;option.code="new-code".into();assert_eq!(error(validate_reference_edit(&old,&option)),Some("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"));
  let mut material=input("material",None);let old=old_ref(&material,false);material.kind="finish".into();
  assert_eq!(error(validate_reference_edit(&old,&material)),Some("REFERENCE_KIND_IMMUTABLE"));
 }
}
