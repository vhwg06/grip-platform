//! Typed Catalog vocabulary, optimistic edits and reference-safe deactivation.
use crate::common::{App,Result,bad,conflict,notfound,text_in,valid_id};
use axum::{Json,Router,extract::{Path,State},routing::get};
use serde::{Deserialize,Serialize};
use serde_json::{Value,json};
use sqlx::{FromRow,Postgres,Transaction};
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
async fn save(a:App,id:Option<Uuid>,v:Input)->Result<Json<Ref>>{validate(&v)?;let mut tx=a.db.begin().await?;
 // Serialize hierarchy changes, including simultaneous opposite reparent commands.
 sqlx::query("LOCK TABLE catalog_refs IN SHARE ROW EXCLUSIVE MODE").execute(&mut *tx).await?;
 let old=if let Some(id)=id{Some(sqlx::query_as::<_,Ref>("SELECT * FROM catalog_refs WHERE id=$1").bind(id).fetch_one(&mut *tx).await?)}else{None};
 if let Some(o)=&old{
 if Some(o.revision)!=v.revision{return Err(conflict("STALE_REFERENCE"))}
 if o.kind!=v.kind{return Err(conflict("REFERENCE_KIND_IMMUTABLE"))}
 if o.ever_used && (o.code!=v.code||o.value_kind!=v.value_kind||o.unit!=v.unit||o.target_kind!=v.target_kind||(o.kind=="option"&&o.parent_id!=v.parent_id)){return Err(conflict("ATTRIBUTE_DEFINITION_SEMANTIC_IMMUTABLE"))}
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
 if r.kind=="pack"&&old.as_ref().is_some_and(|o|o.name!=r.name){sqlx::query("UPDATE sellable_variants v SET pack=$2 FROM catalog_variant_pack_refs a WHERE (v.product_id,v.variant_id)=(a.product_id,a.variant_id) AND a.pack_id=$1").bind(key).bind(&r.name).execute(&mut *tx).await?;}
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
 Some("number")=>{let amount=v.value.get("amount").and_then(Value::as_i64).ok_or_else(||bad("INVALID_LENGTH_VALUE"))?;let mul=match v.value.get("unit").and_then(Value::as_str){Some("cm")=>10,Some("mm")=>1,_=>return Err(bad("INVALID_LENGTH_UNIT"))};json!({"mm":amount.checked_mul(mul).ok_or_else(||bad("INVALID_LENGTH_VALUE"))?})},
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
 tx.commit().await?;Ok(Json(json!({"definition_id":did,"value":normalized,"reference_id":target,"revision":rev})))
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
pub fn staff()->Router<App>{Router::new().route("/admin/references",get(list).post(create)).route("/admin/references/{id}",axum::routing::put(edit).delete(refuse_delete)).route("/admin/products/{pid}/fixed-values",get(fixed_list)).route("/admin/products/{pid}/fixed-values/{did}",axum::routing::put(fixed_set)).route("/admin/products/{pid}/typed-variants/{vid}/pack",axum::routing::put(pack_set))}
