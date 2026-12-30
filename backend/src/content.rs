//! Content SRS: draft vs public snapshot, typed refs, controlled taxonomy, scheduled publication.
use crate::common::{bad, conflict, notfound, valid_id, App, Result};
use axum::{body::Bytes,extract::{DefaultBodyLimit, Path, State}, http::{header,HeaderMap}, response::{IntoResponse,Response},routing::{get, post, put}, Json, Router};
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use sqlx::{PgPool, Postgres, Transaction, types::Json as DbJson};
use std::collections::HashSet;
use uuid::Uuid;

#[cfg(test)]
const TAGS: &[&str] = &["Phòng khách","Phòng ngủ","Phòng bếp","Góc làm việc","Không gian nhỏ","Sắp xếp & lưu trữ","Làm việc tại nhà"];
#[derive(Clone, Debug, PartialEq, Deserialize, Serialize)]
pub struct Block { kind: String, value:String, #[serde(default,skip_serializing_if="Option::is_none")] alt:Option<String> }
#[derive(Clone, Debug, PartialEq, Deserialize, Serialize)]
pub struct Doc {
 pub slug:String,pub title:String, pub summary:String,pub kind:String,
 #[serde(default)] pub tags:Vec<String>, #[serde(default)] pub blocks:Vec<Block>,
 #[serde(default)] pub seo_title:String, #[serde(default)] pub seo_description:String,
}
#[derive(sqlx::FromRow)]
struct Row {
 id:Uuid,draft:DbJson<Doc>,live:Option<DbJson<Doc>>,queued:Option<DbJson<Doc>>,status:String,revision:i64,
 featured_rank:Option<i32>,publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,schedule_timezone:Option<String>,
 schedule_error:Option<String>,updated_at:DateTime<Utc>,live_order_at:Option<DateTime<Utc>>
}
#[derive(Serialize)]
struct Staff {
 id:Uuid,#[serde(flatten)] draft:Doc,status:String,revision:i64,has_draft_changes:bool,featured_rank:Option<i32>,
 publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,schedule_timezone:Option<String>,schedule_error:Option<String>,updated_at:DateTime<Utc>,live_order_at:Option<DateTime<Utc>>
}
impl From<Row> for Staff {fn from(r:Row)->Self {
 let dirty=r.live.as_ref().map(|l|&l.0)!=Some(&r.draft.0);
 Self{id:r.id,draft:r.draft.0,status:r.status,revision:r.revision,has_draft_changes:dirty,featured_rank:r.featured_rank,publish_at:r.publish_at,unpublish_at:r.unpublish_at,schedule_timezone:r.schedule_timezone,schedule_error:r.schedule_error,updated_at:r.updated_at,live_order_at:r.live_order_at}
}}
#[derive(Serialize)]
struct Public {id:Uuid,#[serde(flatten)] doc:Doc, featured_rank:Option<i32>}
fn valid_slug(v:&str)->bool{!v.is_empty()&&v.len()<=90&&v.split('-').all(|p|!p.is_empty()&&p.bytes().all(|b|b.is_ascii_lowercase()||b.is_ascii_digit()))}
fn valid_media(v:&str)->bool{if let Some(id)=v.strip_prefix("media:"){return Uuid::parse_str(id).is_ok();}v.starts_with("/assets/")&&!v.contains("..")&&!v.contains("//")&&v.bytes().all(|b|b.is_ascii_alphanumeric()||b"/_-.".contains(&b))&&[".png",".jpg",".jpeg",".webp",".avif"].iter().any(|ext|v.ends_with(ext))}
fn check_doc(d:&Doc,complete:bool)->Result<()>{
 if !valid_slug(&d.slug)||d.title.trim().is_empty()||d.title.chars().count()>180||d.summary.chars().count()>500||!["guide","article","landing"].contains(&d.kind.as_str()){return Err(bad("Loại, tiêu đề, slug hoặc giới thiệu không hợp lệ."));}
 if d.tags.len()>10||d.tags.iter().any(|t|t.trim()!=t || t.is_empty() || t.chars().count()>80)||d.blocks.len()>60||d.seo_title.chars().count()>180||d.seo_description.chars().count()>500 {return Err(bad("Nhãn, SEO hoặc số lượng khối không hợp lệ."));}
 if complete&&(d.summary.trim().is_empty()||d.blocks.is_empty()){return Err(bad("Cần giới thiệu và nội dung trước khi xuất bản."));}
 for b in &d.blocks{
  if !["heading","paragraph","callout","media","product","products","category","related","business"].contains(&b.kind.as_str())||b.value.chars().count()>5000||b.alt.as_ref().is_some_and(|s|s.chars().count()>500) {return Err(bad("Khối không hợp lệ."));}
  if complete&&b.value.trim().is_empty(){return Err(bad("Khối nội dung còn trống."));}
  if b.kind=="media"&&(!b.value.is_empty()&&!valid_media(&b.value)||complete&&b.alt.as_deref().unwrap_or("").trim().is_empty()){return Err(bad("Ảnh cần đường dẫn tài nguyên và mô tả thay thế."));}
  if complete&&b.kind=="category"&&(b.value.len()>100||b.value.trim().is_empty()||b.value.chars().any(char::is_control)){return Err(bad("Danh mục không hợp lệ."));}
  if complete&&b.kind=="related"&&!valid_slug(&b.value){return Err(bad("Tham chiếu nội dung không hợp lệ."));}
 }
 Ok(())
}
async fn check_tags(tx:&mut Transaction<'_,Postgres>,d:&Doc)->Result<()> {
 let tags:HashSet<&str>=d.tags.iter().map(String::as_str).collect();
 let labels:Vec<&str>=tags.into_iter().collect();
 let count:i64=sqlx::query_scalar("SELECT count(*) FROM editorial_taxonomy WHERE label=ANY($1)").bind(&labels).fetch_one(&mut **tx).await?;
 if count!=labels.len() as i64||labels.len()!=d.tags.len(){return Err(bad("Phân loại chưa được quản trị phê duyệt hoặc trùng lặp."));}Ok(())
}
// Keep the storefront's canonical browse route keys while resolving real Catalog identities.
fn category_label(key:&str)->&str{match key{"bench"=>"Ghế băng","sofa"=>"Ghế sofa",other=>other}}
fn category_key(label:&str)->&str{match label{"Ghế băng"=>"bench","Ghế sofa"=>"sofa",other=>other}}
#[derive(Serialize)]struct CategoryOption{key:String,label:String}
async fn category_options(State(a):State<App>)->Result<Json<Vec<CategoryOption>>>{
 let mut db=a.db.acquire().await?;
 let names=crate::catalog_public::current_category_names(&mut db,true).await?;
 Ok(Json(names.into_iter().filter(|n|n!="all"&&category_label(category_key(n))==n)
  .map(|label|CategoryOption{key:category_key(&label).to_owned(),label}).collect()))
}
async fn check_refs(tx:&mut Transaction<'_,Postgres>,d:&Doc)->Result<()>{
 check_tags(tx,d).await?;
 for b in d.blocks.iter().filter(|b|b.kind=="media"){
   if let Some(id)=b.value.strip_prefix("media:"){
    let id=Uuid::parse_str(id).map_err(|_|bad("Tài nguyên hình ảnh không hợp lệ."))?;
    let present:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM editorial_media WHERE id=$1)").bind(id).fetch_one(&mut **tx).await?;
    if !present{return Err(bad("Không tìm thấy tài nguyên hình ảnh."));}
   }
 }
 if d.blocks.iter().any(|b|b.kind=="category"&&b.value!="all"){
   let names=crate::catalog_public::current_category_names(&mut **tx,true).await?;
   for b in d.blocks.iter().filter(|b|b.kind=="category"&&b.value!="all"){
    if !names.iter().any(|n|n==category_label(&b.value)){return Err(bad("Danh mục tham chiếu không còn khả dụng."));}
   }
 }
 for b in d.blocks.iter().filter(|b|b.kind=="related"){
   let linked:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM editorial_content WHERE status='published' AND (id::text=$1 OR live->>'slug'=$1) AND id IS DISTINCT FROM (SELECT content_id FROM editorial_slugs WHERE slug=$2) AND (unpublish_at IS NULL OR unpublish_at>now()))").bind(&b.value).bind(&d.slug).fetch_one(&mut **tx).await?;
   if !linked{return Err(bad("Nội dung liên quan không còn được xuất bản hoặc trỏ về chính nội dung này."));}
 }
 
 let ids:HashSet<&str>=d.blocks.iter().filter(|b|b.kind=="product"||b.kind=="products").flat_map(|b|b.value.split(',').map(str::trim)).collect();
 if ids.is_empty(){return Ok(());} if ids.len()>100||ids.iter().any(|id|!valid_id(id)){return Err(bad("Tham chiếu sản phẩm không hợp lệ."));}
 let args:Vec<&str>=ids.into_iter().collect();let count:i64=sqlx::query_scalar("SELECT count(*) FROM products p JOIN catalog_public_ready_variants dv ON (dv.product_id,dv.variant_id)=(p.id,p.default_variant_id) AND dv.active AND dv.price_vnd>0 WHERE p.status='published' AND p.id=ANY($1)").bind(&args).fetch_one(&mut **tx).await?;
 if count!=args.len() as i64{return Err(bad("Sản phẩm tham chiếu không còn khả dụng."));} Ok(())
}
async fn reserve(tx:&mut Transaction<'_,Postgres>,id:Uuid,slug:&str)->Result<()>{
 let used:Option<Uuid>=sqlx::query_scalar("INSERT INTO editorial_slugs(slug,content_id) VALUES($1,$2) ON CONFLICT(slug) DO UPDATE SET slug=EXCLUDED.slug WHERE editorial_slugs.content_id=EXCLUDED.content_id RETURNING content_id").bind(slug).bind(id).fetch_optional(&mut **tx).await?;
 if used.is_none(){return Err(conflict("Slug đã thuộc về nội dung khác."));}Ok(())
}
async fn lock(tx:&mut Transaction<'_,Postgres>,id:Uuid,revision:i64)->Result<Row>{
 let r:Row=sqlx::query_as("SELECT * FROM editorial_content WHERE id=$1 FOR UPDATE").bind(id).fetch_one(&mut **tx).await?;
 if r.revision!=revision{return Err(conflict("Nội dung đã thay đổi. Tải lại trước khi lưu."));}Ok(r)
}
/// Apply due snapshots under row locks on reads/writes; deadlines always use PostgreSQL/UTC time.
pub async fn apply_due(db:&PgPool)->Result<()>{
 loop {
  let mut tx=db.begin().await?;
  let rows:Vec<Row>=sqlx::query_as("SELECT * FROM editorial_content WHERE publish_at <= now() OR unpublish_at <= now() ORDER BY id LIMIT 32 FOR UPDATE SKIP LOCKED").fetch_all(&mut *tx).await?;
  if rows.is_empty(){tx.commit().await?;break;}
  for r in rows {
   let expired:bool=sqlx::query_scalar("SELECT COALESCE($1::timestamptz<=now(),false)").bind(r.unpublish_at).fetch_one(&mut *tx).await?;
   if expired{
    sqlx::query("UPDATE editorial_content SET live=NULL,live_order_at=NULL,status='unpublished',publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,queued=NULL,featured_rank=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;
   }else if let Some(snapshot)=r.queued{
    match check_refs(&mut tx,&snapshot.0).await {
      Ok(())=>{sqlx::query("UPDATE editorial_content SET live=queued,live_order_at=now(),status='published',publish_at=NULL,schedule_timezone=CASE WHEN unpublish_at IS NOT NULL THEN schedule_timezone ELSE NULL END,queued=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;},
      Err(error) if error.0==axum::http::StatusCode::UNPROCESSABLE_ENTITY => {sqlx::query("UPDATE editorial_content SET queued=NULL,publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,schedule_error=$2,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).bind(error.1).execute(&mut *tx).await?;},
      Err(error)=>return Err(error)
    }
   }
  }
  tx.commit().await?;
 }
 Ok(())
}
pub fn public()->Router<App>{
 Router::new().route("/content-categories",get(category_options)).route("/content-media/{id}",get(public_media)).route("/content-taxonomy",get(taxonomy_list)).route("/content",get(public_list)).route("/content/{slug}",get(public_one))
}
pub fn staff()->Router<App>{
 Router::new().route("/admin/editorial-media",post(upload_media).layer(DefaultBodyLimit::max(4*1024*1024))).route("/admin/editorial-media/{id}",get(staff_media)).route("/admin/content/taxonomy",get(taxonomy_list).post(taxonomy_create)).route("/admin/content",get(staff_list).post(create))
 .route("/admin/content/{id}",get(staff_one).put(save))
 .route("/admin/content/{id}/schedule",put(schedule))
 .route("/admin/content/{id}/feature",put(feature))
 .route("/admin/content/{id}/{action}",post(action))
}
#[derive(Serialize)]struct MediaRef {value:String}
fn detect_image(bytes:&[u8])->Option<&'static str>{
 if bytes.len()<16||bytes.len()>4*1024*1024{return None;}
 if bytes.starts_with(b"\x89PNG\r\n\x1a\n") && bytes.get(12..16)==Some(b"IHDR"){Some("image/png")}
 else if bytes.starts_with(b"\xff\xd8\xff")&&bytes.ends_with(b"\xff\xd9"){Some("image/jpeg")}
 else if bytes.get(..4)==Some(b"RIFF")&&bytes.get(8..12)==Some(b"WEBP")&&bytes.len()>=20{Some("image/webp")}else{None}
}
async fn upload_media(State(a):State<App>,headers:HeaderMap,body:Bytes)->Result<Json<MediaRef>>{
 let mime=detect_image(&body).ok_or_else(||bad("Chỉ chấp nhận ảnh PNG, JPEG hoặc WebP tối đa 4 MiB."))?;
 if headers.get(header::CONTENT_TYPE).and_then(|h|h.to_str().ok())!=Some(mime){return Err(bad("Loại ảnh không khớp nội dung."))}
 let id=Uuid::new_v4();sqlx::query("INSERT INTO editorial_media(id,mime,bytes) VALUES($1,$2,$3)").bind(id).bind(mime).bind(body.to_vec()).execute(&a.db).await?;
 Ok(Json(MediaRef{value:format!("media:{id}")}))
}
fn render_media((mime,body):(String,Vec<u8>))->Response{
 ([(header::CONTENT_TYPE,mime.as_str()),(header::X_CONTENT_TYPE_OPTIONS,"nosniff"),(header::CONTENT_SECURITY_POLICY,"default-src 'none'; sandbox")],body).into_response()
}
async fn staff_media(State(a):State<App>,Path(id):Path<Uuid>)->Result<Response>{
 let data=sqlx::query_as("SELECT mime,bytes FROM editorial_media WHERE id=$1").bind(id).fetch_one(&a.db).await?;Ok(render_media(data))
}
async fn public_media(State(a):State<App>,Path(id):Path<Uuid>)->Result<Response>{
 apply_due(&a.db).await?;
 let data=sqlx::query_as("SELECT mime,bytes FROM editorial_media m WHERE id=$1 AND EXISTS(SELECT 1 FROM editorial_content c CROSS JOIN LATERAL jsonb_array_elements(c.live->'blocks') b WHERE c.status='published' AND (c.unpublish_at IS NULL OR c.unpublish_at>now()) AND b->>'kind'='media' AND b->>'value'=$2)").bind(id).bind(format!("media:{id}")).fetch_one(&a.db).await?;
 Ok(render_media(data))
}
async fn taxonomy_list(State(a):State<App>)->Result<Json<Vec<String>>>{
 let labels=sqlx::query_scalar("SELECT label FROM editorial_taxonomy ORDER BY created_at,label").fetch_all(&a.db).await?;
 Ok(Json(labels))
}
#[derive(Deserialize)]struct NewTag {label:String}
async fn taxonomy_create(State(a):State<App>,Json(t):Json<NewTag>)->Result<Json<Vec<String>>>{
 let label=t.label.trim();
 if label.is_empty()||label.chars().count()>80||label.chars().any(char::is_control){return Err(bad("Nhãn phân loại từ 1 đến 80 ký tự."));}
 let created=sqlx::query("INSERT INTO editorial_taxonomy(label) VALUES($1) ON CONFLICT DO NOTHING").bind(label).execute(&a.db).await?;
 if created.rows_affected()==0{return Err(conflict("Nhãn này đã tồn tại."));}
 taxonomy_list(State(a)).await
}
async fn public_list(State(a):State<App>)->Result<Json<Vec<Public>>>{
 apply_due(&a.db).await?;
 let rs:Vec<(Uuid,DbJson<Doc>,Option<i32>)>=sqlx::query_as("SELECT id,live,featured_rank FROM editorial_content WHERE status='published' AND (unpublish_at IS NULL OR unpublish_at>now()) ORDER BY featured_rank NULLS LAST,live_order_at DESC NULLS LAST,id").fetch_all(&a.db).await?;
 Ok(Json(rs.into_iter().map(|(id,d,featured_rank)|Public{id,doc:d.0,featured_rank}).collect()))
}
async fn public_one(State(a):State<App>,Path(slug):Path<String>)->Result<Json<Public>>{
 apply_due(&a.db).await?;
 let (id,d,featured_rank):(Uuid,DbJson<Doc>,Option<i32>)=sqlx::query_as("SELECT id,live,featured_rank FROM editorial_content WHERE status='published' AND live->>'slug'=$1 AND (unpublish_at IS NULL OR unpublish_at>now())").bind(slug).fetch_one(&a.db).await?;
 Ok(Json(Public{id,doc:d.0,featured_rank}))
}
async fn staff_list(State(a):State<App>)->Result<Json<Vec<Staff>>>{apply_due(&a.db).await?;let rs:Vec<Row>=sqlx::query_as("SELECT * FROM editorial_content ORDER BY updated_at DESC,id").fetch_all(&a.db).await?;Ok(Json(rs.into_iter().map(Staff::from).collect()))}
async fn staff_one(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Staff>>{apply_due(&a.db).await?;let r:Row=sqlx::query_as("SELECT * FROM editorial_content WHERE id=$1").bind(id).fetch_one(&a.db).await?;Ok(Json(r.into()))}
async fn create(State(a):State<App>,Json(d):Json<Doc>)->Result<Json<Staff>>{check_doc(&d,false)?;let id=Uuid::new_v4();let mut tx=a.db.begin().await?;check_tags(&mut tx,&d).await?;
 let r:Row=sqlx::query_as("INSERT INTO editorial_content(id,draft,status) VALUES($1,$2,'draft') RETURNING *").bind(id).bind(DbJson(&d)).fetch_one(&mut *tx).await?;
 reserve(&mut tx,id,&d.slug).await?;tx.commit().await?;Ok(Json(r.into()))}
#[derive(Deserialize)]struct Edit {revision:i64,#[serde(flatten)] doc:Doc}
async fn save(State(a):State<App>,Path(id):Path<Uuid>,Json(e):Json<Edit>)->Result<Json<Staff>>{check_doc(&e.doc,false)?;apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let current=lock(&mut tx,id,e.revision).await?;check_tags(&mut tx,&e.doc).await?;
 if current.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}reserve(&mut tx,id,&e.doc.slug).await?;
 let r:Row=sqlx::query_as("UPDATE editorial_content SET draft=$2,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(DbJson(e.doc)).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(r.into()))}
#[derive(Deserialize)]struct Revision{revision:i64}
async fn action(State(a):State<App>,Path((id,op)):Path<(Uuid,String)>,Json(rev):Json<Revision>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,rev.revision).await?;if prev.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 let state=match op.as_str(){"publish"=>{check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;"published"},"unpublish" if prev.status=="published"=>"unpublished","unpublish"=>return Err(conflict("Nội dung chưa xuất bản.")),"archive"=>"archived",_=>return Err(notfound())};
 let r:Row=sqlx::query_as("UPDATE editorial_content SET live=CASE WHEN $2='published' THEN draft ELSE NULL END,live_order_at=CASE WHEN $2='published' THEN now() ELSE NULL END,status=$2,publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,queued=NULL,featured_rank=CASE WHEN $2='published' THEN featured_rank ELSE NULL END,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(state).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(r.into()))
}
// The timezone is presentation metadata for the scheduled absolute instant.
// Old clients without a zone remain valid; null is honestly unknown, not a guess.
fn timezone_name_shape(v:&str)->bool{!v.is_empty()&&v.len()<=100&&v.bytes().all(|b|b.is_ascii_alphanumeric()||b"/_+-".contains(&b))}
#[derive(Deserialize)]struct Schedule{revision:i64,publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,schedule_timezone:Option<String>}
async fn schedule(State(a):State<App>,Path(id):Path<Uuid>,Json(s):Json<Schedule>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,s.revision).await?;
 if prev.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 let now=Utc::now();if [s.publish_at,s.unpublish_at].iter().flatten().any(|t|t<=&now)||matches!((s.publish_at,s.unpublish_at),(Some(p),Some(u)) if p>=u){return Err(bad("Thời điểm lên lịch không hợp lệ."));}
 if s.unpublish_at.is_some()&&s.publish_at.is_none()&&prev.status!="published"{return Err(conflict("Không thể gỡ nội dung chưa xuất bản."));}
 if s.publish_at.is_some(){check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;}
 let zone=if s.publish_at.is_some()||s.unpublish_at.is_some(){s.schedule_timezone.as_deref()}else{None};
 if let Some(zone)=zone{
  if !timezone_name_shape(zone){return Err(bad("Múi giờ lên lịch không hợp lệ."))}
  let known:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM pg_timezone_names WHERE name=$1)").bind(zone).fetch_one(&mut *tx).await?;
  if !known{return Err(bad("Múi giờ lên lịch không hợp lệ."))}
 }
 let r:Row=sqlx::query_as("UPDATE editorial_content SET publish_at=$2,unpublish_at=$3,schedule_timezone=$4,queued=CASE WHEN $2::timestamptz IS NOT NULL THEN draft ELSE NULL END,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(s.publish_at).bind(s.unpublish_at).bind(zone).fetch_one(&mut *tx).await?;tx.commit().await?;Ok(Json(r.into()))
}
#[derive(Deserialize)]struct Placement{revision:i64,featured_rank:Option<i32>}
async fn feature(State(a):State<App>,Path(id):Path<Uuid>,Json(p):Json<Placement>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let r=lock(&mut tx,id,p.revision).await?;
 if p.featured_rank.is_some_and(|n|!(0..=10000).contains(&n))||p.featured_rank.is_some()&&r.status!="published"{return Err(bad("Chỉ xếp thứ tự nội dung đang xuất bản."));}
 let row:Row=sqlx::query_as("UPDATE editorial_content SET featured_rank=$2,live_order_at=CASE WHEN status='published' THEN now() ELSE NULL END,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(p.featured_rank).fetch_one(&mut *tx).await?;tx.commit().await?;Ok(Json(row.into()))
}
#[cfg(test)]
mod tests {use super::*;
 fn doc()->Doc{Doc{kind:"article".into(),title:"Nội dung".into(),slug:"noi-dung".into(),summary:"Tóm tắt".into(),tags:vec![TAGS[0].into()],blocks:vec![Block{kind:"paragraph".into(),value:"Nội dung mẫu".into(),alt:None}],seo_title:String::new(),seo_description:String::new()}}
 #[test]fn schedule_timezone_is_additive_and_requires_a_valid_name_shape(){
  for name in ["UTC","Asia/Ho_Chi_Minh","America/Los_Angeles","Etc/GMT+7"]{assert!(timezone_name_shape(name));}
  for name in ["","Asia/Ho Chi Minh"," UTC","Asia/??","Asia/Ho_Chi_Minh\n"]{assert!(!timezone_name_shape(name));}
  assert!(!timezone_name_shape(&"a".repeat(101)));
  let old:Schedule=serde_json::from_value(serde_json::json!({"revision":1,"publish_at":"2026-02-01T00:00:00Z"})).unwrap();
  let next:Schedule=serde_json::from_value(serde_json::json!({"revision":1,"publish_at":"2026-02-01T00:00:00Z","schedule_timezone":"Asia/Ho_Chi_Minh"})).unwrap();
  assert!(old.schedule_timezone.is_none());assert_eq!(next.schedule_timezone.as_deref(),Some("Asia/Ho_Chi_Minh"));assert_eq!(old.publish_at,next.publish_at);
 }
 #[test]fn complete_document(){assert!(check_doc(&doc(),true).is_ok());}
 #[test]fn incomplete_draft_is_not_publishable(){let mut d=doc();d.blocks.clear();assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());}
 #[test]fn controlled_taxonomy(){let mut d=doc();d.tags.push(" ".into());assert!(check_doc(&d,true).is_err());}
 #[test]fn informative_media_requires_alt(){let mut d=doc();d.blocks=vec![Block{kind:"media".into(),value:"/assets/content/photo.webp".into(),alt:None}];assert!(check_doc(&d,true).is_err());d.blocks[0].alt=Some("Phòng khách".into());assert!(check_doc(&d,true).is_ok());}
 #[test]fn validate_slug_and_asset_path(){assert!(valid_slug("abc-1"));assert!(!valid_slug("x--2"));assert!(!valid_media("/assets/../private.png"));assert!(!valid_media("//cdn/image.png"));}
}

#[cfg(test)]
mod category_reference_tests{use super::*;
 #[test]fn route_key_matches_catalog_label_and_legacy_input(){
  for(name,key) in [("Ghế băng","bench"),("Ghế sofa","sofa"),("Bàn làm việc","Bàn làm việc")]{assert_eq!(category_key(name),key);assert_eq!(category_label(key),name);assert_eq!(category_label(name),name);}
 }
}
