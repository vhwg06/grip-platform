//! Explicit opt-in, ordered product schema. Existing SKUs are never guessed from localized labels.
use axum::{extract::{Path,State},Json,Router,routing::{get,post}};
use serde::{Deserialize,Serialize};use serde_json::{json,Value};
use sqlx::{PgConnection,Postgres,Transaction};use std::collections::{BTreeMap,BTreeSet};use uuid::Uuid;
use crate::common::{App,Result,bad,conflict,notfound,text_in};
type Selection=BTreeMap<String,Value>;type Tx<'a>=Transaction<'a,Postgres>;
#[derive(Clone,Serialize,Deserialize)]pub struct Choice{pub value:Value,pub label:String,pub key:String,pub active:bool,#[serde(skip_serializing)]reference_id:Option<Uuid>}
#[derive(Clone,Serialize)]pub struct Dim{pub definition_id:Uuid,pub code:String,pub label:String,pub role:String,pub active:bool,pub kind:String,pub values:Vec<Choice>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct DimIn{definition_id:Uuid,role:String,values:Vec<Value>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct SchemaIn{revision:i64,dimensions:Vec<DimIn>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Generate{revision:i64,selected:Vec<Selection>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Create{revision:i64,selection:Selection,sku:String,label:Option<String>}
pub fn staff()->Router<App>{Router::new().route("/admin/products/{id}/dimensions",get(get_schema).put(set_schema))
 .route("/admin/products/{id}/combinations/preview",post(preview)).route("/admin/products/{id}/combinations/generate",post(generate)).route("/admin/products/{id}/variants/create",post(create)).route("/admin/products/{id}/typed-variants",get(tuple_list)).route("/admin/products/{id}/typed-variants/{vid}",axum::routing::put(update_sellable))
 .route("/admin/products/{id}/technical-definitions",get(technical_defs).put(set_technical_defs))
 .route("/admin/products/{id}/typed-variants/{vid}/technical",get(technical_get).put(technical_set))
 .route("/admin/products/{id}/merchandising",get(merch_get).put(merch_put)).route("/admin/products/{id}/storefront-preview",get(crate::catalog_public::preview)).route("/admin/products/{id}/gallery",get(gallery_get).put(gallery_set))
 .route("/admin/products/{id}/typed-variants/{vid}/gallery",get(variant_gallery_get).put(variant_gallery_set)).route("/admin/products/{id}/typed-variants/bulk-media",post(bulk_variant_media))}
async fn model_lock(tx:&mut Tx<'_>,pid:&str)->Result<String>{let s:Option<String>=sqlx::query_scalar("SELECT status FROM products WHERE id=$1 FOR UPDATE").bind(pid).fetch_optional(&mut **tx).await?;s.ok_or_else(notfound)}
async fn rev(db:&mut PgConnection,pid:&str)->Result<i64>{Ok(sqlx::query_scalar("SELECT revision FROM catalog_model_schema WHERE product_id=$1").bind(pid).fetch_optional(db).await?.unwrap_or(0))}
async fn bump(tx:&mut Tx<'_>,pid:&str)->Result<i64>{
 sqlx::query("UPDATE products SET revision=revision+1 WHERE id=$1").bind(pid).execute(&mut **tx).await?;
 Ok(sqlx::query_scalar("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1 RETURNING revision").bind(pid).fetch_one(&mut **tx).await?)}
async fn guard(tx:&mut Tx<'_>,pid:&str,revision:i64)->Result<String>{let status=model_lock(tx,pid).await?;if status=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}if rev(&mut **tx,pid).await?!=revision{return Err(conflict("STALE_PRODUCT_MODEL"))}Ok(status)}
pub async fn schema(db:&mut PgConnection,pid:&str)->Result<Vec<Dim>>{
 let dims=sqlx::query_as::<_,(Uuid,String,String,String,bool,String)>("SELECT md.definition_id,d.code,d.name,md.role,d.active,d.value_kind FROM catalog_model_dimensions md JOIN catalog_refs d ON d.id=md.definition_id WHERE md.product_id=$1 ORDER BY md.position,d.code").bind(pid).fetch_all(&mut *db).await?;
 let opts=sqlx::query_as::<_,(Uuid,Value,String,String,bool,Option<Uuid>)>("SELECT o.definition_id,o.source_value,coalesce(r.name,o.label),o.option_key,coalesce(r.active,true),o.reference_id FROM catalog_dimension_options o LEFT JOIN catalog_refs r ON r.id=o.reference_id WHERE o.product_id=$1 ORDER BY o.position,o.option_key").bind(pid).fetch_all(&mut *db).await?;
 Ok(dims.into_iter().map(|(id,code,label,role,active,kind)|Dim{definition_id:id,code,label,role,active,kind,values:opts.iter().filter(|o|o.0==id).map(|(_,value,label,key,a,r)|Choice{value:value.clone(),label:label.clone(),key:key.clone(),active:active&&*a,reference_id:*r}).collect()}).collect())
}
async fn get_schema(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;let _=model_lock(&mut tx,&pid).await?;let r=rev(&mut tx,&pid).await?;let d=schema(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"dimensions":d})))}
fn spaced(s:&str)->String{s.split_whitespace().collect::<Vec<_>>().join(" ")}
pub(crate) fn length(v:&Value)->Option<(i64,String)>{
 let amount=v.get("amount")?;let s=amount.as_number()?.to_string();let unit=v.get("unit")?.as_str()?;let scale=match unit{"mm"=>1i64,"cm"=>10,_=>return None};let (a,b)=s.split_once('.').unwrap_or((&s,""));
 if a.is_empty()||a.starts_with('-')||!a.bytes().all(|b|b.is_ascii_digit())||b.len()>6||!b.bytes().all(|b|b.is_ascii_digit()){return None}
 let n=format!("{a}{b:0<6}").parse::<i64>().ok()?.checked_mul(scale)?;Some((n,format!("{s} {unit}")))
}
fn raw_norm(kind:&str,v:&Value)->Option<String>{match kind{
 "number"=>Some(format!("n:{}",length(v)?.0)),"text"=>{let s=spaced(v.as_str()?);if !text_in(&s,1,160){return None}Some(format!("t:{}",s.to_lowercase()))},
 "boolean"=>Some(format!("b:{}",v.as_bool()?)),"enum"|"master_reference"=>Some(format!("r:{}",Uuid::parse_str(v.as_str()?).ok()?)),_=>None}}
fn find_opt<'a>(d:&'a Dim,v:&Value)->Option<&'a Choice>{let normalized=raw_norm(&d.kind,v)?;d.values.iter().find(|o|raw_norm(&d.kind,&o.value).as_deref()==Some(&normalized))}
fn esc(s:&str)->String{s.replace('%',"%25").replace('|',"%7C").replace('=',"%3D")}
fn exact<'a>(d:&'a[Dim],s:&Selection,allow_retired:bool)->Result<(String,Vec<(&'a Dim,&'a Choice)>)>{
 if s.keys().any(|k|!d.iter().any(|v|v.definition_id.to_string()==*k)){return Err(bad("UNEXPECTED_DIMENSION_VALUE"))}
 let mut tuple=Vec::new();let mut stable=Vec::new();for dim in d{let val=s.get(&dim.definition_id.to_string()).ok_or_else(||bad("MISSING_DIMENSION_VALUE"))?;let v=find_opt(dim,val).ok_or_else(||bad("INVALID_DIMENSION_VALUE"))?;
 if !allow_retired && (!dim.active||!v.active){return Err(bad(if !dim.active{"ATTRIBUTE_DEFINITION_INACTIVE"}else if dim.kind=="enum"{"ATTRIBUTE_OPTION_INACTIVE"}else if dim.kind=="master_reference"{"MASTER_INACTIVE"}else{"INVALID_DIMENSION_VALUE"}))}stable.push((dim.code.clone(),v.key.clone()));tuple.push((dim,v))}
 stable.sort();Ok((stable.iter().map(|(k,v)|format!("{}={}",esc(k),esc(v))).collect::<Vec<_>>().join("|"),tuple))
}
async fn build_choice(db:&mut PgConnection,did:Uuid,kind:&str,target:Option<&str>,v:&Value,old:&[Dim])->Result<Choice>{
 let normalized=raw_norm(kind,v).ok_or_else(||bad("INVALID_DIMENSION_VALUE"))?;let mut refid=None;let mut key=normalized.clone();
 let (label,active)=if kind=="enum"||kind=="master_reference"{let id=Uuid::parse_str(v.as_str().unwrap_or("")).map_err(|_|bad("INVALID_DIMENSION_VALUE"))?;
 let (rk,code,name,parent,active):(String,String,String,Option<Uuid>,bool)=sqlx::query_as("SELECT kind,code,name,parent_id,active FROM catalog_refs WHERE id=$1 FOR SHARE").bind(id).fetch_optional(&mut *db).await?.ok_or_else(||bad("INVALID_DIMENSION_VALUE"))?;
 if kind=="enum" && (rk!="option"||parent!=Some(did)){return Err(bad("ATTRIBUTE_OPTION_NOT_FOUND"))} if kind=="master_reference"&&Some(rk.as_str())!=target{return Err(bad("MASTER_KIND_MISMATCH"))}
 if kind=="enum"{key=format!("e:{code}")}refid=Some(id);(name,active)
 }else{(if kind=="number"{length(v).unwrap().1}else if kind=="boolean"{if v==&json!(true){"Có".into()}else{"Không".into()}}else{spaced(v.as_str().unwrap_or(""))},true)};
 if !active&&!old.iter().any(|d|d.definition_id==did&&d.values.iter().any(|o|o.key==key)){return Err(bad("INVALID_DIMENSION_VALUE"))}
 Ok(Choice{value:v.clone(),label,key,active,reference_id:refid})
}
// Pack dimensions determine the selling unit, so a display label or a
// reference to another master kind cannot stand in for a Pack identity.
fn pack_dimension_role_allowed(role:&str,kind:&str,target:Option<&str>)->bool{
 role!="pack"||(kind=="master_reference"&&target==Some("pack"))
}
// Deterministic schema shape/identity guards, with reference ownership and
// used-option checks still performed by the transactional command.
fn validate_initial_schema_revision(status:&str,existing:i64,revision:i64)->Result<()>{
 if revision==0&&(existing!=0||status!="draft"){return Err(conflict("VARIANT_DIMENSION_LOCKED"))}Ok(())
}
fn validate_dimension_input(i:&DimIn,ids:&mut BTreeSet<Uuid>,roles:&mut BTreeSet<String>)->Result<()>{
 if !ids.insert(i.definition_id)||i.role!="other"&&!roles.insert(i.role.clone()){return Err(bad("VARIANT_DIMENSION_DUPLICATED"))}
 if !matches!(i.role.as_str(),"finish"|"size"|"pack"|"other")||i.values.is_empty()||i.values.len()>1000{return Err(bad("INVALID_DIMENSION_VALUE"))}Ok(())
}
fn validate_schema_structure(status:&str,existing:i64,old:&[Dim],built:&[Dim])->Result<()>{
 if existing>0||status!="draft"{if old.len()!=built.len()||old.iter().any(|o|!built.iter().any(|n|n.definition_id==o.definition_id&&n.role==o.role)){return Err(conflict("VARIANT_DIMENSION_LOCKED"))}}Ok(())
}
async fn set_schema(State(a):State<App>,Path(pid):Path<String>,Json(req):Json<SchemaIn>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let status=guard(&mut tx,&pid,req.revision).await?;let old=schema(&mut tx,&pid).await?;
 if req.dimensions.len()>12{return Err(bad("VARIANT_COMBINATION_LIMIT_EXCEEDED"))}
 let existing:i64=sqlx::query_scalar("SELECT count(*) FROM sellable_variants WHERE product_id=$1").bind(&pid).fetch_one(&mut *tx).await?;
 validate_initial_schema_revision(&status,existing,req.revision)?;
 let mut ids=BTreeSet::new();let mut roles=BTreeSet::new();let mut built=Vec::new();
 for i in &req.dimensions{validate_dimension_input(i,&mut ids,&mut roles)?;
 let (code,label,active,kind,target):(String,String,bool,String,Option<String>)=sqlx::query_as("SELECT code,name,active,value_kind,target_kind FROM catalog_refs WHERE id=$1 AND kind='definition' FOR SHARE").bind(i.definition_id).fetch_optional(&mut *tx).await?.ok_or_else(||bad("ATTRIBUTE_DEFINITION_NOT_FOUND"))?;
 if !active&&!old.iter().any(|x|x.definition_id==i.definition_id){return Err(bad("ATTRIBUTE_DEFINITION_INACTIVE"))}
 let fixed:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_fixed_values WHERE product_id=$1 AND definition_id=$2 UNION ALL SELECT 1 FROM catalog_technical_definitions WHERE product_id=$1 AND definition_id=$2)").bind(&pid).bind(i.definition_id).fetch_one(&mut *tx).await?;if fixed{return Err(bad("ATTRIBUTE_SCOPE_CONFLICT"))}
 if !pack_dimension_role_allowed(&i.role,&kind,target.as_deref()){return Err(bad("MASTER_KIND_MISMATCH"))}
 let mut values=vec![];let mut keys=BTreeSet::new();for value in &i.values{let o=build_choice(&mut tx,i.definition_id,&kind,target.as_deref(),value,&old).await?;if !keys.insert(o.key.clone()){return Err(bad("INVALID_DIMENSION_VALUE"))}values.push(o)}
 built.push(Dim{definition_id:i.definition_id,code,label,role:i.role.clone(),active,kind,values});
 }
 validate_schema_structure(&status,existing,&old,&built)?;
 sqlx::query("INSERT INTO catalog_model_schema VALUES($1,0) ON CONFLICT DO NOTHING").bind(&pid).execute(&mut *tx).await?;
 for d in &old{let new=built.iter().find(|b|b.definition_id==d.definition_id);for o in &d.values{if new.is_none_or(|n|!n.values.iter().any(|x|x.key==o.key)){
 let used:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_tuple_values WHERE product_id=$1 AND definition_id=$2 AND option_key=$3)").bind(&pid).bind(d.definition_id).bind(&o.key).fetch_one(&mut *tx).await?;if used{return Err(conflict("VARIANT_DIMENSION_LOCKED"))}
 sqlx::query("DELETE FROM catalog_dimension_options WHERE product_id=$1 AND definition_id=$2 AND option_key=$3").bind(&pid).bind(d.definition_id).bind(&o.key).execute(&mut *tx).await?;}}
 if new.is_none(){sqlx::query("DELETE FROM catalog_model_dimensions WHERE product_id=$1 AND definition_id=$2").bind(&pid).bind(d.definition_id).execute(&mut *tx).await?;}}
 for(pos,d)in built.iter().enumerate(){sqlx::query("INSERT INTO catalog_model_dimensions VALUES($1,$2,$3,$4) ON CONFLICT(product_id,definition_id) DO UPDATE SET role=excluded.role,position=excluded.position").bind(&pid).bind(d.definition_id).bind(&d.role).bind(pos as i32).execute(&mut *tx).await?;
 sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1 AND NOT ever_used").bind(d.definition_id).execute(&mut *tx).await?;
 for (idx,o) in d.values.iter().enumerate(){sqlx::query("INSERT INTO catalog_dimension_options VALUES($1,$2,$3,$4,$5,$6,$7) ON CONFLICT(product_id,definition_id,option_key) DO UPDATE SET source_value=excluded.source_value,label=excluded.label,position=excluded.position").bind(&pid).bind(d.definition_id).bind(&o.key).bind(&o.value).bind(&o.label).bind(o.reference_id).bind(idx as i32).execute(&mut *tx).await?;
 if let Some(r)=o.reference_id{sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1 AND NOT ever_used").bind(r).execute(&mut *tx).await?;}}}
 let r=bump(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"dimensions":built})))
}
fn combos(d:&[Dim])->Result<(usize,Vec<Selection>)>{let mut total=1usize;for dim in d{total=total.checked_mul(dim.values.len()).filter(|n|*n<=1000).ok_or_else(||bad("VARIANT_COMBINATION_LIMIT_EXCEEDED"))?}
 let mut rows=vec![BTreeMap::new()];for dim in d{let mut next=Vec::new();for row in rows{for o in &dim.values{let mut x=row.clone();x.insert(dim.definition_id.to_string(),o.value.clone());next.push(x)}}rows=next}Ok((total,rows))}
async fn known(db:&mut PgConnection,pid:&str)->Result<BTreeMap<String,String>>{Ok(sqlx::query_as::<_,(String,String)>("SELECT canonical,variant_id FROM catalog_variant_tuples WHERE product_id=$1").bind(pid).fetch_all(&mut *db).await?.into_iter().collect())}
// Resolve the same current fixed Pack identity as catalog_current_variants.
// A Pack dimension owns selling-unit identity instead of fixed inheritance.
// The reference lock prevents retirement racing either current read or insert.
async fn read_inherited_fixed_pack(tx:&mut Tx<'_>,pid:&str,has_pack_dimension:bool)->Result<Option<(String,bool)>>{
 if has_pack_dimension{return Ok(None)}
 Ok(sqlx::query_as::<_,(String,bool)>("SELECT r.name,r.active FROM catalog_fixed_values f JOIN catalog_refs d ON d.id=f.definition_id JOIN catalog_refs r ON r.id=f.reference_id WHERE f.product_id=$1 AND d.value_kind='master_reference' AND d.target_kind='pack' AND r.kind='pack' ORDER BY d.position,d.id LIMIT 1 FOR SHARE OF r").bind(pid).fetch_optional(&mut **tx).await?)
}
fn combination_preview_status(existing:bool,tuple_active:bool,fixed_pack_retired:bool)->(&'static str,Option<&'static str>){
 if existing{("existing",None)}
 else if fixed_pack_retired{("excluded",Some("MASTER_INACTIVE"))}
 else if !tuple_active{("excluded",None)}
 else{("new",None)}
}
async fn preview(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;let _=model_lock(&mut tx,&pid).await?;let r=rev(&mut tx,&pid).await?;if r==0{return Err(bad("VARIANT_DIMENSION_LOCKED"))}let d=schema(&mut tx,&pid).await?;let stored=known(&mut tx,&pid).await?;let(total,ss)=combos(&d)?;let mut rows=vec![];
 let fixed_pack=read_inherited_fixed_pack(&mut tx,&pid,d.iter().any(|dim|dim.role=="pack")).await?;
 let fixed_pack_retired=fixed_pack.as_ref().is_some_and(|(_,active)|!*active);
 for s in ss{let (k,opts)=exact(&d,&s,true)?;let(status,excluded_reason)=combination_preview_status(stored.contains_key(&k),opts.iter().all(|(d,o)|d.active&&o.active),fixed_pack_retired);rows.push(json!({"selection":s,"canonical":k,"status":status,"excluded_reason":excluded_reason,"variant_id":stored.get(&k)}));}
 tx.commit().await?;Ok(Json(json!({"revision":r,"total":total,"warning":if total>100{Some("VARIANT_COMBINATION_WARNING")}else{None},"rows":rows})))}
// A Pack dimension was validated by exact(..., false). Otherwise the new
// variant inherits the model's current fixed Pack, which must still be active.
fn new_variant_pack_label<'a>(dimension_pack:Option<&'a str>,fixed_pack:Option<(&'a str,bool)>)->Result<&'a str>{
 if let Some(label)=dimension_pack{return Ok(label)}
 match fixed_pack{Some((name,true))=>Ok(name),Some((_,false))=>Err(bad("MASTER_INACTIVE")),None=>Ok("")}
}
async fn insert_variant(tx:&mut Tx<'_>,pid:&str,sku:Option<&str>,name:Option<&str>,key:&str,opts:&[(&Dim,&Choice)])->Result<String>{
 let id=Uuid::new_v4().simple().to_string();let generated=format!("gr-{}",id);let sku=sku.unwrap_or(&generated).trim().to_lowercase();
 if !text_in(&sku,1,120){return Err(bad("INVALID_SKU"))}
 let label=name.map(str::to_owned).unwrap_or_else(||if opts.is_empty(){"Mặc định".into()}else {opts.iter().map(|(_,o)|o.label.as_str()).collect::<Vec<_>>().join(" · ").chars().take(120).collect()});
 if !text_in(&label,1,120){return Err(bad("INVALID_DIMENSION_VALUE"))}
 let role=|k:&str|opts.iter().find(|(d,_)|d.role==k).map(|(_,o)|o.label.as_str()).unwrap_or("");
 // Recheck the current Pack even after a preview: it may have retired.
 let dimension_pack=opts.iter().find(|(d,_)|d.role=="pack").map(|(_,o)|o.label.as_str());
 let fixed_pack=read_inherited_fixed_pack(tx,pid,dimension_pack.is_some()).await?;
 let pack=new_variant_pack_label(dimension_pack,fixed_pack.as_ref().map(|(name,active)|(name.as_str(),*active)))?;
 let exists:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM sellable_variants WHERE lower(trim(sku))=$1)").bind(&sku).fetch_one(&mut **tx).await?;
 if exists{return Err(conflict("SKU_ALREADY_EXISTS"))}
 let n=sqlx::query("INSERT INTO sellable_variants(product_id,variant_id,sku,label,price_vnd,finish,size_label,pack,active) VALUES($1,$2,$3,$4,0,$5,$6,$7,false) ON CONFLICT DO NOTHING")
 .bind(pid).bind(&id).bind(&sku).bind(label).bind(role("finish")).bind(role("size")).bind(pack).execute(&mut **tx).await?.rows_affected();if n==0{return Err(conflict("SKU_ALREADY_EXISTS"))}
 sqlx::query("INSERT INTO inventory VALUES($1,$2,0)").bind(pid).bind(&id).execute(&mut **tx).await?;
 sqlx::query("INSERT INTO catalog_variant_tuples VALUES($1,$2,$3)").bind(pid).bind(&id).bind(key).execute(&mut **tx).await?;
 for(d,o)in opts{sqlx::query("INSERT INTO catalog_tuple_values VALUES($1,$2,$3,$4)").bind(pid).bind(&id).bind(d.definition_id).bind(&o.key).execute(&mut **tx).await?;}Ok(id)
}
// Older generation requests may replay only already-known canonical
// selections; new persistence still requires the current exact revision.
fn check_generation_replay(current:i64,requested:i64,dims:&[Dim],selected:&[Selection],existing:&BTreeMap<String,String>)->Result<()>{
 if current!=requested&&(requested>current||selected.is_empty()||!selected.iter().all(|s|exact(dims,s,true).ok().is_some_and(|(k,_)|existing.contains_key(&k)))){return Err(conflict("STALE_PRODUCT_MODEL"))}
 Ok(())
}
fn check_generation_capacity(dims:&[Dim],selected:&[Selection],existing:&BTreeMap<String,String>)->Result<()>{
 let n_new=selected.iter().filter_map(|s|exact(dims,s,false).ok().map(|v|v.0)).filter(|k|!existing.contains_key(k)).collect::<BTreeSet<_>>().len();
 if existing.len()+n_new>500{return Err(bad("VARIANT_COMBINATION_LIMIT_EXCEEDED"))}Ok(())
}
fn check_manual_variant_identity(existing:&BTreeMap<String,String>,key:&str)->Result<()>{
 if existing.contains_key(key){return Err(conflict("DUPLICATE_VARIANT_COMBINATION"))}if existing.len()>=500{return Err(bad("VARIANT_COMBINATION_LIMIT_EXCEEDED"))}Ok(())
}
async fn generate(State(a):State<App>,Path(pid):Path<String>,Json(g):Json<Generate>)->Result<Json<Value>>{
 if g.selected.len()>1000{return Err(bad("VARIANT_COMBINATION_LIMIT_EXCEEDED"))}
 let mut tx=a.db.begin().await?;let status=model_lock(&mut tx,&pid).await?;if status=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 let current=rev(&mut tx,&pid).await?;if current==0||g.revision<=0{return Err(bad("VARIANT_DIMENSION_LOCKED"))}
 let dims=schema(&mut tx,&pid).await?;let mut existing=known(&mut tx,&pid).await?;
 check_generation_replay(current,g.revision,&dims,&g.selected,&existing)?;
 let (cartesian,_)=combos(&dims)?;
 check_generation_capacity(&dims,&g.selected,&existing)?;
 let mut results=vec![];let mut changed=false;
 for (idx,s) in g.selected.iter().enumerate(){match exact(&dims,s,true){Err(e)=>results.push(json!({"index":idx,"status":"failed","error":e.1})),Ok((key,opts))=>{
 if let Some(id)=existing.get(&key){results.push(json!({"index":idx,"status":"existing","variant_id":id}));continue}
 if let Err(e)=exact(&dims,s,false){results.push(json!({"index":idx,"status":"failed","error":e.1}));continue}
 let id=match insert_variant(&mut tx,&pid,None,None,&key,&opts).await{Ok(id)=>id,Err(e) if e.1=="MASTER_INACTIVE"=>{results.push(json!({"index":idx,"status":"failed","error":e.1}));continue},Err(e)=>return Err(e)};existing.insert(key,id.clone());changed=true;results.push(json!({"index":idx,"status":"created","variant_id":id}))}}}
 let r=if changed{bump(&mut tx,&pid).await?}else{current};tx.commit().await?;Ok(Json(json!({"revision":r,"results":results,"warning":if cartesian>100{Some("VARIANT_COMBINATION_WARNING")}else{None}})))
}
async fn create(State(a):State<App>,Path(pid):Path<String>,Json(c):Json<Create>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;guard(&mut tx,&pid,c.revision).await?;if c.revision==0{return Err(bad("VARIANT_DIMENSION_LOCKED"))}let d=schema(&mut tx,&pid).await?;let(k,opts)=exact(&d,&c.selection,false)?;
 let e=known(&mut tx,&pid).await?;check_manual_variant_identity(&e,&k)?;
 let id=insert_variant(&mut tx,&pid,Some(&c.sku),c.label.as_deref(),&k,&opts).await?;let r=bump(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"variant_id":id,"status":"created"})))
}
/// Read typed tuple choices as stable source values; no historical ID is inferred from a display label.
pub async fn public_tuples(db:&mut PgConnection,pid:&str)->Result<BTreeMap<String,Selection>>{
 let ds=schema(db,pid).await?;let ids=sqlx::query_scalar::<_,String>("SELECT variant_id FROM catalog_typed_ready WHERE product_id=$1").bind(pid).fetch_all(&mut *db).await?;
 let mut out:BTreeMap<String,Selection>=ids.into_iter().map(|i|(i,BTreeMap::new())).collect();
 for (v,d,k) in sqlx::query_as::<_,(String,Uuid,String)>("SELECT variant_id,definition_id,option_key FROM catalog_tuple_values WHERE product_id=$1").bind(pid).fetch_all(&mut *db).await?{
  if let Some(sel)=out.get_mut(&v){if let Some(o)=ds.iter().find(|x|x.definition_id==d).and_then(|x|x.values.iter().find(|o|o.key==k)){sel.insert(d.to_string(),o.value.clone());}}
 }Ok(out)
}
pub fn matches_public(dims:&[Dim],sel:&Selection,stored:&Selection)->bool{match(exact(dims,sel,true),exact(dims,stored,true)){(Ok((a,_)),Ok((b,_)))=>a==b,_=>false}}
pub fn compatible_option(dim:&Dim,a:&Value,b:&Value)->bool{find_opt(dim,a).zip(find_opt(dim,b)).is_some_and(|(a,b)|a.key==b.key)}

async fn tuple_list(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let _=model_lock(&mut tx,&pid).await?;let r=rev(&mut tx,&pid).await?;let tuples=public_tuples(&mut tx,&pid).await?;
 // Per-Variant readiness matches the typed branch of ProductReadiness.
 // Do not use catalog_public_ready_variants here: it additionally requires a
 // sale-ready selected default. Model publication and Inventory are separate.
 let variants=sqlx::query_as::<_,(String,String,String,i64,bool,i32,String,String,Option<Value>,bool)>("SELECT sv.variant_id,sv.sku,sv.label,sv.price_vnd,sv.active,coalesce(i.qty,0),t.canonical,sv.pack,sv.pack_details,(sv.active AND sv.price_vnd>0 AND EXISTS(SELECT 1 FROM catalog_typed_ready r WHERE (r.product_id,r.variant_id)=(sv.product_id,sv.variant_id))) AS sale_ready FROM catalog_variant_tuples t JOIN catalog_current_variants sv USING(product_id,variant_id) LEFT JOIN inventory i USING(product_id,variant_id) WHERE t.product_id=$1 ORDER BY t.canonical").bind(&pid).fetch_all(&mut *tx).await?;
 let rows=variants.into_iter().map(|(id,sku,label,price,active,qty,k,pack,pack_details,sale_ready)|json!({"pack_details":pack_details,"variant_id":id,"sku":sku,"label":label,"price_vnd":price,"active":active,"sale_ready":sale_ready,"stock":qty,"canonical":k,"pack":pack,"selection":tuples.get(&id)})).collect::<Vec<_>>();tx.commit().await?;Ok(Json(json!({"revision":r,"variants":rows})))
}
// A selling operation changes only its explicitly supplied fields. In
// particular a price/status command must never rewrite commerce inventory.
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Selling{revision:i64,price_vnd:Option<i64>,active:Option<bool>,stock:Option<i32>,default_variant_id:Option<String>}
fn valid_selling_change(req:&Selling)->bool{
 req.revision!=0
 && (req.price_vnd.is_some()||req.active.is_some()||req.stock.is_some()||req.default_variant_id.is_some())
 && req.price_vnd.is_none_or(|n|(0..=1_000_000_000_000).contains(&n))
 && req.stock.is_none_or(|n|(0..=1_000_000).contains(&n))
}
async fn update_sellable(State(a):State<App>,Path((pid,vid)):Path<(String,String)>,Json(req):Json<Selling>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let status=guard(&mut tx,&pid,req.revision).await?;
 if !valid_selling_change(&req){return Err(bad("INVALID_VARIANT_SELLING_DATA"))}
 let bound:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_typed_ready WHERE (product_id,variant_id)=($1,$2))").bind(&pid).bind(&vid).fetch_one(&mut *tx).await?;if !bound{return Err(notfound())}
 let (price_vnd,active):(i64,bool)=if req.price_vnd.is_some()||req.active.is_some(){
  sqlx::query_as("UPDATE sellable_variants SET price_vnd=COALESCE($3,price_vnd),active=COALESCE($4,active) WHERE product_id=$1 AND variant_id=$2 RETURNING price_vnd,active").bind(&pid).bind(&vid).bind(req.price_vnd).bind(req.active).fetch_one(&mut *tx).await?
 }else{
  sqlx::query_as("SELECT price_vnd,active FROM sellable_variants WHERE product_id=$1 AND variant_id=$2").bind(&pid).bind(&vid).fetch_one(&mut *tx).await?
 };
 // Inventory is touched only for an explicit stock edit, never by a
 // semantic price/status/default operation carrying an old UI snapshot.
 if let Some(stock)=req.stock{sqlx::query("UPDATE inventory SET qty=$3 WHERE product_id=$1 AND variant_id=$2").bind(&pid).bind(&vid).bind(stock).execute(&mut *tx).await?;}
 if status=="published"{
  let any_ready:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_typed_ready r JOIN sellable_variants v USING(product_id,variant_id) WHERE r.product_id=$1 AND v.active AND v.price_vnd>0)").bind(&pid).fetch_one(&mut *tx).await?;
  if !any_ready{return Err(conflict("VARIANT_NOT_SALE_READY"))}
 }
 if let Some(id)=&req.default_variant_id{let ready:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_typed_ready r JOIN sellable_variants v USING(product_id,variant_id) WHERE r.product_id=$1 AND r.variant_id=$2 AND v.active AND v.price_vnd>0)").bind(&pid).bind(id).fetch_one(&mut *tx).await?;
 if !ready{return Err(conflict("DEFAULT_VARIANT_NOT_SALE_READY"))}
 sqlx::query("UPDATE products SET default_variant_id=$2 WHERE id=$1").bind(&pid).bind(id).execute(&mut *tx).await?;}
 let invalid_default:bool=sqlx::query_scalar("SELECT (p.default_variant_id IS NOT NULL OR p.status='published') AND NOT EXISTS(SELECT 1 FROM catalog_public_ready_variants v WHERE (v.product_id,v.variant_id)=(p.id,p.default_variant_id)) FROM products p WHERE p.id=$1").bind(&pid).fetch_one(&mut *tx).await?;if invalid_default{return Err(conflict("DEFAULT_VARIANT_NOT_SALE_READY"))}
 let r=bump(&mut tx,&pid).await?;tx.commit().await?;crate::common::increment_catalog(&a).await;
 let mut result=json!({"revision":r,"variant_id":vid,"active":active,"price_vnd":price_vnd});
 if let Some(stock)=req.stock{result["stock"]=json!(stock);}
 Ok(Json(result))
}
#[cfg(test)]
mod tests{
 use super::*;
 fn d(code:&str,n:i32)->Dim{Dim{definition_id:Uuid::new_v4(),code:code.into(),label:code.into(),role:"other".into(),kind:"text".into(),active:true,
 values:(0..n).map(|i|Choice{value:json!(format!("Choice {i}")),label:i.to_string(),key:format!("t:choice {i}"),active:true,reference_id:None}).collect()}}
 // SC-GREEN-VARIANT-001/004: configuration shape and stable group roles.
 #[test]fn schema_input_rejects_duplicate_groups_roles_and_invalid_option_shape(){
  let input=|id:u128,role:&str,values:Vec<Value>|DimIn{definition_id:Uuid::from_u128(id),role:role.into(),values};
  let mut ids=BTreeSet::new();let mut roles=BTreeSet::new();
  let finish=input(100,"finish",vec![json!("A")]);
  assert!(validate_dimension_input(&finish,&mut ids,&mut roles).is_ok());
  assert_eq!(validate_dimension_input(&input(100,"other",vec![json!("B")]),&mut ids,&mut roles).err().map(|e|e.1),Some("VARIANT_DIMENSION_DUPLICATED"));
  assert_eq!(validate_dimension_input(&input(101,"finish",vec![json!("B")]),&mut ids,&mut roles).err().map(|e|e.1),Some("VARIANT_DIMENSION_DUPLICATED"));
  assert!(validate_dimension_input(&input(102,"other",vec![json!("A")]),&mut ids,&mut roles).is_ok());
  assert!(validate_dimension_input(&input(103,"other",vec![json!("B")]),&mut ids,&mut roles).is_ok());
  for invalid in [input(104,"unsupported",vec![json!("A")]),input(105,"size",vec![]),input(106,"pack",vec![json!("A");1001])]{
   assert_eq!(validate_dimension_input(&invalid,&mut BTreeSet::new(),&mut BTreeSet::new()).err().map(|e|e.1),Some("INVALID_DIMENSION_VALUE"));
  }
 }
 #[test]fn schema_lock_allows_order_and_value_changes_but_preserves_existing_dimension_identity(){
  let mut a=d("A",2);a.definition_id=Uuid::from_u128(110);a.role="finish".into();
  let mut b=d("B",1);b.definition_id=Uuid::from_u128(111);b.role="size".into();
  let old=vec![a.clone(),b.clone()];
  let mut reordered=vec![b.clone(),a.clone()];reordered[1].values.reverse();
  assert!(validate_schema_structure("published",2,&old,&reordered).is_ok());
  assert!(validate_schema_structure("draft",2,&old,&reordered).is_ok());
  let mut role_changed=reordered.clone();role_changed[0].role="other".into();
  let mut replaced=reordered.clone();replaced[0].definition_id=Uuid::from_u128(112);
  for changed in [role_changed,replaced,vec![a.clone()],vec![a.clone(),b.clone(),d("C",1)]]{
   assert_eq!(validate_schema_structure("published",2,&old,&changed).err().map(|e|e.1),Some("VARIANT_DIMENSION_LOCKED"));
   assert_eq!(validate_schema_structure("draft",1,&old,&changed).err().map(|e|e.1),Some("VARIANT_DIMENSION_LOCKED"));
   assert!(validate_schema_structure("draft",0,&old,&changed).is_ok());
  }
  assert!(validate_initial_schema_revision("draft",0,0).is_ok());
  assert_eq!(validate_initial_schema_revision("draft",1,0).err().map(|e|e.1),Some("VARIANT_DIMENSION_LOCKED"));
  assert_eq!(validate_initial_schema_revision("published",0,0).err().map(|e|e.1),Some("VARIANT_DIMENSION_LOCKED"));
  assert!(validate_initial_schema_revision("published",1,7).is_ok());
  // A used individual option removal is still checked against the actual
  // catalog_tuple_values transaction; not certified by the pure shape guard.
 }
 fn selection(dim:&Dim,value:Value)->Selection{Selection::from([(dim.definition_id.to_string(),value)])}
 fn known_first(dim:&Dim,count:usize)->BTreeMap<String,String>{
  dim.values.iter().take(count).enumerate().map(|(i,choice)|{
   let selected=selection(dim,choice.value.clone());
   (exact(std::slice::from_ref(dim),&selected,true).ok().unwrap().0,format!("variant-{i}"))
  }).collect()
 }
 // GENERATION006/007 and MODEL012: older revision can replay equivalent
 // existing canonical selections only, never add a new combination.
 #[test]fn stale_generation_replay_accepts_existing_retired_identity_only(){
  let mut dim=d("Colour",2);dim.definition_id=Uuid::from_u128(120);dim.values[0].active=false;
  let existing=known_first(&dim,1);
  let old=selection(&dim,json!(" CHOICE  0 "));let new=selection(&dim,json!("Choice 1"));let invalid=selection(&dim,json!("missing"));
  let dims=std::slice::from_ref(&dim);
  assert!(check_generation_replay(8,7,dims,&[old.clone(),old.clone()],&existing).is_ok());
  for requests in [vec![],vec![new.clone()],vec![old.clone(),new.clone()],vec![invalid.clone()]]{
   assert_eq!(check_generation_replay(8,7,dims,&requests,&existing).err().map(|e|e.1),Some("STALE_PRODUCT_MODEL"));
  }
  assert_eq!(check_generation_replay(8,9,dims,&[old],&existing).err().map(|e|e.1),Some("STALE_PRODUCT_MODEL"));
  // Current revision may contain invalid rows; the existing per-item
  // generation loop—not this replay guard—returns their failures.
  assert!(check_generation_replay(8,8,dims,&[invalid,new],&existing).is_ok());
 }
 // GENERATION008: persisted-cap preflight differs from Cartesian count.
 #[test]fn persisted_variant_cap_counts_distinct_new_valid_combinations_not_selected_rows(){
  let mut dim=d("Size",501);dim.definition_id=Uuid::from_u128(121);
  let existing=known_first(&dim,499);
  let old=selection(&dim,json!("Choice 0"));let first=selection(&dim,json!("Choice 499"));let equivalent=selection(&dim,json!(" CHOICE  499 "));let second=selection(&dim,json!("Choice 500"));
  let dims=std::slice::from_ref(&dim);
  assert!(check_generation_capacity(dims,&[old.clone(),first.clone(),equivalent],&existing).is_ok());
  assert_eq!(check_generation_capacity(dims,&[first.clone(),second.clone()],&existing).err().map(|e|e.1),Some("VARIANT_COMBINATION_LIMIT_EXCEEDED"));
  dim.values[500].active=false;let dims=std::slice::from_ref(&dim);
  assert!(check_generation_capacity(dims,&[first.clone(),second.clone(),selection(&dim,json!("invalid"))],&existing).is_ok());
  let full=known_first(&dim,500);
  assert!(check_generation_capacity(dims,&[old,first,second],&full).is_ok()); // only existing or retired
  dim.values[500].active=true;
  assert_eq!(check_generation_capacity(std::slice::from_ref(&dim),&[selection(&dim,json!("Choice 500"))],&full).err().map(|e|e.1),Some("VARIANT_COMBINATION_LIMIT_EXCEEDED"));
 }
 #[test]fn manual_variant_identity_rejects_duplicate_before_persisted_limit(){
  let dim=d("Size",501);let partial=known_first(&dim,499);let full=known_first(&dim,500);
  let duplicate=exact(std::slice::from_ref(&dim),&selection(&dim,json!("Choice 0")),true).ok().unwrap().0;
  let new=exact(std::slice::from_ref(&dim),&selection(&dim,json!("Choice 500")),false).ok().unwrap().0;
  assert!(check_manual_variant_identity(&partial,&new).is_ok());
  assert_eq!(check_manual_variant_identity(&full,&duplicate).err().map(|e|e.1),Some("DUPLICATE_VARIANT_COMBINATION"));
  assert_eq!(check_manual_variant_identity(&full,&new).err().map(|e|e.1),Some("VARIANT_COMBINATION_LIMIT_EXCEEDED"));
 }
 // MODEL005/011 and VARIANT012/BULK005: intrinsic media shape/primary
 // rules, not cross-model ownership or database assignment execution.
 #[test]fn product_gallery_shape_protects_one_primary_and_local_media_identity(){
  let photo=|id:&str,path:&str,primary_image:bool|Photo{id:id.into(),path:path.into(),alt:"Alt".into(),primary_image};
  assert!(validate_product_gallery("draft",&[]).is_ok());
  assert_eq!(validate_product_gallery("published",&[]).err().map(|e|e.1),Some("MISSING_PRIMARY_MEDIA"));
  assert_eq!(validate_product_gallery("published",&[photo("one","/assets/one.png",false)]).err().map(|e|e.1),Some("MISSING_PRIMARY_MEDIA"));
  assert!(validate_product_gallery("published",&[photo("one","/assets/one.png",false),photo("two","/assets/two.png",true)]).is_ok());
  for invalid in [vec![photo("one","/assets/one.png",true),photo("one","/assets/two.png",false)],vec![photo("one","/assets/one.png",true),photo("two","/assets/two.png",true)],vec![photo("bad id","/assets/one.png",true)]]{
   assert_eq!(validate_product_gallery("draft",&invalid).err().map(|e|e.1),Some("INVALID_PRODUCT_MEDIA"));
  }
  for path in ["https://example.invalid/x.png","//example.invalid/x.png","/assets/../x.png","/assets\\x.png","/assets/\0x.png"]{
   assert_eq!(validate_product_gallery("draft",&[photo("one",path,true)]).err().map(|e|e.1),Some("INVALID_PRODUCT_MEDIA"));
  }
  let mut long=photo("one","/assets/one.png",true);long.alt="a".repeat(351);assert!(validate_product_gallery("draft",&[long]).is_err());
  let media:Vec<_>=(0..65).map(|i|photo(&format!("image-{i}"),"/assets/photo.png",i==0)).collect();
  assert!(validate_product_gallery("published",&media[..64]).is_ok());assert!(validate_product_gallery("published",&media).is_err());
 }
 #[test]fn variant_gallery_shape_allows_empty_fallback_but_rejects_duplicate_primary_and_unbounded_assignments(){
  let assignment=|id:&str,primary_image:bool|Assignment{media_id:id.into(),primary_image};
  assert!(valid_assignment_shape(&[]));
  assert!(valid_assignment_shape(&[assignment("one",false),assignment("two",true)]));
  assert!(!valid_assignment_shape(&[assignment("one",false),assignment("one",true)]));
  assert!(!valid_assignment_shape(&[assignment("one",true),assignment("two",true)]));
  let media:Vec<_>=(0..65).map(|i|assignment(&format!("image-{i}"),i==0)).collect();
  assert!(valid_assignment_shape(&media[..64]));assert!(!valid_assignment_shape(&media));
 }
 // SC-GREEN-VARIANT-002/003: exact semantic errors on the actual
 // canonical selection helper, independent of persistence.
 #[test]fn exact_selection_requires_each_known_dimension_and_valid_typed_value(){
  let mut a=d("A",2);a.definition_id=Uuid::from_u128(1);
  let mut b=d("B",1);b.definition_id=Uuid::from_u128(2);
  let dims=[a.clone(),b.clone()];
  let ak=a.definition_id.to_string();let bk=b.definition_id.to_string();
  let mut selected=Selection::from([(ak.clone(),json!("Choice 0"))]);
  assert_eq!(exact(&dims,&selected,false).err().map(|e|e.1),Some("MISSING_DIMENSION_VALUE"));
  selected.insert(bk.clone(),json!("Choice 0"));selected.insert(Uuid::from_u128(3).to_string(),json!("Choice 0"));
  assert_eq!(exact(&dims,&selected,false).err().map(|e|e.1),Some("UNEXPECTED_DIMENSION_VALUE"));
  selected.remove(&Uuid::from_u128(3).to_string());selected.insert(bk.clone(),json!(false));
  assert_eq!(exact(&dims,&selected,false).err().map(|e|e.1),Some("INVALID_DIMENSION_VALUE"));
  selected.insert(bk.clone(),json!("out of schema"));
  assert_eq!(exact(&dims,&selected,false).err().map(|e|e.1),Some("INVALID_DIMENSION_VALUE"));
  selected.insert(bk,json!("Choice 0"));
  assert!(exact(&dims,&selected,false).is_ok());
 }
 // MASTER006/007/008 and VARIANT003/013: metadata retirement blocks
 // creation, not exact identity lookup of an already stored selection.
 #[test]fn retired_reference_and_definition_have_distinct_errors_but_historical_identity_survives(){
  let id=Uuid::from_u128(10);let option=Uuid::from_u128(11);
  let mut dim=Dim{definition_id:id,code:"colour".into(),label:"Colour".into(),role:"finish".into(),kind:"enum".into(),active:true,
   values:vec![Choice{value:json!(option.to_string()),key:"e:stable-blue".into(),label:"Blue renamed".into(),active:false,reference_id:Some(option)}]};
  let selected=Selection::from([(id.to_string(),json!(option.to_string()))]);
  assert_eq!(exact(&[dim.clone()],&selected,false).err().map(|e|e.1),Some("ATTRIBUTE_OPTION_INACTIVE"));
  let historic=exact(&[dim.clone()],&selected,true).ok().unwrap().0;
  assert_eq!(historic,"colour=e:stable-blue");
  dim.active=false;
  assert_eq!(exact(&[dim.clone()],&selected,false).err().map(|e|e.1),Some("ATTRIBUTE_DEFINITION_INACTIVE"));
  assert_eq!(exact(&[dim.clone()],&selected,true).ok().unwrap().0,historic);
  dim.active=true;dim.kind="master_reference".into();dim.values[0].key=format!("r:{option}");
  assert_eq!(exact(&[dim.clone()],&selected,false).err().map(|e|e.1),Some("MASTER_INACTIVE"));
  assert!(matches_public(&[dim],&selected,&selected));
 }
 // VARIANT006/011 and PUBLIC resolution: stable typed keys, not labels
 // or unit display, determine the actual canonical/read-compatible tuple.
 #[test]fn public_match_uses_equivalent_length_and_distinct_stable_enum_ids(){
  let size_id=Uuid::from_u128(20);let color_id=Uuid::from_u128(21);
  let blue=Uuid::from_u128(22);let other=Uuid::from_u128(23);
  let size=Dim{definition_id:size_id,code:"size".into(),label:"Size".into(),role:"size".into(),kind:"number".into(),active:true,
   values:vec![Choice{value:json!({"amount":20,"unit":"cm"}),key:"n:200000000".into(),label:"20 cm".into(),active:true,reference_id:None}]};
  let mut color=Dim{definition_id:color_id,code:"colour".into(),label:"Colour".into(),role:"finish".into(),kind:"enum".into(),active:true,
   values:vec![
    Choice{value:json!(blue.to_string()),key:"e:blue".into(),label:"Same visible label".into(),active:true,reference_id:Some(blue)},
    Choice{value:json!(other.to_string()),key:"e:other".into(),label:"Same visible label".into(),active:true,reference_id:Some(other)}
   ]};
  let stored=Selection::from([(size_id.to_string(),json!({"amount":20,"unit":"cm"})),(color_id.to_string(),json!(blue.to_string()))]);
  let equivalent=Selection::from([(size_id.to_string(),json!({"amount":200,"unit":"mm"})),(color_id.to_string(),json!(blue.to_string()))]);
  assert!(matches_public(&[size.clone(),color.clone()],&equivalent,&stored));
  assert!(compatible_option(&size,&stored[&size_id.to_string()],&equivalent[&size_id.to_string()]));
  assert!(!compatible_option(&color,&json!(blue.to_string()),&json!(other.to_string())));
  assert!(!compatible_option(&color,&json!("Same visible label"),&json!(blue.to_string())));
  let original=exact(&[size.clone(),color.clone()],&stored,false).ok().unwrap().0;
  color.label="Renamed group".into();color.values.reverse();color.values[1].label="Renamed label".into();
  assert_eq!(exact(&[color.clone(),size.clone()],&equivalent,false).ok().unwrap().0,original);
  let mut different=equivalent.clone();different.insert(color_id.to_string(),json!(other.to_string()));
  assert!(!matches_public(&[size.clone(),color.clone()],&different,&stored));
  different.remove(&size_id.to_string());assert!(!matches_public(&[size,color],&different,&stored));
 }
 // GENERATION: actual ordered Cartesian output, including a model with zero
 // dimensions, is not just a threshold count or automatic persistence.
 #[test]fn cartesian_rows_keep_display_order_and_unique_canonical_combinations(){
  let (total,empty)=combos(&[]).ok().unwrap();assert_eq!(total,1);assert_eq!(empty,vec![Selection::new()]);
  let mut a=d("A",2);a.definition_id=Uuid::from_u128(30);
  let mut b=d("B",2);b.definition_id=Uuid::from_u128(31);b.values.reverse();
  let dims=[a.clone(),b.clone()];let (total,rows)=combos(&dims).ok().unwrap();
  assert_eq!(total,4);let ak=a.definition_id.to_string();let bk=b.definition_id.to_string();
  let actual:Vec<_>=rows.iter().map(|r|(r[&ak].clone(),r[&bk].clone())).collect();
  assert_eq!(actual,vec![(json!("Choice 0"),json!("Choice 1")),(json!("Choice 0"),json!("Choice 0")),(json!("Choice 1"),json!("Choice 1")),(json!("Choice 1"),json!("Choice 0"))]);
  let canonical:BTreeSet<_>=rows.iter().map(|r|exact(&dims,r,false).ok().unwrap().0).collect();
  assert_eq!(canonical.len(),4);
 }
 #[test]fn typed_normalization_rejects_precision_overflow_and_cross_kind_coercion(){
  assert_eq!(length(&json!({"amount":0.123456,"unit":"mm"})).map(|v|v.0),Some(123456));
  assert!(length(&json!({"amount":0.1234567,"unit":"mm"})).is_none());
  assert!(length(&json!({"amount":i64::MAX,"unit":"cm"})).is_none());
  assert!(length(&json!({"amount":"20","unit":"mm"})).is_none());
  assert_eq!(raw_norm("boolean",&json!(false)).as_deref(),Some("b:false"));
  assert!(raw_norm("boolean",&json!("false")).is_none());
  assert!(raw_norm("text",&json!(" \t ")).is_none());
  assert!(raw_norm("enum",&json!("display label")).is_none());
 }
 // Wave26 semantic PUT: malformed/defaulted JSON must never be interpreted
 // as deliberate stock or status values. Explicit zero/false remain valid.
 #[test]fn selling_request_strict_dto_rejects_malformed_fields_and_ignores_null_as_absent(){
  for invalid in [json!({"price_vnd":1}),json!({"revision":1,"price_vnd":1.5}),json!({"revision":1,"active":"false"}),
   json!({"revision":1,"stock":1.5}),json!({"revision":1,"stock":2147483648i64}),json!({"revision":1,"price_vnd":1,"inventory":5})]{
   assert!(serde_json::from_value::<Selling>(invalid).is_err());
  }
  let empty: Selling=serde_json::from_value(json!({"revision":1,"price_vnd":null,"stock":null,"active":null})).unwrap();
  assert!(!valid_selling_change(&empty));
  let partial: Selling=serde_json::from_value(json!({"revision":1,"price_vnd":0,"active":false,"stock":null})).unwrap();
  assert!(valid_selling_change(&partial));assert_eq!(partial.price_vnd,Some(0));assert_eq!(partial.active,Some(false));assert!(partial.stock.is_none());
 }
 #[test]fn semantic_selling_changes_leave_unmentioned_fields_absent(){
  let read=|data|serde_json::from_value::<Selling>(data).unwrap();
  let price=read(json!({"revision":7,"price_vnd":400000}));
  assert!(valid_selling_change(&price));assert_eq!(price.price_vnd,Some(400000));assert!(price.active.is_none()&&price.stock.is_none());
  let status=read(json!({"revision":7,"active":false}));
  assert!(valid_selling_change(&status));assert_eq!(status.active,Some(false));assert!(status.price_vnd.is_none()&&status.stock.is_none());
  let stock=read(json!({"revision":7,"stock":0}));assert!(valid_selling_change(&stock));assert_eq!(stock.stock,Some(0));
  let default=read(json!({"revision":7,"default_variant_id":"x"}));assert!(valid_selling_change(&default));assert!(default.stock.is_none());
  let full=read(json!({"revision":7,"price_vnd":0,"active":true,"stock":2,"default_variant_id":"x"}));
  assert!(valid_selling_change(&full));assert_eq!(full.stock,Some(2));assert_eq!(full.active,Some(true));
  for invalid in [json!({"revision":7}),json!({"revision":0,"active":true}),json!({"revision":7,"price_vnd":-1}),json!({"revision":7,"price_vnd":1_000_000_000_001i64}),json!({"revision":7,"stock":1_000_001})]{
   assert!(!valid_selling_change(&read(invalid)));
  }
 }
 #[test]fn preview_keeps_existing_identity_and_excludes_new_retired_fixed_pack(){
  assert_eq!(combination_preview_status(true,false,true),("existing",None));
  assert_eq!(combination_preview_status(true,true,true),("existing",None));
  assert_eq!(combination_preview_status(false,true,true),("excluded",Some("MASTER_INACTIVE")));
  assert_eq!(combination_preview_status(false,false,true),("excluded",Some("MASTER_INACTIVE")));
  assert_eq!(combination_preview_status(false,false,false),("excluded",None));
  assert_eq!(combination_preview_status(false,true,false),("new",None));
 }
 #[test]fn new_variant_inheritance_requires_active_fixed_pack(){
  assert_eq!(new_variant_pack_label(None,None).ok(),Some(""));
  assert_eq!(new_variant_pack_label(None,Some(("Hộp 6",true))).ok(),Some("Hộp 6"));
  assert!(matches!(new_variant_pack_label(None,Some(("Hộp đã ngừng dùng",false))),Err(e) if e.1=="MASTER_INACTIVE"));
  assert_eq!(new_variant_pack_label(Some("Gói 4"),Some(("Hộp đã ngừng dùng",false))).ok(),Some("Gói 4"));
 }
 #[test]fn pack_dimension_role_requires_pack_master_reference(){
  assert!(pack_dimension_role_allowed("pack","master_reference",Some("pack")));
  assert!(!pack_dimension_role_allowed("pack","master_reference",Some("material")));
  assert!(!pack_dimension_role_allowed("pack","master_reference",Some("finish")));
  assert!(!pack_dimension_role_allowed("pack","master_reference",None));
  assert!(!pack_dimension_role_allowed("pack","enum",None));
  assert!(!pack_dimension_role_allowed("pack","number",None));
  assert!(pack_dimension_role_allowed("other","master_reference",Some("material")));
  assert!(pack_dimension_role_allowed("finish","enum",None));
 }
 #[test]fn typed_lengths_are_exact_and_bounded(){assert_eq!(length(&json!({"amount":1.25,"unit":"cm"})).unwrap().0,length(&json!({"amount":12.5,"unit":"mm"})).unwrap().0);assert!(length(&json!({"amount":1,"unit":"kg"})).is_none());}
 #[test]fn typed_canonical_is_order_independent_and_escaped(){let a=d("Z",1);let b=d("A",1);let mut sel=Selection::new();sel.insert(a.definition_id.to_string(),json!("choice 0"));sel.insert(b.definition_id.to_string(),json!(" CHOICE   0 "));
 let one=exact(&[a.clone(),b.clone()],&sel,false).map(|(k,_)|k).ok().unwrap();let two=exact(&[b,a],&sel,false).map(|(k,_)|k).ok().unwrap();assert_eq!(one,two);assert!(one.starts_with("A="));assert_ne!(esc("a|b"),esc("a%7Cb"));}
 #[test]fn technical_definition_assignment_preserves_only_retained_inactive_definitions(){
  assert!(technical_definition_assignment_allowed(Some(true),false));
  assert!(technical_definition_assignment_allowed(Some(true),true));
  assert!(!technical_definition_assignment_allowed(Some(false),false));
  assert!(technical_definition_assignment_allowed(Some(false),true));
  assert!(!technical_definition_assignment_allowed(None,false));
  assert!(!technical_definition_assignment_allowed(None,true));
 }
 #[test]fn technical_definition_staff_readback_retains_scope_status_and_own_usage(){
  let definitions=vec![json!({"definition_id":"unused","active":false,"has_values":false}),json!({"definition_id":"used","active":false,"has_values":true})];
  let readback=technical_definitions_response(4,"draft",definitions.clone());
  assert_eq!(readback,json!({"revision":4,"status":"draft","definitions":definitions}));
  assert_eq!(technical_definitions_response(5,"published",Vec::new()),json!({"revision":5,"status":"published","definitions":[]}));
 }
 #[test]fn combinations_guard_cartesian_before_expansion(){for(n,m,expected)in[(10,10,100),(11,10,110),(40,25,1000)]{assert_eq!(combos(&[d("a",n),d("b",m)]).ok().unwrap().0,expected);}
 assert!(matches!(combos(&[d("a",40),d("b",26)]),Err(e) if e.1=="VARIANT_COMBINATION_LIMIT_EXCEEDED"));}
}
#[derive(Deserialize)]struct TechDefs{revision:i64,definition_ids:Vec<Uuid>}
#[derive(Deserialize)]struct TechValues{revision:i64,values:Selection}
async fn definitions(db:&mut PgConnection,pid:&str)->Result<Vec<Value>>{
 Ok(sqlx::query_scalar("SELECT jsonb_build_object('definition_id',d.id,'code',d.code,'label',d.name,'kind',d.value_kind,'unit',d.unit,'target_kind',d.target_kind,'active',d.active,'has_values',EXISTS(SELECT 1 FROM catalog_technical_values tv WHERE tv.product_id=td.product_id AND tv.definition_id=td.definition_id)) FROM catalog_technical_definitions td JOIN catalog_refs d ON d.id=td.definition_id WHERE td.product_id=$1 ORDER BY td.position,d.code").bind(pid).fetch_all(db).await?)
}
// The same locked model status and own-definition usage predicate are exposed
// only in the existing staff readback; mutation guards remain authoritative.
fn technical_definitions_response(revision:i64,status:&str,definitions:Vec<Value>)->Value{
 json!({"revision":revision,"status":status,"definitions":definitions})
}
async fn technical_defs(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;let st=model_lock(&mut tx,&pid).await?;let d=definitions(&mut tx,&pid).await?;let r=rev(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(technical_definitions_response(r,&st,d)))}
// Definition deactivation blocks new assignment, not retention of a
// definition already attached to this model. Missing/nondefinition IDs fail.
fn technical_definition_assignment_allowed(active:Option<bool>,retained:bool)->bool{
 match active{Some(true)=>true,Some(false)=>retained,None=>false}
}
async fn set_technical_defs(State(a):State<App>,Path(pid):Path<String>,Json(v):Json<TechDefs>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let st=guard(&mut tx,&pid,v.revision).await?;if v.revision==0||v.definition_ids.len()>64{return Err(bad("INVALID_VARIANT_TECHNICAL_VALUE"))}
 let requested=v.definition_ids.iter().collect::<BTreeSet<_>>();if requested.len()!=v.definition_ids.len(){return Err(bad("INVALID_VARIANT_TECHNICAL_VALUE"))}
 let ids=sqlx::query_scalar::<_,Uuid>("SELECT definition_id FROM catalog_technical_definitions WHERE product_id=$1").bind(&pid).fetch_all(&mut *tx).await?;
 for id in &ids{if !v.definition_ids.contains(id){if st!="draft"{return Err(conflict("VARIANT_DIMENSION_LOCKED"))}
   let used:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_technical_values WHERE product_id=$1 AND definition_id=$2)").bind(&pid).bind(id).fetch_one(&mut *tx).await?;if used{return Err(conflict("ATTRIBUTE_OPTION_IN_USE"))}
   sqlx::query("DELETE FROM catalog_technical_definitions WHERE product_id=$1 AND definition_id=$2").bind(&pid).bind(id).execute(&mut *tx).await?;}}
 // These rows will later receive non-key ever_used updates. Acquire the
 // matching non-key write locks once, in stable ID order across model requests,
 // rather than upgrading shared locks or locking in user display order.
 let mut activation=BTreeMap::new();
 for id in requested{
  let active=sqlx::query_scalar::<_,bool>("SELECT active FROM catalog_refs WHERE id=$1 AND kind='definition' FOR NO KEY UPDATE").bind(id).fetch_optional(&mut *tx).await?;
  activation.insert(*id,active);
 }
 for (p,id) in v.definition_ids.iter().enumerate(){
  let active=activation.get(id).copied().flatten();
  if !technical_definition_assignment_allowed(active,ids.contains(id)){return Err(bad("ATTRIBUTE_DEFINITION_INACTIVE"))}
  let in_use:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_fixed_values WHERE product_id=$1 AND definition_id=$2 UNION ALL SELECT 1 FROM catalog_model_dimensions WHERE product_id=$1 AND definition_id=$2)").bind(&pid).bind(id).fetch_one(&mut *tx).await?;
  if in_use{return Err(bad("ATTRIBUTE_SCOPE_CONFLICT"))}
  sqlx::query("INSERT INTO catalog_technical_definitions VALUES($1,$2,$3) ON CONFLICT(product_id,definition_id) DO UPDATE SET position=excluded.position").bind(&pid).bind(id).bind(p as i32).execute(&mut *tx).await?;
  sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1").bind(id).execute(&mut *tx).await?;
 }let r=bump(&mut tx,&pid).await?;let d=definitions(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(technical_definitions_response(r,&st,d)))
}
async fn technical_get(State(a):State<App>,Path((pid,vid)):Path<(String,String)>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;model_lock(&mut tx,&pid).await?;let values=technical_values(&mut tx,&pid,&vid).await?;let r=rev(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"values":values})))}
pub async fn technical_values(db:&mut PgConnection,pid:&str,vid:&str)->Result<Vec<Value>>{Ok(sqlx::query_scalar("SELECT jsonb_build_object('definition_id',d.id,'label',d.name,'value',tv.value,'reference_name',r.name) FROM catalog_technical_values tv JOIN catalog_refs d ON d.id=tv.definition_id JOIN catalog_technical_definitions td ON td.product_id=tv.product_id AND td.definition_id=tv.definition_id LEFT JOIN catalog_refs r ON r.id=tv.reference_id WHERE tv.product_id=$1 AND tv.variant_id=$2 ORDER BY td.position").bind(pid).bind(vid).fetch_all(db).await?)}
async fn technical_set(State(a):State<App>,Path((pid,vid)):Path<(String,String)>,Json(v):Json<TechValues>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;guard(&mut tx,&pid,v.revision).await?;
 let bound:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_variant_tuples WHERE product_id=$1 AND variant_id=$2)").bind(&pid).bind(&vid).fetch_one(&mut *tx).await?;if !bound{return Err(notfound())}
 let mut vals=Vec::new();for (k,value) in &v.values{let id=Uuid::parse_str(k).map_err(|_|bad("INVALID_VARIANT_TECHNICAL_VALUE"))?;
 let t:Option<(String,Option<String>,bool)>=sqlx::query_as("SELECT d.value_kind,d.target_kind,d.active FROM catalog_technical_definitions t JOIN catalog_refs d ON d.id=t.definition_id WHERE t.product_id=$1 AND t.definition_id=$2").bind(&pid).bind(id).fetch_optional(&mut *tx).await?;
 let (kind,target,active)=t.ok_or_else(||bad("INVALID_VARIANT_TECHNICAL_VALUE"))?;if !active{return Err(bad("ATTRIBUTE_DEFINITION_INACTIVE"))}
 if value.is_null(){sqlx::query("DELETE FROM catalog_technical_values WHERE product_id=$1 AND variant_id=$2 AND definition_id=$3").bind(&pid).bind(&vid).bind(id).execute(&mut *tx).await?;continue}
 let o=build_choice(&mut tx,id,&kind,target.as_deref(),value,&[]).await?;let normalized=if kind=="number"{json!({"millimetres_scaled":length(value).unwrap().0,"scale":1000000})}else if kind=="enum"{json!(o.key.strip_prefix("e:").unwrap_or(&o.key))}else if kind=="text"{json!(o.label)}else{value.clone()};
 vals.push((id,normalized,o.reference_id));}
 for (id,val,r) in vals{sqlx::query("INSERT INTO catalog_technical_values VALUES($1,$2,$3,$4,$5) ON CONFLICT(product_id,variant_id,definition_id) DO UPDATE SET value=excluded.value,reference_id=excluded.reference_id").bind(&pid).bind(&vid).bind(id).bind(val).bind(r).execute(&mut *tx).await?;
 if let Some(r)=r{sqlx::query("UPDATE catalog_refs SET ever_used=true WHERE id=$1").bind(r).execute(&mut *tx).await?;}}
 let r=bump(&mut tx,&pid).await?;let values=technical_values(&mut tx,&pid,&vid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"values":values})))
}
#[derive(Serialize,Deserialize)]struct Photo{id:String,path:String,alt:String,primary_image:bool}
#[derive(Deserialize)]struct GalleryIn{revision:i64,media:Vec<Photo>}
#[derive(Serialize,Deserialize)]struct Assignment{media_id:String,primary_image:bool}
#[derive(Deserialize)]struct AssignIn{revision:i64,images:Vec<Assignment>}
async fn media_rev(db:&mut PgConnection,pid:&str)->Result<i64>{Ok(sqlx::query_scalar("SELECT revision FROM catalog_media_versions WHERE product_id=$1").bind(pid).fetch_optional(db).await?.unwrap_or(0))}
async fn media_bump(db:&mut PgConnection,pid:&str)->Result<i64>{
 sqlx::query("UPDATE products SET revision=revision+1 WHERE id=$1").bind(pid).execute(&mut *db).await?;
 sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(pid).execute(&mut *db).await?;
 Ok(sqlx::query_scalar("INSERT INTO catalog_media_versions VALUES($1,1) ON CONFLICT(product_id) DO UPDATE SET revision=catalog_media_versions.revision+1 RETURNING revision").bind(pid).fetch_one(db).await?)}
async fn gallery_get(State(a):State<App>,Path(pid):Path<String>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;model_lock(&mut tx,&pid).await?;let media=sqlx::query_scalar::<_,Value>("SELECT jsonb_build_object('id',media_id,'path',path,'alt',alt,'primary_image',primary_image) FROM catalog_product_media WHERE product_id=$1 ORDER BY position").bind(&pid).fetch_all(&mut *tx).await?;let r=media_rev(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"media":media})))
}
// Pure gallery shape guard; stable ownership/position writes are checked
// by the database separately and are not implied by this result.
fn validate_product_gallery(status:&str,media:&[Photo])->Result<()>{
 if media.len()>64||media.iter().map(|g|&g.id).collect::<BTreeSet<_>>().len()!=media.len()||media.iter().filter(|g|g.primary_image).count()>1{return Err(bad("INVALID_PRODUCT_MEDIA"))}
 if status=="published"&&!media.iter().any(|g|g.primary_image){return Err(conflict("MISSING_PRIMARY_MEDIA"))}
 for g in media{if !crate::common::valid_id(&g.id)||!g.path.starts_with('/')||g.path.starts_with("//")||g.path.split('/').any(|p|p=="..")||g.path.contains(['\\','\0'])||g.path.len()>512||!text_in(&g.alt,0,350){return Err(bad("INVALID_PRODUCT_MEDIA"))}}
 Ok(())
}
fn valid_assignment_shape(images:&[Assignment])->bool{
 images.len()<=64&&images.iter().map(|x|&x.media_id).collect::<BTreeSet<_>>().len()==images.len()&&images.iter().filter(|x|x.primary_image).count()<=1
}
async fn gallery_set(State(a):State<App>,Path(pid):Path<String>,Json(v):Json<GalleryIn>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let st=model_lock(&mut tx,&pid).await?;if st=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 if media_rev(&mut tx,&pid).await?!=v.revision{return Err(conflict("STALE_PRODUCT_MODEL"))}
 validate_product_gallery(&st,&v.media)?;
 // Reserve ProductImage identity transactionally before replacing the gallery.
 // Sort locking order to avoid deadlocks when two models request overlapping IDs.
 for image_id in v.media.iter().map(|g|&g.id).collect::<BTreeSet<_>>(){
  sqlx::query("INSERT INTO catalog_product_image_owner(media_id,product_id) VALUES($1,$2) ON CONFLICT(media_id) DO NOTHING").bind(image_id).bind(&pid).execute(&mut *tx).await?;
  let owner:String=sqlx::query_scalar("SELECT product_id FROM catalog_product_image_owner WHERE media_id=$1").bind(image_id).fetch_one(&mut *tx).await?;
  if owner!=pid{return Err(conflict("PRODUCT_IMAGE_ALREADY_OWNED"))}
 }
 let existing=sqlx::query_scalar::<_,String>("SELECT media_id FROM catalog_product_media WHERE product_id=$1").bind(&pid).fetch_all(&mut *tx).await?;
 for id in existing{if !v.media.iter().any(|g|g.id==id){sqlx::query("DELETE FROM catalog_product_media WHERE product_id=$1 AND media_id=$2").bind(&pid).bind(id).execute(&mut *tx).await?;}}
 sqlx::query("UPDATE catalog_product_media SET position=position+1000,primary_image=false WHERE product_id=$1").bind(&pid).execute(&mut *tx).await?;
 for (i,g) in v.media.iter().enumerate(){sqlx::query("INSERT INTO catalog_product_media VALUES($1,$2,$3,$4,$5,$6) ON CONFLICT(product_id,media_id) DO UPDATE SET path=excluded.path,alt=excluded.alt,position=excluded.position,primary_image=excluded.primary_image").bind(&pid).bind(&g.id).bind(&g.path).bind(&g.alt).bind(i as i32).bind(g.primary_image).execute(&mut *tx).await?;}
 let primary=v.media.iter().find(|g|g.primary_image).map(|g|&g.path);
 sqlx::query("UPDATE products SET image=$2 WHERE id=$1").bind(&pid).bind(primary).execute(&mut *tx).await?;
 let previous_schema_revision=rev(&mut tx,&pid).await?;let r=media_bump(&mut tx,&pid).await?;let schema_revision=rev(&mut tx,&pid).await?;tx.commit().await?;crate::common::increment_catalog(&a).await;Ok(Json(json!({"revision":r,"media":v.media,"previous_schema_revision":previous_schema_revision,"schema_revision":schema_revision})))
}
async fn variant_gallery_get(State(a):State<App>,Path((pid,vid)):Path<(String,String)>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;model_lock(&mut tx,&pid).await?;let rows=sqlx::query_scalar::<_,Value>("SELECT jsonb_build_object('media_id',media_id,'primary_image',primary_image) FROM catalog_variant_media WHERE product_id=$1 AND variant_id=$2 ORDER BY position").bind(&pid).bind(vid).fetch_all(&mut *tx).await?;let r=media_rev(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"images":rows})))
}
async fn assignment_valid(tx:&mut Tx<'_>,pid:&str,vid:&str,images:&[Assignment])->Result<bool>{
 let valid:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM sellable_variants WHERE product_id=$1 AND variant_id=$2)").bind(pid).bind(vid).fetch_one(&mut **tx).await?;
 if !valid||!valid_assignment_shape(images){return Ok(false)}
 for x in images{let owned:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM catalog_product_media WHERE product_id=$1 AND media_id=$2)").bind(pid).bind(&x.media_id).fetch_one(&mut **tx).await?;if !owned{return Ok(false)}}Ok(true)
}
async fn replace_assignments(tx:&mut Tx<'_>,pid:&str,vid:&str,images:&[Assignment])->Result<()>{
 sqlx::query("DELETE FROM catalog_variant_media WHERE product_id=$1 AND variant_id=$2").bind(pid).bind(vid).execute(&mut **tx).await?;
 for (n,x) in images.iter().enumerate(){sqlx::query("INSERT INTO catalog_variant_media VALUES($1,$2,$3,$4,$5)").bind(pid).bind(vid).bind(&x.media_id).bind(n as i32).bind(x.primary_image).execute(&mut **tx).await?;}Ok(())
}
async fn variant_gallery_set(State(a):State<App>,Path((pid,vid)):Path<(String,String)>,Json(v):Json<AssignIn>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;if model_lock(&mut tx,&pid).await?=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 if media_rev(&mut tx,&pid).await?!=v.revision{return Err(conflict("STALE_PRODUCT_MODEL"))}
 if !assignment_valid(&mut tx,&pid,&vid,&v.images).await?{return Err(bad("INVALID_VARIANT_MEDIA_ASSIGNMENT"))}
 replace_assignments(&mut tx,&pid,&vid,&v.images).await?;
 let previous_schema_revision=rev(&mut tx,&pid).await?;let r=media_bump(&mut tx,&pid).await?;let schema_revision=rev(&mut tx,&pid).await?;tx.commit().await?;Ok(Json(json!({"revision":r,"images":v.images,"previous_schema_revision":previous_schema_revision,"schema_revision":schema_revision})))
}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct BulkMediaItem{variant_id:String,images:Vec<Assignment>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct BulkMediaIn{revision:i64,items:Vec<BulkMediaItem>}
/// One operator command, single model lock. Invalid semantic rows never reach writes.
/// Valid rows preserve client order; aggregate CAS is checked once at the start.
async fn bulk_variant_media(State(a):State<App>,Path(pid):Path<String>,Json(v):Json<BulkMediaIn>)->Result<Json<Value>>{
 if v.items.is_empty()||v.items.len()>500{return Err(bad("INVALID_VARIANT_MEDIA_ASSIGNMENT"))}
 let mut tx=a.db.begin().await?;if model_lock(&mut tx,&pid).await?=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 if media_rev(&mut tx,&pid).await?!=v.revision{return Err(conflict("STALE_PRODUCT_MODEL"))}
 let previous_schema_revision=rev(&mut tx,&pid).await?;let mut seen=BTreeSet::new();let mut results=Vec::new();let mut updated=0;
 for (index,item) in v.items.into_iter().enumerate(){
  if !seen.insert(item.variant_id.clone())||!assignment_valid(&mut tx,&pid,&item.variant_id,&item.images).await?{
   results.push(json!({"index":index,"variant_id":item.variant_id,"status":"failed","error":"INVALID_VARIANT_MEDIA_ASSIGNMENT"}));continue
  }
  replace_assignments(&mut tx,&pid,&item.variant_id,&item.images).await?;updated+=1;
  results.push(json!({"index":index,"variant_id":item.variant_id,"status":"updated","images":item.images}));
 }
 let r=if updated>0{media_bump(&mut tx,&pid).await?}else{v.revision};let schema_revision=rev(&mut tx,&pid).await?;
 tx.commit().await?;if updated>0{crate::common::increment_catalog(&a).await;}
 Ok(Json(json!({"revision":r,"previous_schema_revision":previous_schema_revision,"schema_revision":schema_revision,"results":results})))
}

#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct MerchIn{revision:i64,status:Option<String>}
async fn merch_get(State(a):State<App>,Path(id):Path<String>)->Result<Json<Value>>{
 let (r,status):(i64,Option<String>)=sqlx::query_as("SELECT revision,merchandising FROM products WHERE id=$1").bind(id).fetch_one(&a.db).await?;
 Ok(Json(json!({"revision":r,"status":status})))
}
async fn merch_put(State(a):State<App>,Path(id):Path<String>,Json(v):Json<MerchIn>)->Result<Json<Value>>{
 if v.status.as_deref().is_some_and(|s|!matches!(s,"new"|"hot"|"bestseller")){return Err(bad("INVALID_MERCHANDISING_STATUS"))}
 let mut tx=a.db.begin().await?;if model_lock(&mut tx,&id).await?=="archived"{return Err(conflict("PRODUCT_MODEL_NOT_ACTIVE"))}
 let next=sqlx::query_scalar::<_,i64>("UPDATE products SET merchandising=$3,revision=revision+1 WHERE id=$1 AND revision=$2 RETURNING revision").bind(&id).bind(v.revision).bind(&v.status).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("STALE_PRODUCT_MODEL"))?;
 sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(id).execute(&mut *tx).await?;
 tx.commit().await?;Ok(Json(json!({"revision":next,"status":v.status})))
}
