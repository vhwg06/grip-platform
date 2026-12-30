//! Public catalog read side: Published models, an explicitly selected sale-ready default,
//! scoped/ordered media and exact configuration resolution. Never hydrates stock, warehouse,
//! staff-only notes, wholesale offers or coupon code data into shopper-facing DTOs.
use axum::{extract::{Path, Query, State}, routing::{get, post}, Json, Router};
use serde::{Deserialize, Serialize};use serde_json::{json,Value};use crate::catalog_dimensions as typed;
use sqlx::{PgConnection, FromRow};
use std::collections::{BTreeMap, HashSet};
use crate::common::{App, Result, bad, notfound, conflict, valid_id};

#[derive(Clone,Serialize,FromRow)]
struct Model { id:String, slug:String, name:String, description:String, category:String, default_variant_id:String,
  image:Option<String>, price_vnd:i64, variant_count:i64, merchandising:Option<String>, warranty_summary:Option<String> }
#[derive(Clone,Serialize,FromRow)]
struct Variant { id:String, sku:String, label:String, price_vnd:i64, finish:String,size:String,pack:String, #[sqlx(default)] pack_details:Option<Value>, image:Option<String>, #[sqlx(default)] typed_selection:Option<Value>, #[sqlx(default)] technical:Option<Value>, #[sqlx(skip)] gallery:Option<Vec<Media>> }
#[derive(Clone,Serialize,FromRow)]struct Media { id:String,path:String,alt:String,primary_image:bool }
#[derive(Serialize,FromRow)]struct Info { key:String,title:String,summary:String,body:String }
#[derive(Serialize,FromRow)]struct Related { slug:String,name:String,reason:String }
#[derive(Serialize)]struct ProductSuggestion{model:Model,reason:String,starting_price_vnd:Option<i64>}
#[derive(Serialize)]struct Dimension { key:&'static str,label:&'static str,options:Vec<String> }
#[derive(Serialize)]struct Detail { measurements:crate::catalog_refs::ProductMeasurements,fixed_values:Vec<Value>,typed_dimensions:Option<Vec<typed::Dim>>, model:Model,variants:Vec<Variant>,dimensions:Vec<Dimension>,gallery:Vec<Media>,information:Vec<Info>,related:Vec<Related> }
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct ListQuery {q:Option<String>,category:Option<String>,material:Option<String>,max_price:Option<i64>,page:Option<i64>,limit:Option<i64>,sort:Option<String>}
#[derive(Serialize)]struct Page { items:Vec<Model>,total:i64,page:i64,limit:i64,has_more:bool,revision:String }
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Selection {dimensions:BTreeMap<String,Value>}
#[derive(Serialize)]struct Resolution{variant:Option<Variant>,compatible:Vec<Dimension>,typed_compatible:Option<Vec<typed::Dim>>}
const KEYS:[(&str,&str);3]=[("finish","Hoàn thiện"),("size","Kích thước"),("pack","Quy cách")];
const FROM:&str = " FROM products p JOIN catalog_public_ready_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id) AND dv.active AND dv.price_vnd>0 WHERE p.status='published' ";
const FIELDS:&str = "p.id,p.slug,p.name,p.description,p.category,p.default_variant_id,dv.price_vnd,p.merchandising,p.warranty_summary,
  COALESCE((SELECT m.path FROM catalog_product_media m WHERE m.product_id=p.id AND m.primary_image),p.image) AS image,
  (SELECT COUNT(*) FROM catalog_public_ready_variants v WHERE v.product_id=p.id AND v.active AND v.price_vnd>0
  ) AS variant_count";
const FILTER:&str = " AND ($1::text='' OR lower(p.category)=lower($1)) AND ($2::text='' OR NOT EXISTS(SELECT 1 FROM regexp_split_to_table(catalog_fold($2),'[[:space:]]+') t(word) WHERE strpos(catalog_fold(p.name||' '||p.description||' '||COALESCE((SELECT string_agg(f.label,' ') FROM catalog_material_facets f WHERE f.product_id=p.id),'')),t.word)=0)) AND ($3::text='' OR EXISTS(SELECT 1 FROM catalog_material_facets f WHERE f.product_id=p.id AND f.label=$3)) AND ($4::bigint IS NULL OR dv.price_vnd<=$4) ";
pub fn public()->Router<App>{
  Router::new().route("/cart/eligibility",post(cart_eligibility)).route("/catalog/categories",get(categories)).route("/catalog/products",get(list)).route("/catalog/products/{slug}",get(detail)).route("/catalog/products/{slug}/resolve",post(resolve)).route("/catalog/products/{slug}/recommendations",get(recommendations))
}
// Cart advisory, not part of the public Catalog projection. Never reserves a SKU or exposes counts.
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct CartEligibility{product_id:String,variant_id:String,requested_qty:i32}
#[derive(Serialize)]struct Advisory{eligible:bool,reason:Option<&'static str>}
async fn cart_eligibility(State(a):State<App>,Json(i):Json<CartEligibility>)->Result<Json<Advisory>>{
 if !valid_id(&i.product_id)||!valid_id(&i.variant_id)||i.requested_qty<=0{return Err(bad("Sản phẩm hoặc số lượng không hợp lệ."))}
 let qty=sqlx::query_scalar::<_,i32>("SELECT COALESCE(inventory.qty,0) FROM products p
 JOIN catalog_public_ready_variants dv ON (p.id,p.default_variant_id)=(dv.product_id,dv.variant_id) AND dv.active AND dv.price_vnd>0
 JOIN catalog_public_ready_variants sv ON p.id=sv.product_id AND sv.variant_id=$2 AND sv.active AND sv.price_vnd>0

 LEFT JOIN inventory ON (inventory.product_id,inventory.variant_id)=(sv.product_id,sv.variant_id) WHERE p.status='published' AND p.id=$1")
 .bind(&i.product_id).bind(&i.variant_id).fetch_optional(&a.db).await?;
 let reason=match qty{None=>Some("unavailable"),Some(0)=>Some("out_of_stock"),Some(_) if i.requested_qty>99=>Some("quantity_limit"),Some(n) if n<i.requested_qty=>Some("insufficient_quantity"),Some(_)=>None};
 Ok(Json(Advisory{eligible:reason.is_none(),reason}))
}
/// Current public category projection; editorial destinations also require a live Category reference.
pub(crate) async fn current_category_names(db:&mut PgConnection,require_active:bool)->Result<Vec<String>>{
 Ok(sqlx::query_scalar(&format!("SELECT DISTINCT p.category {FROM} AND (NOT $1::boolean OR EXISTS(SELECT 1 FROM catalog_ref_categories pc JOIN catalog_refs c ON c.id=pc.category_id WHERE pc.product_id=p.id AND c.kind='category' AND c.active AND c.name=p.category)) ORDER BY p.category")).bind(require_active).fetch_all(db).await?)
}
async fn categories(State(a):State<App>)->Result<Json<Vec<String>>>{let mut db=a.db.acquire().await?;Ok(Json(current_category_names(&mut db,false).await?))}
async fn list(State(app):State<App>, Query(q):Query<ListQuery>)->Result<Json<Page>>{
  let (p,n)=(q.page.unwrap_or(1),q.limit.unwrap_or(24));
  if !(1..=100_000).contains(&p)||!(1..=100).contains(&n){return Err(bad("Trang hoặc số lượng không hợp lệ."))}
  let cat=q.category.unwrap_or_default();let term=q.q.unwrap_or_default();let material=q.material.unwrap_or_default();
  if cat.len()>160||term.len()>160||material.len()>160||q.max_price.is_some_and(|n|n<0){return Err(bad("Bộ lọc quá dài."))}
  let sort=match q.sort.as_deref().unwrap_or("relevant"){
   "price-asc"=>"dv.price_vnd,p.slug","price-desc"=>"dv.price_vnd DESC,p.slug","name"=>"p.name,p.slug",
   "relevant"=>"CASE p.id WHEN 'moc' THEN 0 WHEN 'noma' THEN 1 WHEN 'cella' THEN 2 ELSE 3 END,p.slug",_=>return Err(bad("Thứ tự không hợp lệ."))};
  let mut tx=app.db.begin().await?;
  sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
  // Detect changed public membership/order anchors across offset pages in the same filtered read model.
  // Constant-memory aggregate over public fields only; not a full card snapshot or authorization token.
  let (total,revision):(i64,String)=sqlx::query_as(&format!("SELECT count(*),to_hex(coalesce(bit_xor(hashtextextended(jsonb_build_array(p.id,p.slug,p.name,p.default_variant_id,dv.price_vnd)::text,0)),0)) || ':' || to_hex(coalesce(bit_xor(hashtextextended(jsonb_build_array(p.id,p.slug,p.name,p.default_variant_id,dv.price_vnd)::text,1)),0)) {FROM} {FILTER}")).bind(cat.trim()).bind(term.trim()).bind(material.trim()).bind(q.max_price).fetch_one(&mut *tx).await?;
  let items=sqlx::query_as::<_,Model>(&format!("SELECT {FIELDS} {FROM} {FILTER} ORDER BY {sort} LIMIT $5 OFFSET $6"))
    .bind(cat.trim()).bind(term.trim()).bind(material.trim()).bind(q.max_price).bind(n).bind((p-1)*n).fetch_all(&mut *tx).await?;tx.commit().await?;
  Ok(Json(Page{items,total,page:p,limit:n,has_more:p*n<total,revision}))
}
async fn model(db:&mut PgConnection,slug:&str)->Result<Model>{
 if !valid_id(slug){return Err(notfound())}
 Ok(sqlx::query_as::<_,Model>(&format!("SELECT {FIELDS} {FROM} AND p.slug=$1")).bind(slug).fetch_one(db).await?)
}
// Variant gallery is authoritative only when its own primary was assigned.
// Its order is the Variant assignment order, never the ProductModel order.
fn assigned_gallery(media:Vec<Media>)->Option<Vec<Media>>{
 if media.iter().filter(|m|m.primary_image).count()==1{Some(media)}else{None}
}
async fn hydrate_variant_galleries(db:&mut PgConnection,product:&str,variants:&mut [Variant])->Result<()>{
 if variants.is_empty(){return Ok(())}
 let ids:Vec<String>=variants.iter().map(|v|v.id.clone()).collect();
 let rows=sqlx::query_as::<_,(String,String,String,String,bool)>("SELECT vm.variant_id,im.media_id,im.path,im.alt,vm.primary_image
 FROM catalog_variant_media vm JOIN catalog_product_media im USING(product_id,media_id)
 WHERE vm.product_id=$1 AND vm.variant_id=ANY($2) ORDER BY vm.variant_id,vm.position,vm.media_id")
 .bind(product).bind(&ids).fetch_all(db).await?;
 let mut by_variant:BTreeMap<String,Vec<Media>>=BTreeMap::new();
 for (variant_id,id,path,alt,primary_image) in rows{
  by_variant.entry(variant_id).or_default().push(Media{id,path,alt,primary_image});
 }
 for variant in variants{variant.gallery=assigned_gallery(by_variant.remove(&variant.id).unwrap_or_default());}
 Ok(())
}
async fn variants(db:&mut PgConnection,m:&Model)->Result<Vec<Variant>>{
 let mut rows=sqlx::query_as::<_,Variant>("SELECT v.variant_id AS id,v.sku,v.label,v.price_vnd,v.finish,v.size_label AS size,v.pack,v.pack_details,
  COALESCE((SELECT im.path FROM catalog_variant_media vm JOIN catalog_product_media im USING (product_id,media_id)
   WHERE (vm.product_id,vm.variant_id)=(v.product_id,v.variant_id) AND vm.primary_image), $3::text) AS image
  FROM catalog_public_ready_variants v JOIN catalog_public_ready_variants d ON d.product_id=v.product_id AND d.variant_id=$2
  WHERE v.product_id=$1 AND v.active AND v.price_vnd>0
  ORDER BY (v.variant_id=$2) DESC, v.variant_id")
  .bind(&m.id).bind(&m.default_variant_id).bind(&m.image).fetch_all(&mut *db).await?;
 let tuples=typed::public_tuples(db,&m.id).await?;for row in &mut rows{row.typed_selection=tuples.get(&row.id).map(|s|json!(s));row.technical=Some(json!(typed::technical_values(db,&m.id,&row.id).await?));}
 Ok(rows)
}
async fn recommendations(State(a):State<App>,Path(slug):Path<String>)->Result<Json<Vec<ProductSuggestion>>>{
 let mut tx=a.db.begin().await?;sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
 let anchor=model(&mut tx,&slug).await?;
 let refs=sqlx::query_as::<_,(String,String,Option<i64>)>("SELECT p.slug,r.reason,
  (SELECT MIN(v.price_vnd) FROM catalog_public_ready_variants v WHERE v.product_id=p.id) AS starting_price_vnd
 FROM catalog_recommendations r JOIN products p ON p.id=r.related_id
 JOIN catalog_public_ready_variants d ON (d.product_id,d.variant_id)=(p.id,p.default_variant_id) AND d.active AND d.price_vnd>0 WHERE r.product_id=$1 AND p.status='published' ORDER BY r.position,p.slug LIMIT 6")
 .bind(&anchor.id).fetch_all(&mut *tx).await?;
 let mut items=Vec::new();for(slug,reason,starting_price_vnd)in refs{items.push(ProductSuggestion{model:model(&mut tx,&slug).await?,reason,starting_price_vnd})}
 tx.commit().await?;Ok(Json(items))
}
async fn detail(State(app):State<App>,Path(slug):Path<String>)->Result<Json<Detail>>{
 let mut tx=app.db.begin().await?;sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
 let m=model(&mut tx,&slug).await?;let mut vs=variants(&mut tx,&m).await?;
 hydrate_variant_galleries(&mut tx,&m.id,&mut vs).await?;
 let measurements=crate::catalog_refs::product_measurements(&mut tx,&m.id).await?;
 let gallery=sqlx::query_as::<_,Media>("SELECT media_id AS id,path,alt,primary_image FROM catalog_product_media WHERE product_id=$1 ORDER BY position,media_id")
 .bind(&m.id).fetch_all(&mut *tx).await?;
 let fixed_values=sqlx::query_scalar::<_,Value>("SELECT jsonb_build_object('definition_id',d.id,'label',d.name,'value',fv.value,'reference_name',r.name) FROM catalog_fixed_values fv JOIN catalog_refs d ON d.id=fv.definition_id LEFT JOIN catalog_refs r ON r.id=fv.reference_id WHERE fv.product_id=$1 ORDER BY d.position,d.code")
 .bind(&m.id).fetch_all(&mut *tx).await?;
 let information=sqlx::query_as::<_,Info>("SELECT section_key AS key,title,summary,body FROM catalog_product_information WHERE product_id=$1 ORDER BY position,section_key")
 .bind(&m.id).fetch_all(&mut *tx).await?;
 let related=sqlx::query_as::<_,Related>("SELECT p.slug,p.name,r.reason FROM catalog_recommendations r JOIN products p ON p.id=r.related_id
 JOIN catalog_public_ready_variants d ON (d.product_id,d.variant_id)=(p.id,p.default_variant_id) AND d.active AND d.price_vnd>0
 WHERE r.product_id=$1 AND p.status='published' ORDER BY r.position,p.slug").bind(&m.id).fetch_all(&mut *tx).await?;
 let typed_dimensions=if vs.iter().any(|v|v.typed_selection.is_some()){Some(typed_compatible(typed::schema(&mut tx,&m.id).await?,&vs,&BTreeMap::new()))}else{None};
 tx.commit().await?;
 let dims=if typed_dimensions.is_some(){Vec::new()}else{compatible(&vs,&BTreeMap::new())};
 Ok(Json(Detail{measurements,fixed_values,typed_dimensions,model:m,variants:vs,dimensions:dims,gallery,information,related}))
}
fn val<'a>(v:&'a Variant,k:&str)->&'a str{match k {"finish"=>&v.finish,"size"=>&v.size,"pack"=>&v.pack,_=>""}}
// Normalize fully numeric *length* values only. Labels such as "2 chỗ" and pack sizes are distinct enums.
fn canonical(v:&str)->String {
 let compact=v.trim().to_lowercase().split_whitespace().collect::<Vec<_>>().join(" ");
 for (unit,scale) in [("mm",1i64),("cm",10),("m",1000)] {
  if let Some(s)=compact.strip_suffix(unit){let s=s.trim().replace(',',".");let (a,b)=s.split_once('.').unwrap_or((&s,""));
   if !a.is_empty()&&a.bytes().all(|x|x.is_ascii_digit())&&b.len()<=6&&b.bytes().all(|x|x.is_ascii_digit()){
    if let Ok(num)=format!("{a}{b:0<6}").parse::<i64>(){if let Some(um)=num.checked_mul(scale){return format!("length:{um}")}}
   }
  }
 }
 format!("option:{compact}")
}
fn compatible(vs:&[Variant],chosen:&BTreeMap<String,String>)->Vec<Dimension>{
 KEYS.iter().filter_map(|&(k,label)|{
   let mut seen=HashSet::new();let mut options=Vec::new();
   if vs.iter().all(|v|val(v,k).is_empty()){return None}
   for v in vs{let s=val(v,k);if !s.is_empty()&&chosen.iter().all(|(other,w)|other==k||canonical(val(v,other))==canonical(w))&&seen.insert(canonical(s)){options.push(s.to_owned())}}
   Some(Dimension{key:k,label,options})
 }).collect()
}
fn exact(vs:&[Variant],chosen:&BTreeMap<String,String>)->Result<Option<Variant>>{
 if chosen.len()>KEYS.len()||chosen.iter().any(|(k,v)|!KEYS.iter().any(|(key,_)|k==key)||v.trim().is_empty()||v.len()>120){return Ok(None)}
 let mut matches=vs.iter().filter(|v|KEYS.iter().all(|(k,_)|match chosen.get(*k) {
  Some(w)=>!val(v,k).is_empty()&&canonical(val(v,k))==canonical(w),None=>val(v,k).is_empty()
 }));
 let res=matches.next().cloned();
 if matches.next().is_some(){return Err(conflict("Dữ liệu cấu hình chưa nhất quán."))}
 Ok(res)
}
fn typed_compatible(dims:Vec<typed::Dim>,vs:&[Variant],picked:&BTreeMap<String,Value>)->Vec<typed::Dim>{
 let original=dims.clone();dims.into_iter().map(|mut d|{let key=d.definition_id.to_string();let all=d.clone();
  d.values.retain(|o|vs.iter().any(|v|v.typed_selection.as_ref().is_some_and(|choices|choices.get(&key).is_some_and(|val|typed::compatible_option(&all,val,&o.value))
   && picked.iter().all(|(k,p)|k==&key||original.iter().find(|d|d.definition_id.to_string()==*k).is_some_and(|s|choices.get(k).is_some_and(|val|typed::compatible_option(s,p,val)))))));d}).collect()
}
async fn resolve(State(app):State<App>,Path(slug):Path<String>,Json(selection):Json<Selection>)->Result<Json<Resolution>> {
 let mut tx=app.db.begin().await?;sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
 let m=model(&mut tx,&slug).await?;let vs=variants(&mut tx,&m).await?;
 if vs.iter().any(|v|v.typed_selection.is_some()){
 let ds=typed::schema(&mut tx,&m.id).await?;let mut variant=vs.iter().find(|v|v.typed_selection.as_ref().and_then(|s|serde_json::from_value(s.clone()).ok()).is_some_and(|s|typed::matches_public(&ds,&selection.dimensions,&s))).cloned();
 if let Some(v)=variant.as_mut(){hydrate_variant_galleries(&mut tx,&m.id,std::slice::from_mut(v)).await?;}
 let typed_compatible=Some(typed_compatible(ds,&vs,&selection.dimensions));tx.commit().await?;return Ok(Json(Resolution{variant,compatible:vec![],typed_compatible}))}
 let plain:Option<BTreeMap<_,_>>=selection.dimensions.into_iter().map(|(k,v)|v.as_str().map(|s|(k,s.to_string()))).collect();
 let (mut variant,options)=if let Some(s)=plain{(exact(&vs,&s)?,compatible(&vs,&s))}else{(None,vec![])};
 if let Some(v)=variant.as_mut(){hydrate_variant_galleries(&mut tx,&m.id,std::slice::from_mut(v)).await?;}
 tx.commit().await?;Ok(Json(Resolution{variant,compatible:options,typed_compatible:None}))
}

#[cfg(test)]mod tests{
 use super::*;
 #[test]fn assigned_gallery_preserves_variant_order_only_when_own_primary_exists(){
  let media=|id:&str,primary_image:bool|Media{id:id.into(),path:format!("/assets/{id}.png"),alt:id.into(),primary_image};
  assert!(assigned_gallery(vec![]).is_none());
  assert!(assigned_gallery(vec![media("detail",false)]).is_none());
  let own=assigned_gallery(vec![media("detail",false),media("primary",true),media("side",false)]).unwrap();
  assert_eq!(own.iter().map(|m|m.id.as_str()).collect::<Vec<_>>(),vec!["detail","primary","side"]);
  assert_eq!(own.iter().find(|m|m.primary_image).unwrap().id,"primary");
  assert!(assigned_gallery(vec![media("a",true),media("b",true)]).is_none());
 }
 fn v(id:&str,finish:&str,size:&str,pack:&str)->Variant{Variant{id:id.into(),sku:id.into(),label:id.into(),price_vnd:10,typed_selection:None,technical:None,finish:finish.into(),size:size.into(),pack:pack.into(),pack_details:None,image:None,gallery:None}}
 fn s(a:&[(&str,&str)])->BTreeMap<String,String>{a.iter().map(|(k,v)|(k.to_string(),v.to_string())).collect()}
 #[test]fn exact_requires_all_dimensions_and_known_values(){let vs=[v("x","Sage","100 cm","4 chiếc")];
 assert!(matches!(exact(&vs,&s(&[("finish","sage")])),Ok(None)));
 assert!(matches!(exact(&vs,&s(&[("finish","sage"),("size","100 cm"),("pack","4 chiếc"),("count","2")])),Ok(None)));
 assert!(matches!(exact(&vs,&s(&[("finish","sage"),("size","1 m"),("pack","4 chiếc")])),Ok(Some(ref p)) if p.id=="x"));}
 #[test]fn compatible_options_depend_on_other_choices(){let vs=[v("a","Sage","2 chỗ","4 chiếc"),v("b","Than","3 chỗ","6 chiếc")];
 let opts=compatible(&vs,&s(&[("finish","Sage")]));assert_eq!(opts.iter().find(|d|d.key=="pack").unwrap().options,vec!["4 chiếc"]);}
 #[test]fn equivalent_lengths_and_enum_labels_are_not_interchangeable(){assert_eq!(canonical("0,125 m"),canonical("125 mm"));assert_ne!(canonical("1"),canonical("1m"));assert_ne!(canonical("Bộ 4 chiếc"),canonical("4"));assert_eq!(canonical(" SAGE "),"option:sage");}
 #[test]fn ambiguous_variants_are_not_silently_substituted(){let vs=[v("a","Sage","1 m",""),v("b","sage","100 cm","")];assert!(exact(&vs,&s(&[("finish","Sage"),("size","1m")])).is_err());}
}
/// Staff-only preview reuses shopper-safe display fields and never makes a draft public.
/// Explicit null for a missing/invalid default; no implicit cheapest or first choice.
pub async fn preview(State(a):State<App>,Path(id):Path<String>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
 let model:Value=sqlx::query_scalar("SELECT jsonb_build_object('id',p.id,'slug',p.slug,'name',p.name,'category',p.category,'description',p.description,'warranty_summary',p.warranty_summary,'image',coalesce((SELECT path FROM catalog_product_media WHERE product_id=p.id AND primary_image),p.image),'default_variant_id',p.default_variant_id,'status',p.status,'merchandising',p.merchandising) FROM products p WHERE p.id=$1").bind(&id).fetch_one(&mut *tx).await?;
 let measurements=crate::catalog_refs::product_measurements(&mut tx,&id).await?;
 let image=model["image"].as_str();let default=model["default_variant_id"].as_str();
 let mut vs=sqlx::query_as::<_,Variant>("SELECT v.variant_id AS id,v.sku,v.label,v.price_vnd,v.finish,v.size_label AS size,v.pack,v.pack_details,COALESCE((SELECT im.path FROM catalog_variant_media vm JOIN catalog_product_media im USING(product_id,media_id) WHERE (vm.product_id,vm.variant_id)=(v.product_id,v.variant_id) AND vm.primary_image),$3::text) AS image
 FROM catalog_current_variants v WHERE v.product_id=$1 AND v.active AND v.price_vnd>0 AND (NOT EXISTS(SELECT 1 FROM catalog_model_schema s WHERE s.product_id=v.product_id) OR EXISTS(SELECT 1 FROM catalog_typed_ready r WHERE (r.product_id,r.variant_id)=(v.product_id,v.variant_id))) ORDER BY coalesce(v.variant_id=$2,false) DESC,v.variant_id")
 .bind(&id).bind(default).bind(image).fetch_all(&mut *tx).await?;
 let tuples=typed::public_tuples(&mut tx,&id).await?;for v in &mut vs{v.typed_selection=tuples.get(&v.id).map(|s|json!(s));v.technical=Some(json!(typed::technical_values(&mut tx,&id,&v.id).await?));}
 hydrate_variant_galleries(&mut tx,&id,&mut vs).await?;
 let typed_dims=typed::schema(&mut tx,&id).await?;
 let legacy_dims=if typed_dims.is_empty(){compatible(&vs,&BTreeMap::new())}else{vec![]};
 let gallery=sqlx::query_as::<_,Media>("SELECT media_id AS id,path,alt,primary_image FROM catalog_product_media WHERE product_id=$1 ORDER BY position,media_id").bind(&id).fetch_all(&mut *tx).await?;
 let fixed_values=sqlx::query_scalar::<_,Value>("SELECT jsonb_build_object('definition_id',d.id,'label',d.name,'value',fv.value,'reference_name',r.name) FROM catalog_fixed_values fv JOIN catalog_refs d ON d.id=fv.definition_id LEFT JOIN catalog_refs r ON r.id=fv.reference_id WHERE fv.product_id=$1 ORDER BY d.position,d.code").bind(&id).fetch_all(&mut *tx).await?;
 let information=sqlx::query_as::<_,Info>("SELECT section_key AS key,title,summary,body FROM catalog_product_information WHERE product_id=$1 ORDER BY position,section_key").bind(&id).fetch_all(&mut *tx).await?;
 tx.commit().await?;
 let selected=vs.iter().find(|v|default==Some(v.id.as_str()));let price=selected.map(|v|v.price_vnd);let mut p=model.clone();p["price_vnd"]=json!(price);p["variant_count"]=json!(vs.len());
 Ok(Json(json!({"model":p,"measurements":measurements,"default_variant":selected,"variants":vs,"typed_dimensions":typed_dims,"dimensions":legacy_dims,"gallery":gallery,"fixed_values":fixed_values,"information":information,"related":[]})))
}
