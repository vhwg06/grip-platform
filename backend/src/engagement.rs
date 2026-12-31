//! Customer intent and verified reviews. Public projections cannot return Account contact data.
use crate::{common::{App,Session,Staff,Result,require_member,notfound,bad,conflict,text_in,valid_id},orders::review_purchase};
use axum::{Json,Router,Extension,extract::{State,Path,Query},routing::{get,post,patch,put},http::StatusCode};
use serde::{Serialize,Deserialize}; use serde_json::{Value,json};
use uuid::Uuid;use chrono::{DateTime,Utc};use sqlx::FromRow;
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Name{name:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Sharing{enabled:bool}
#[derive(Deserialize,Default)]struct Selection{variant_id:Option<String>}
#[derive(Serialize,Deserialize,FromRow)]struct Item{product_id:String,variant_id:String}
#[derive(Serialize,FromRow)]struct List{id:Uuid,name:String,is_default:bool,share_ref:Option<Uuid>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct ReviewIn{rating:i32,#[serde(default)]title:String,body:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Moderate{action:String,reason:Option<String>}
#[derive(Deserialize)]struct Queue{state:Option<String>,rating:Option<i32>,product_id:Option<String>,q:Option<String>,submitted_after:Option<DateTime<Utc>>,submitted_before:Option<DateTime<Utc>>,limit:Option<i64>,offset:Option<i64>}
#[derive(Serialize,FromRow)]struct Review{id:Uuid,product_id:String,rating:i32,title:String,body:String,state:String,submitted_at:DateTime<Utc>,published_at:Option<DateTime<Utc>>}
pub fn customer()->Router<App>{Router::new()
 .route("/engagement/lists",get(lists).post(create_list))
 .route("/engagement/lists/{id}",patch(rename_list).delete(delete_list))
 .route("/engagement/lists/{id}/share",put(share))
 .route("/engagement/lists/{id}/items/{product}",put(add_item).delete(remove_item))
 .route("/engagement/shared/{token}/copy",post(copy_shared))
 .route("/engagement/products/{id}/eligibility",get(eligible))
 .route("/engagement/products/{id}/reviews",post(submit))}
pub fn public()->Router<App>{Router::new().route("/engagement/products/{id}/reviews",get(published)).route("/engagement/shared/{token}",get(shared))}
pub fn staff()->Router<App>{Router::new()
 .route("/admin/engagement/reviews",get(queue))
 .route("/admin/engagement/reviews/{id}/moderate",post(moderate))
 .route("/admin/engagement/reviews/{id}/history",get(history))}
async fn get_list(app:&App,owner:Uuid,id:&str)->Result<List>{
 if id=="default"{
  // Lazily allocate default-list sharing metadata. Actual default product refs stay in saved_products.
  sqlx::query("INSERT INTO engagement_lists(id,owner_id,name,is_default) VALUES($1,$2,'Đã lưu',true) ON CONFLICT DO NOTHING").bind(Uuid::new_v4()).bind(owner).execute(&app.db).await?;
  return Ok(sqlx::query_as("SELECT id,name,is_default,share_ref FROM engagement_lists WHERE owner_id=$1 AND is_default").bind(owner).fetch_one(&app.db).await?)
 }
 let id=Uuid::parse_str(id).map_err(|_|notfound())?;
 Ok(sqlx::query_as("SELECT id,name,is_default,share_ref FROM engagement_lists WHERE owner_id=$1 AND id=$2").bind(owner).bind(id).fetch_one(&app.db).await?)}
async fn item_refs(app:&App,owner:Uuid,list:&List)->Result<Vec<Item>>{
 if list.is_default {Ok(sqlx::query_as("SELECT product_id,'' AS variant_id FROM saved_products WHERE owner_id=$1 UNION SELECT product_id,variant_id FROM engagement_list_items WHERE list_id=$2 ORDER BY product_id,variant_id").bind(owner).bind(list.id).fetch_all(&app.db).await?)}else{
 Ok(sqlx::query_as("SELECT product_id,variant_id FROM engagement_list_items WHERE list_id=$1 ORDER BY created_at,product_id,variant_id").bind(list.id).fetch_all(&app.db).await?)}}
fn owner_list_projection(l:List,it:Vec<Item>)->Value{
 let id=if l.is_default{"default".into()}else{l.id.to_string()};
 json!({"id":id,"name":l.name,"is_default":l.is_default,"share_ref":l.share_ref,"selections":it,
  "items":it.iter().map(|i|i.product_id.as_str()).collect::<std::collections::BTreeSet<_>>()})
}
async fn lists(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Value>>{
 let user=require_member(&s)?;let _=get_list(&a,user,"default").await?;
 let ls:Vec<List>=sqlx::query_as("SELECT id,name,is_default,share_ref FROM engagement_lists WHERE owner_id=$1 ORDER BY is_default DESC,created_at,id").bind(user).fetch_all(&a.db).await?;
 let mut out=vec![];for l in ls{let it=item_refs(&a,user,&l).await?;out.push(owner_list_projection(l,it));}Ok(Json(json!(out)))}
fn validate_name(n:&str)->Result<()>{if !text_in(n,1,80)||n.trim().to_lowercase()=="đã lưu"{Err(bad("Tên danh sách chưa hợp lệ."))}else{Ok(())}}
fn validate_named_list_capacity(count:i64)->Result<()>{if count>=100{Err(bad("Đã đạt giới hạn danh sách."))}else{Ok(())}}
fn valid_selection_ref(product:&str,variant:&str)->bool{valid_id(product)&&(variant.is_empty()||valid_id(variant))}
fn model_only_default(is_default:bool,variant:&str)->bool{is_default&&variant.is_empty()}
async fn create_list(State(a):State<App>,Extension(s):Extension<Session>,Json(input):Json<Name>)->Result<(StatusCode,Json<List>)>{
 let user=require_member(&s)?;validate_name(&input.name)?;
 let mut tx=a.db.begin().await?;sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(user).fetch_one(&mut *tx).await?;
 let count:i64=sqlx::query_scalar("SELECT count(*) FROM engagement_lists WHERE owner_id=$1 AND NOT is_default").bind(user).fetch_one(&mut *tx).await?;
 validate_named_list_capacity(count)?;
 let list=sqlx::query_as("INSERT INTO engagement_lists(id,owner_id,name) VALUES ($1,$2,$3) RETURNING id,name,is_default,share_ref")
 .bind(Uuid::new_v4()).bind(user).bind(input.name.trim()).fetch_one(&mut *tx).await?;tx.commit().await?;Ok((StatusCode::CREATED,Json(list)))}
async fn rename_list(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<String>,Json(input):Json<Name>)->Result<StatusCode>{
 let u=require_member(&s)?;validate_name(&input.name)?;let l=get_list(&a,u,&id).await?;
 if l.is_default{return Err(conflict("Không thể đổi tên danh sách mặc định."))}
 sqlx::query("UPDATE engagement_lists SET name=$3 WHERE id=$1 AND owner_id=$2").bind(l.id).bind(u).bind(input.name.trim()).execute(&a.db).await?;Ok(StatusCode::NO_CONTENT)}
async fn delete_list(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<String>)->Result<StatusCode>{
 let u=require_member(&s)?;let l=get_list(&a,u,&id).await?;if l.is_default{return Err(conflict("Không thể xóa danh sách mặc định."))}
 sqlx::query("DELETE FROM engagement_lists WHERE id=$1 AND owner_id=$2 AND NOT is_default").bind(l.id).bind(u).execute(&a.db).await?;Ok(StatusCode::NO_CONTENT)}
async fn share(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<String>,Json(input):Json<Sharing>)->Result<Json<Value>>{
 let u=require_member(&s)?;let l=get_list(&a,u,&id).await?;let token:Option<Uuid>=if input.enabled{Some(Uuid::new_v4())}else{None};
 let t:Option<Uuid>=sqlx::query_scalar("UPDATE engagement_lists SET share_ref=CASE WHEN $3::uuid IS NULL THEN NULL ELSE coalesce(share_ref,$3) END WHERE id=$1 AND owner_id=$2 RETURNING share_ref").bind(l.id).bind(u).bind(token).fetch_one(&a.db).await?;
 Ok(Json(json!({"share_ref":t})))}
async fn add_item(State(a):State<App>,Extension(s):Extension<Session>,Path((id,p)):Path<(String,String)>,Query(q):Query<Selection>)->Result<StatusCode>{
 let u=require_member(&s)?;let l=get_list(&a,u,&id).await?;let v=q.variant_id.unwrap_or_default();if !valid_selection_ref(&p,&v){return Err(bad("Lựa chọn không hợp lệ."))}
 // Validate the current public-ready configuration, not merely an active legacy variant,
 // a client price or inventory. An empty variant retains model-only intent via its ready default.
 let ok:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM products p JOIN catalog_public_ready_variants v ON v.product_id=p.id AND v.variant_id=coalesce(nullif($2,''),p.default_variant_id) WHERE p.id=$1 AND p.status='published')")
 .bind(&p).bind(&v).fetch_one(&a.db).await?;if !ok{return Err(notfound())}
 if model_only_default(l.is_default,&v){
 sqlx::query("INSERT INTO saved_products(owner_id,product_id) VALUES($1,$2) ON CONFLICT DO NOTHING").bind(u).bind(p).execute(&a.db).await?;}else{
 sqlx::query("INSERT INTO engagement_list_items(list_id,product_id,variant_id) VALUES($1,$2,$3) ON CONFLICT DO NOTHING").bind(l.id).bind(p).bind(v).execute(&a.db).await?;}
 Ok(StatusCode::NO_CONTENT)}
async fn remove_item(State(a):State<App>,Extension(s):Extension<Session>,Path((id,p)):Path<(String,String)>,Query(q):Query<Selection>)->Result<StatusCode>{
 let u=require_member(&s)?;let l=get_list(&a,u,&id).await?;
 if model_only_default(l.is_default,q.variant_id.as_deref().unwrap_or("")){sqlx::query("DELETE FROM saved_products WHERE owner_id=$1 AND product_id=$2").bind(u).bind(p).execute(&a.db).await?;}else{
 sqlx::query("DELETE FROM engagement_list_items WHERE list_id=$1 AND product_id=$2 AND variant_id=coalesce($3,'')").bind(l.id).bind(p).bind(q.variant_id).execute(&a.db).await?;}Ok(StatusCode::NO_CONTENT)}
fn public_shared_projection(name:String,selections:Vec<Item>)->Value{json!({"name":name,"selections":selections})}
async fn shared(State(a):State<App>,Path(t):Path<Uuid>)->Result<Json<Value>>{
 // Read the list and items in one snapshot. Decode exact public selection fields, then serialize the shopper-safe DTO.
 let row:(String,sqlx::types::Json<Vec<Item>>)=sqlx::query_as("SELECT l.name, CASE WHEN l.is_default THEN (SELECT coalesce(jsonb_agg(jsonb_build_object('product_id',sel.product_id,'variant_id',sel.variant_id) ORDER BY sel.product_id,sel.variant_id),'[]') FROM (SELECT product_id,'' AS variant_id FROM saved_products WHERE owner_id=l.owner_id UNION SELECT product_id,variant_id FROM engagement_list_items WHERE list_id=l.id) sel) ELSE (SELECT coalesce(jsonb_agg(jsonb_build_object('product_id',i.product_id,'variant_id',i.variant_id) ORDER BY i.created_at,i.product_id),'[]') FROM engagement_list_items i WHERE i.list_id=l.id) END AS items FROM engagement_lists l WHERE l.share_ref=$1").bind(t).fetch_one(&a.db).await?;
 Ok(Json(public_shared_projection(row.0,row.1.0)))}
async fn copy_shared(State(a):State<App>,Extension(s):Extension<Session>,Path(t):Path<Uuid>,Json(input):Json<Name>)->Result<(StatusCode,Json<Value>)>{
 let u=require_member(&s)?;validate_name(&input.name)?;let id=Uuid::new_v4();let mut tx=a.db.begin().await?;
 sqlx::query("SELECT id FROM accounts WHERE id=$1 FOR UPDATE").bind(u).fetch_one(&mut *tx).await?;
 let n:i64=sqlx::query_scalar("SELECT count(*) FROM engagement_lists WHERE owner_id=$1 AND NOT is_default").bind(u).fetch_one(&mut *tx).await?;
 validate_named_list_capacity(n)?;
 let (src,owner,default):(Uuid,Uuid,bool)=sqlx::query_as("SELECT id,owner_id,is_default FROM engagement_lists WHERE share_ref=$1 FOR SHARE").bind(t).fetch_one(&mut *tx).await?;
 sqlx::query("INSERT INTO engagement_lists(id,owner_id,name) VALUES($1,$2,$3)").bind(id).bind(u).bind(input.name.trim()).execute(&mut *tx).await?;
 if default{sqlx::query("INSERT INTO engagement_list_items(list_id,product_id) SELECT $1,product_id FROM saved_products WHERE owner_id=$2").bind(id).bind(owner).execute(&mut *tx).await?;} {
 sqlx::query("INSERT INTO engagement_list_items(list_id,product_id,variant_id) SELECT $1,product_id,variant_id FROM engagement_list_items WHERE list_id=$2").bind(id).bind(src).execute(&mut *tx).await?;}tx.commit().await?;
 Ok((StatusCode::CREATED,Json(json!({"id":id}))))}
fn review_eligibility_projection(already_submitted:bool,delivered_purchase:bool)->Value{
 json!({"eligible":!already_submitted&&delivered_purchase,"already_submitted":already_submitted})
}
async fn eligible(State(a):State<App>,Extension(s):Extension<Session>,Path(p):Path<String>)->Result<Json<Value>>{
 let u=require_member(&s)?;let has:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM product_reviews WHERE owner_id=$1 AND product_id=$2)").bind(u).bind(&p).fetch_one(&a.db).await?;
 let qualifies=!has&&review_purchase(&a,u,&p).await?.is_some();Ok(Json(review_eligibility_projection(has,qualifies)))}
fn validate_review(v:&ReviewIn)->Result<()>{if !(1..=5).contains(&v.rating)||!text_in(&v.body,1,4000)||!text_in(&v.title,0,140){Err(bad("Vui lòng chọn 1–5 sao và nhập nhận xét hợp lệ."))}else{Ok(())}}
async fn submit(State(a):State<App>,Extension(s):Extension<Session>,Path(p):Path<String>,Json(v):Json<ReviewIn>)->Result<(StatusCode,Json<Value>)>{
 let u=require_member(&s)?;validate_review(&v)?;
 let order=review_purchase(&a,u,&p).await?.ok_or_else(||conflict("Chưa có đơn hàng đủ điều kiện đánh giá."))?;
 let id=Uuid::new_v4();sqlx::query("INSERT INTO product_reviews(id,owner_id,product_id,order_id,rating,title,body) VALUES($1,$2,$3,$4,$5,$6,$7)")
 .bind(id).bind(u).bind(p).bind(order).bind(v.rating).bind(v.title.trim()).bind(v.body.trim()).execute(&a.db).await?;Ok((StatusCode::CREATED,Json(json!({"id":id,"state":"pending"}))))}
#[derive(Deserialize)] struct ReviewPage {offset:Option<i64>,limit:Option<i64>}
fn review_window(page:&ReviewPage)->Result<(i64,i64)>{
 let offset=page.offset.unwrap_or(0);let limit=page.limit.unwrap_or(20);
 if !(0..=1_000_000).contains(&offset)||!(1..=100).contains(&limit){return Err(bad("Trang đánh giá không hợp lệ."))}
 Ok((offset,limit))
}
fn next_review_offset(offset:i64,limit:i64,count:i64)->Option<i64>{(offset+limit<count).then_some(offset+limit)}
fn public_review_row(r:Review)->Value{json!({"id":r.id,"product_id":r.product_id,"rating":r.rating,"title":r.title,"body":r.body,"published_at":r.published_at,"author_display":"Khách hàng GRIP","verified_purchase":true})}
fn public_review_page(rows:Vec<Review>,count:i64,average:Option<f64>,revision:String,offset:i64,limit:i64)->Value{
 let public_rows:Vec<Value>=rows.into_iter().map(public_review_row).collect();
 json!({"count":count,"average":average,"revision":revision,"reviews":public_rows,"next_offset":next_review_offset(offset,limit,count)})
}
async fn published(State(a):State<App>,Path(p):Path<String>,Query(page):Query<ReviewPage>)->Result<Json<Value>>{
 let (offset,limit)=review_window(&page)?;
 // Page rows and rating totals must observe the same published set, even if moderation
 // commits between these reads. Preserve the bounded page and existing JSON projection.
 let mut tx=a.db.begin().await?;
 sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY").execute(&mut *tx).await?;
 let rows:Vec<Review>=sqlx::query_as("SELECT id,product_id,rating,title,body,state,submitted_at,published_at FROM product_reviews WHERE product_id=$1 AND state='published' ORDER BY published_at DESC,id LIMIT $2 OFFSET $3").bind(&p).bind(limit).bind(offset).fetch_all(&mut *tx).await?;
 // Public-only, constant-memory set change detector; not an authorization token.
 let (count,average,revision):(i64,Option<f64>,String)=sqlx::query_as("SELECT count(*),avg(rating)::float8,to_hex(coalesce(bit_xor(hashtextextended(id::text || ':' || coalesce(extract(epoch from published_at)::text,'null'),0)),0)) || ':' || to_hex(coalesce(bit_xor(hashtextextended(id::text || ':' || coalesce(extract(epoch from published_at)::text,'null'),1)),0)) FROM product_reviews WHERE product_id=$1 AND state='published'").bind(p).fetch_one(&mut *tx).await?;
 tx.commit().await?;
 Ok(Json(public_review_page(rows,count,average,revision,offset,limit)))}
fn queue_scope(q:&Queue)->Result<(String,i64,i64)>{
 let s=q.state.as_deref().unwrap_or("pending");let limit=q.limit.unwrap_or(100);let offset=q.offset.unwrap_or(0);
 if !matches!(s,"pending"|"published"|"hidden"|"rejected")||q.rating.is_some_and(|r|!(1..=5).contains(&r))||q.product_id.as_deref().is_some_and(|p|!valid_id(p))||q.q.as_ref().is_some_and(|x|x.chars().count()>200)||!(1..=500).contains(&limit)||!(0..=1_000_000).contains(&offset)||q.submitted_after.as_ref().zip(q.submitted_before.as_ref()).is_some_and(|(a,b)|a>=b){return Err(bad("Bộ lọc chưa hợp lệ."))}
 Ok((s.to_owned(),limit,offset))
}
async fn queue(State(a):State<App>,Query(q):Query<Queue>)->Result<Json<Vec<Value>>>{
 let (s,limit,offset)=queue_scope(&q)?;
 // Staff-only trusted moderation projection. No password, phone, email or order contents.
 let rows=sqlx::query_scalar("SELECT jsonb_build_object('id',r.id,'product_id',r.product_id,'product_name',c.name,'rating',r.rating,'title',r.title,'body',r.body,'state',r.state,'submitted_at',r.submitted_at,'published_at',r.published_at,'verified_purchase',true,'owner_id',r.owner_id,'order_id',r.order_id) FROM product_reviews r LEFT JOIN catalog_projection c ON c.id=r.product_id WHERE r.state=$1 AND ($2::int IS NULL OR r.rating=$2) AND ($3::text IS NULL OR r.product_id=$3) AND ($4::text IS NULL OR position(lower($4) in lower(concat_ws(' ',r.title,r.body,r.product_id,c.name)))>0) AND ($5::timestamptz IS NULL OR r.submitted_at >=$5) AND ($6::timestamptz IS NULL OR r.submitted_at <$6) ORDER BY r.submitted_at,r.id LIMIT $7 OFFSET $8")
 .bind(s).bind(q.rating).bind(q.product_id).bind(q.q).bind(q.submitted_after).bind(q.submitted_before).bind(limit).bind(offset).fetch_all(&a.db).await?;
 Ok(Json(rows))}

fn moderation_transition(v:&Moderate)->Result<(&'static str,&'static str,Option<&str>)>{
 let (from,to)=match v.action.as_str(){"approve"=>("pending","published"),"reject"=>("pending","rejected"),"hide"=>("published","hidden"),_=>return Err(bad("Thao tác không hợp lệ."))};
 let reason=if v.action=="approve"{None}else{match v.reason.as_deref(){Some(s @ ("spam"|"off_topic"|"abusive"|"private_information"))=>Some(s),_=>return Err(bad("Cần lý do kiểm duyệt hợp lệ."))}};
 Ok((from,to,reason))
}
async fn moderate(State(a):State<App>,Extension(staff):Extension<Staff>,Path(id):Path<Uuid>,Json(v):Json<Moderate>)->Result<Json<Review>>{
 let (from,to,reason)=moderation_transition(&v)?;
 let mut tx=a.db.begin().await?;let row:Review=sqlx::query_as("UPDATE product_reviews SET state=$3,published_at=CASE WHEN $3='published' THEN now() ELSE published_at END WHERE id=$1 AND state=$2 RETURNING id,product_id,rating,title,body,state,submitted_at,published_at")
 .bind(id).bind(from).bind(to).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Trạng thái đã thay đổi hoặc không khả dụng."))?;
 sqlx::query("INSERT INTO review_moderation_events(review_id,actor_id,action,reason,prior_state,new_state) VALUES($1,$2,$3,$4,$5,$6)").bind(id).bind(staff.actor_id).bind(&v.action).bind(reason).bind(from).bind(to).execute(&mut *tx).await?;
 tx.commit().await?;Ok(Json(row))}
async fn history(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{
 let events:Vec<Value>=sqlx::query_scalar("SELECT jsonb_build_object('actor_id',actor_id,'action',action,'reason',reason,'prior_state',prior_state,'new_state',new_state,'acted_at',acted_at) FROM review_moderation_events WHERE review_id=$1 ORDER BY id")
 .bind(id).fetch_all(&a.db).await?;Ok(Json(json!(events)))}

#[cfg(test)]
mod tests {
 use super::*;
 fn review(rating:i32,title:&str,body:&str)->ReviewIn{ReviewIn{rating,title:title.into(),body:body.into()}}
 fn command(action:&str,reason:Option<&str>)->Moderate{Moderate{action:action.into(),reason:reason.map(str::to_owned)}}
 fn query(v:Value)->Queue{serde_json::from_value(v).unwrap()}
 fn invalid<T>(r:Result<T>){assert!(matches!(r,Err(e) if e.0==StatusCode::UNPROCESSABLE_ENTITY));}

 #[test] fn named_list_name_trimming_and_unicode_reserved_default(){
  for name in ["Đã lưu","ĐÃ LƯU","đã lưu","  Đã LƯU  ","","  ","A\0B"]{invalid(validate_name(name));}
  assert!(validate_name(" Bộ sưu tập ").is_ok());
  assert!(validate_name(&"ế".repeat(80)).is_ok());
  invalid(validate_name(&"ế".repeat(81)));
 }
 #[test] fn list_capacity_is_bounded_for_create_and_shared_copy(){
  assert!(validate_named_list_capacity(0).is_ok());
  assert!(validate_named_list_capacity(99).is_ok());
  invalid(validate_named_list_capacity(100));
  invalid(validate_named_list_capacity(101));
 }
 #[test] fn exact_saved_reference_syntax_and_model_only_storage_route(){
  assert!(valid_selection_ref("model-1",""));
  assert!(valid_selection_ref("model-1","sku_2"));
  for (p,v) in [("",""),("model/1","sku"),("model"," "),("model","sku?"),("mô-hình","v")]{assert!(!valid_selection_ref(p,v));}
  assert!(valid_selection_ref(&"x".repeat(90),&"y".repeat(90)));
  assert!(!valid_selection_ref(&"x".repeat(91),""));
  assert!(!valid_selection_ref("model",&"y".repeat(91)));
  assert!(model_only_default(true,""));
  assert!(!model_only_default(true,"sku_2"));
  assert!(!model_only_default(false,""));
  assert!(!model_only_default(false,"sku_2"));
 }
 #[test] fn review_rating_and_required_trimmed_body_boundary(){
  for stars in [1,5]{assert!(validate_review(&review(stars,"","  Hữu ích  ")).is_ok());}
  for stars in [0,6,-1,i32::MAX]{invalid(validate_review(&review(stars,"","Hữu ích")));}
  for body in ["","  ","\n\t","Nội\0dung"]{invalid(validate_review(&review(3,"",body)));}
 }
 #[test] fn review_title_optional_and_unicode_text_length_boundary(){
  assert!(validate_review(&review(3,&"ế".repeat(140),&"ố".repeat(4000))).is_ok());
  invalid(validate_review(&review(3,&"ế".repeat(141),"body")));
  invalid(validate_review(&review(3,"",&"ố".repeat(4001))));
  invalid(validate_review(&review(3,"A\0B","body")));
  let omitted:ReviewIn=serde_json::from_value(json!({"rating":4,"body":"Sản phẩm tốt"})).unwrap();
  assert_eq!(omitted.title,"");
  assert!(validate_review(&omitted).is_ok());
  assert!(serde_json::from_value::<ReviewIn>(json!({"rating":4.5,"body":"x"})).is_err());
  assert!(serde_json::from_value::<ReviewIn>(json!({"rating":4,"body":"x","state":"published"})).is_err());
 }
 #[test] fn moderation_transition_table_and_approve_reason_ignored(){
  assert_eq!(moderation_transition(&command("approve",None)).ok(),Some(("pending","published",None)));
  assert_eq!(moderation_transition(&command("approve",Some("spam"))).ok(),Some(("pending","published",None)));
  assert_eq!(moderation_transition(&command("reject",Some("spam"))).ok(),Some(("pending","rejected",Some("spam"))));
  assert_eq!(moderation_transition(&command("hide",Some("private_information"))).ok(),Some(("published","hidden",Some("private_information"))));
  for action in ["edit","publish","unhide",""]{invalid(moderation_transition(&command(action,None)));}
 }
 #[test] fn moderation_policy_reason_required_and_negative_sentiment_not_policy(){
  for action in ["reject","hide"]{
   for reason in ["spam","off_topic","abusive","private_information"]{assert!(moderation_transition(&command(action,Some(reason))).is_ok());}
   for reason in [None,Some(""),Some("low_rating"),Some("negative_opinion"),Some("product_criticism")]{invalid(moderation_transition(&command(action,reason)));}
  }
 }
 #[test] fn public_review_page_bounds_and_continuation(){
  assert_eq!(review_window(&ReviewPage{offset:None,limit:None}).ok(),Some((0,20)));
  assert_eq!(review_window(&ReviewPage{offset:Some(1_000_000),limit:Some(100)}).ok(),Some((1_000_000,100)));
  for (offset,limit) in [(-1,20),(1_000_001,20),(0,0),(0,101)]{invalid(review_window(&ReviewPage{offset:Some(offset),limit:Some(limit)}));}
  assert_eq!(next_review_offset(0,20,21),Some(20));
  assert_eq!(next_review_offset(20,20,40),None);
  assert_eq!(next_review_offset(20,20,21),None);
  assert_eq!(next_review_offset(0,20,0),None);
 }
 #[test] fn public_review_serialization_is_shopper_safe(){
  let submitted="2026-01-01T00:00:00Z".parse::<DateTime<Utc>>().unwrap();
  let published="2026-01-02T00:00:00Z".parse::<DateTime<Utc>>().unwrap();
  let r=public_review_row(Review{id:Uuid::from_u128(1),product_id:"model".into(),rating:4,title:"Title".into(),body:"Body".into(),state:"published".into(),submitted_at:submitted,published_at:Some(published)});
  assert_eq!(r["product_id"],"model");assert_eq!(r["rating"],4);
  assert_eq!(r["body"],"Body");assert_eq!(r["verified_purchase"],true);
  assert_eq!(r["published_at"],json!(published));
  assert_eq!(r["author_display"],"Khách hàng GRIP");
  assert_eq!(r.as_object().unwrap().len(),8);
  for key in ["owner_id","order_id","submitted_at","state","actor_id","email","phone"]{assert!(r.get(key).is_none());}
 }
 #[test] fn staff_queue_default_and_valid_filter_limits(){
  assert_eq!(queue_scope(&query(json!({}))).ok(),Some(("pending".into(),100,0)));
  for state in ["pending","published","hidden","rejected"]{
   assert_eq!(queue_scope(&query(json!({"state":state,"rating":5,"product_id":"model-1","q":"ế".repeat(200),"limit":500,"offset":1_000_000}))).ok(),Some((state.into(),500,1_000_000)));
  }
 }
 #[test] fn staff_queue_rejects_invalid_filters_and_date_interval(){
  for bad_query in [json!({"state":"draft"}),json!({"rating":0}),json!({"rating":6}),json!({"product_id":"bad/id"}),json!({"q":"ế".repeat(201)}),json!({"limit":0}),json!({"limit":501}),json!({"offset":-1}),json!({"offset":1_000_001}),json!({"submitted_after":"2026-01-02T00:00:00Z","submitted_before":"2026-01-01T00:00:00Z"}),json!({"submitted_after":"2026-01-01T00:00:00Z","submitted_before":"2026-01-01T00:00:00Z"})]{invalid(queue_scope(&query(bad_query)));}
  assert!(queue_scope(&query(json!({"submitted_after":"2026-01-01T00:00:00Z","submitted_before":"2026-01-02T00:00:00Z"}))).is_ok());
  assert!(queue_scope(&query(json!({"submitted_before":"2026-01-02T00:00:00Z"}))).is_ok());
 }
}

#[cfg(test)]
mod projection_tests{
 use super::*;
 fn item(product:&str,variant:&str)->Item{Item{product_id:product.into(),variant_id:variant.into()}}
 #[test] fn default_list_keeps_exact_models_and_variants_separate_from_legacy_product_ids(){
  let l=List{id:Uuid::from_u128(1),name:"Đã lưu".into(),is_default:true,share_ref:None};
  let out=owner_list_projection(l,vec![item("model",""),item("model","red"),item("model","blue"),item("other","sku")]);
  assert_eq!(out["id"],"default");assert_eq!(out["is_default"],true);
  assert_eq!(out["items"],json!(["model","other"]));
  assert_eq!(out["selections"],json!([{"product_id":"model","variant_id":""},{"product_id":"model","variant_id":"red"},{"product_id":"model","variant_id":"blue"},{"product_id":"other","variant_id":"sku"}]));
  assert!(out["share_ref"].is_null());
 }
 #[test] fn named_list_projection_preserves_identity_and_private_empty_state(){
  let id=Uuid::from_u128(9);let l=List{id,name:"Room".into(),is_default:false,share_ref:None};
  let out=owner_list_projection(l,vec![]);
  assert_eq!(out["id"],id.to_string());assert_eq!(out["name"],"Room");assert_eq!(out["is_default"],false);
  assert_eq!(out["items"],json!([]));assert_eq!(out["selections"],json!([]));assert!(out["share_ref"].is_null());
 }
 #[test] fn recipient_projection_serializes_only_intentionally_shared_list_and_exact_selection_refs(){
  // Decoding extra fields must not forward them into the public recipient response.
  let selections:Vec<Item>=serde_json::from_value(json!([{"product_id":"model","variant_id":"red","owner_id":"not-public"},{"product_id":"model","variant_id":"blue","stock":2}])).unwrap();
  let out=public_shared_projection("Room".into(),selections);
  assert_eq!(out,json!({"name":"Room","selections":[{"product_id":"model","variant_id":"red"},{"product_id":"model","variant_id":"blue"}]}));
  for key in ["id","owner_id","share_ref","email","phone","items"]{assert!(out.get(key).is_none());}
  assert_eq!(public_shared_projection("Empty".into(),vec![]),json!({"name":"Empty","selections":[]}));
 }
 #[test] fn review_eligibility_projection_requires_purchase_and_no_existing_submission(){
  for (submitted,delivered,eligible) in [(false,false,false),(false,true,true),(true,false,false),(true,true,false)]{
   assert_eq!(review_eligibility_projection(submitted,delivered),json!({"eligible":eligible,"already_submitted":submitted}));
  }
 }
 #[test] fn public_review_summary_distinguishes_empty_aggregate_and_populated_page(){
  assert_eq!(public_review_page(vec![],0,None,"rev-empty".into(),0,20),json!({"count":0,"average":null,"revision":"rev-empty","reviews":[],"next_offset":null}));
  let time="2026-01-01T00:00:00Z".parse::<DateTime<Utc>>().unwrap();
  let r=Review{id:Uuid::from_u128(2),product_id:"model".into(),rating:4,title:"T".into(),body:"B".into(),state:"published".into(),submitted_at:time,published_at:Some(time)};
  let page=public_review_page(vec![r],4,Some(4.5),"rev-populated".into(),0,1);
  assert_eq!(page["count"],4);assert_eq!(page["average"],4.5);assert_eq!(page["reviews"].as_array().unwrap().len(),1);
  assert_eq!(page["next_offset"],1);assert_eq!(page["revision"],"rev-populated");
 }
}
