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
fn validate_cart_eligibility(i:&CartEligibility)->Result<()>{
 if !valid_id(&i.product_id)||!valid_id(&i.variant_id)||i.requested_qty<=0{return Err(bad("Sản phẩm hoặc số lượng không hợp lệ."))}
 Ok(())
}
fn cart_advisory(qty:Option<i32>,requested_qty:i32)->Advisory{
 let reason=match qty{None=>Some("unavailable"),Some(0)=>Some("out_of_stock"),Some(_) if requested_qty>99=>Some("quantity_limit"),Some(n) if n<requested_qty=>Some("insufficient_quantity"),Some(_)=>None};
 Advisory{eligible:reason.is_none(),reason}
}
async fn cart_eligibility(State(a):State<App>,Json(i):Json<CartEligibility>)->Result<Json<Advisory>>{
 validate_cart_eligibility(&i)?;
 let qty=sqlx::query_scalar::<_,i32>("SELECT COALESCE(inventory.qty,0) FROM products p
 JOIN catalog_public_ready_variants dv ON (p.id,p.default_variant_id)=(dv.product_id,dv.variant_id) AND dv.active AND dv.price_vnd>0
 JOIN catalog_public_ready_variants sv ON p.id=sv.product_id AND sv.variant_id=$2 AND sv.active AND sv.price_vnd>0

 LEFT JOIN inventory ON (inventory.product_id,inventory.variant_id)=(sv.product_id,sv.variant_id) WHERE p.status='published' AND p.id=$1")
 .bind(&i.product_id).bind(&i.variant_id).fetch_optional(&a.db).await?;
 Ok(Json(cart_advisory(qty,i.requested_qty)))
}
/// Current public category projection; editorial destinations also require a live Category reference.
pub(crate) async fn current_category_names(db:&mut PgConnection,require_active:bool)->Result<Vec<String>>{
 Ok(sqlx::query_scalar(&format!("SELECT DISTINCT p.category {FROM} AND (NOT $1::boolean OR EXISTS(SELECT 1 FROM catalog_ref_categories pc JOIN catalog_refs c ON c.id=pc.category_id WHERE pc.product_id=p.id AND c.kind='category' AND c.active AND c.name=p.category)) ORDER BY p.category")).bind(require_active).fetch_all(db).await?)
}
async fn categories(State(a):State<App>)->Result<Json<Vec<String>>>{let mut db=a.db.acquire().await?;Ok(Json(current_category_names(&mut db,false).await?))}
fn validate_catalog_query(q:&ListQuery)->Result<(i64,i64,&'static str)>{
  let (p,n)=(q.page.unwrap_or(1),q.limit.unwrap_or(24));
  if !(1..=100_000).contains(&p)||!(1..=100).contains(&n){return Err(bad("Trang hoặc số lượng không hợp lệ."))}
  if q.category.as_deref().unwrap_or("").len()>160||q.q.as_deref().unwrap_or("").len()>160||q.material.as_deref().unwrap_or("").len()>160||q.max_price.is_some_and(|n|n<0){return Err(bad("Bộ lọc quá dài."))}
  let sort=match q.sort.as_deref().unwrap_or("relevant"){
   "price-asc"=>"dv.price_vnd,p.slug","price-desc"=>"dv.price_vnd DESC,p.slug","name"=>"p.name,p.slug",
   "relevant"=>"CASE p.id WHEN 'moc' THEN 0 WHEN 'noma' THEN 1 WHEN 'cella' THEN 2 ELSE 3 END,p.slug",_=>return Err(bad("Thứ tự không hợp lệ."))};
  Ok((p,n,sort))
}
fn catalog_has_more(page:i64,limit:i64,total:i64)->bool{page*limit<total}
async fn list(State(app):State<App>, Query(q):Query<ListQuery>)->Result<Json<Page>>{
  let (p,n,sort)=validate_catalog_query(&q)?;
  let cat=q.category.unwrap_or_default();let term=q.q.unwrap_or_default();let material=q.material.unwrap_or_default();
  let mut tx=app.db.begin().await?;
  sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
  // Detect changed public membership/order anchors across offset pages in the same filtered read model.
  // Constant-memory aggregate over public fields only; not a full card snapshot or authorization token.
  let (total,revision):(i64,String)=sqlx::query_as(&format!("SELECT count(*),to_hex(coalesce(bit_xor(hashtextextended(jsonb_build_array(p.id,p.slug,p.name,p.default_variant_id,dv.price_vnd)::text,0)),0)) || ':' || to_hex(coalesce(bit_xor(hashtextextended(jsonb_build_array(p.id,p.slug,p.name,p.default_variant_id,dv.price_vnd)::text,1)),0)) {FROM} {FILTER}")).bind(cat.trim()).bind(term.trim()).bind(material.trim()).bind(q.max_price).fetch_one(&mut *tx).await?;
  let items=sqlx::query_as::<_,Model>(&format!("SELECT {FIELDS} {FROM} {FILTER} ORDER BY {sort} LIMIT $5 OFFSET $6"))
    .bind(cat.trim()).bind(term.trim()).bind(material.trim()).bind(q.max_price).bind(n).bind((p-1)*n).fetch_all(&mut *tx).await?;tx.commit().await?;
  Ok(Json(Page{items,total,page:p,limit:n,has_more:catalog_has_more(p,n,total),revision}))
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

 fn invalid<T>(r:Result<T>){assert!(matches!(r,Err(e) if e.0==axum::http::StatusCode::UNPROCESSABLE_ENTITY));}
 fn query(v:Value)->ListQuery{serde_json::from_value(v).unwrap()}
 #[test]fn catalog_page_bounds_and_continuation_match_contract(){
  let (p,n,_)=validate_catalog_query(&query(json!({}))).ok().unwrap();assert_eq!((p,n),(1,24));
  let (p,n,_)=validate_catalog_query(&query(json!({"page":100_000,"limit":100}))).ok().unwrap();assert_eq!((p,n),(100_000,100));
  for (page,limit) in [(0,24),(-1,24),(100_001,24),(1,0),(1,101)]{invalid(validate_catalog_query(&query(json!({"page":page,"limit":limit}))));}
  assert!(catalog_has_more(1,24,25));assert!(!catalog_has_more(1,24,24));
  assert!(!catalog_has_more(2,24,25));assert!(!catalog_has_more(1,24,0));
 }
 #[test]fn catalog_filter_and_sort_validation_before_query(){
  for sort in ["relevant","price-asc","price-desc","name"]{
   assert!(validate_catalog_query(&query(json!({"sort":sort,"category":"x".repeat(160),"q":"y".repeat(160),"material":"z".repeat(160),"max_price":0}))).is_ok());
  }
  for filter in [json!({"sort":"unknown"}),json!({"category":"x".repeat(161)}),json!({"q":"x".repeat(161)}),json!({"material":"x".repeat(161)}),json!({"max_price":-1})]{invalid(validate_catalog_query(&query(filter)));}
  assert!(serde_json::from_value::<ListQuery>(json!({"unexpected":true})).is_err());
 }
 #[test]fn cart_advisory_validates_exact_identity_and_positive_quantity(){
  let request=|p:&str,v:&str,n|CartEligibility{product_id:p.into(),variant_id:v.into(),requested_qty:n};
  assert!(validate_cart_eligibility(&request("model-1","sku_2",1)).is_ok());
  for (p,v,n) in [("","sku",1),("model","",1),("bad/id","sku",1),("model","bad/key",1),("model","sku",0),("model","sku",-1)]{invalid(validate_cart_eligibility(&request(p,v,n)));}
  assert!(serde_json::from_value::<CartEligibility>(json!({"product_id":"model","variant_id":"v","requested_qty":1,"stock":99})).is_err());
 }
 #[test]fn cart_advisory_distinguishes_unavailable_stock_limit_and_exact_packs(){
  for (stock,requested,reason) in [(None,1,Some("unavailable")),(Some(0),1,Some("out_of_stock")),(Some(100),100,Some("quantity_limit")),(Some(2),3,Some("insufficient_quantity")),(Some(2),2,None),(Some(99),99,None)]{
   let decision=cart_advisory(stock,requested);assert_eq!(decision.eligible,reason.is_none());assert_eq!(decision.reason,reason);
   assert_eq!(serde_json::to_value(decision).unwrap(),json!({"eligible":reason.is_none(),"reason":reason}));
  }
 }
 #[test]fn exact_no_dimensions_and_blank_or_unexpected_configuration(){
  let single=[v("single","","","")];
  assert!(matches!(exact(&single,&s(&[])),Ok(Some(ref r)) if r.id=="single"));
  assert!(matches!(exact(&single,&s(&[("finish","Sage")])),Ok(None)));
  let options=[v("red","Red","","")];
  for bad in ["","  ","Blue"]{assert!(matches!(exact(&options,&s(&[("finish",bad)])),Ok(None)));}
  let too_long="a".repeat(121);assert!(matches!(exact(&options,&s(&[("finish",&too_long)])),Ok(None)));
  assert!(matches!(exact(&options,&s(&[("finish","Red"),("pack","4")])),Ok(None)));
 }
 #[test]fn legacy_compatible_deduplicates_equivalent_lengths_in_stable_order(){
  let vs=[v("a","Sage","100 cm","4 chiếc"),v("b","sage","1 m","6 chiếc"),v("c","Than","200 cm","4 chiếc")];
  let all=compatible(&vs,&s(&[]));assert_eq!(all.iter().map(|d|d.key).collect::<Vec<_>>(),vec!["finish","size","pack"]);
  assert_eq!(all[0].options,vec!["Sage","Than"]);assert_eq!(all[1].options,vec!["100 cm","200 cm"]);
  let constrained=compatible(&vs,&s(&[("size","1m"),("pack","6 chiếc")]));
  assert_eq!(constrained[0].options,vec!["sage"]);
  assert_eq!(constrained[2].options,vec!["4 chiếc","6 chiếc"]);
 }
 fn choice(value:Value,key:&str,active:bool)->typed::Choice{
  serde_json::from_value(json!({"value":value,"label":key,"key":key,"active":active})).unwrap()
 }
 fn dim(id:u128,code:&str,kind:&str,values:Vec<typed::Choice>)->typed::Dim{
  typed::Dim{definition_id:uuid::Uuid::from_u128(id),code:code.into(),label:code.into(),role:"other".into(),active:true,kind:kind.into(),values}
 }
 #[test]fn typed_public_compatible_keeps_schema_order_and_only_present_combinations(){
  let finish=dim(1,"finish","text",vec![choice(json!("Blue"),"blue",true),choice(json!("Green"),"green",false),choice(json!("Red"),"red",true)]);
  let size=dim(2,"size","number",vec![choice(json!({"amount":300,"unit":"mm"}),"300",true),choice(json!({"amount":200,"unit":"mm"}),"200",true)]);
  let fk=finish.definition_id.to_string();let sk=size.definition_id.to_string();
  let mut red=v("red","","","");red.typed_selection=Some(json!(BTreeMap::from([(fk.clone(),json!("RED")),(sk.clone(),json!({"amount":20,"unit":"cm"}))])));
  let mut blue=v("blue","","","");blue.typed_selection=Some(json!(BTreeMap::from([(fk.clone(),json!("Blue")),(sk.clone(),json!({"amount":300,"unit":"mm"}))])));
  let vs=[red,blue];let dims=vec![finish,size];
  let all=typed_compatible(dims.clone(),&vs,&BTreeMap::new());
  assert_eq!(all.iter().map(|d|d.code.as_str()).collect::<Vec<_>>(),vec!["finish","size"]);
  assert_eq!(all[0].values.iter().map(|o|o.key.as_str()).collect::<Vec<_>>(),vec!["blue","red"]);
  assert_eq!(all[1].values.iter().map(|o|o.key.as_str()).collect::<Vec<_>>(),vec!["300","200"]);
  let selected=typed_compatible(dims.clone(),&vs,&BTreeMap::from([(fk.clone(),json!("red"))]));
  assert_eq!(selected[1].values.iter().map(|o|o.key.as_str()).collect::<Vec<_>>(),vec!["200"]);
  let by_size=typed_compatible(dims.clone(),&vs,&BTreeMap::from([(sk,json!({"amount":30,"unit":"cm"}))]));
  assert_eq!(by_size[0].values.iter().map(|o|o.key.as_str()).collect::<Vec<_>>(),vec!["blue"]);
  let invalid=typed_compatible(dims,&vs,&BTreeMap::from([("unknown".into(),json!("value"))]));
  assert!(invalid.iter().all(|d|d.values.is_empty()));
 }
 #[test]fn shopper_catalog_dto_keeps_exact_price_and_excludes_operational_state(){
  let model=Model{id:"model".into(),slug:"model".into(),name:"Name".into(),description:"Descriptor".into(),category:"Category".into(),default_variant_id:"v".into(),image:None,price_vnd:120000,variant_count:1,merchandising:None,warranty_summary:Some("Authored summary".into())};
  let mut variant=v("v","Red","200 mm","Bộ 4");variant.price_vnd=120000;variant.pack_details=Some(json!({"quantity":4,"selling_unit":"bộ","base_unit":"chiếc"}));
  let model=serde_json::to_value(model).unwrap();let variant=serde_json::to_value(variant).unwrap();
  assert_eq!(model["default_variant_id"],variant["id"]);assert_eq!(model["price_vnd"],variant["price_vnd"]);
  assert_eq!(variant["pack_details"]["quantity"],4);assert_eq!(model["warranty_summary"],"Authored summary");
  for key in ["stock","inventory","warehouse","purchase_limit","order_id","warranty_claim","cost_vnd"]{assert!(model.get(key).is_none()&&variant.get(key).is_none());}
 }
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
