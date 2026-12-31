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
  // New publication requires one reference in a single-product block, not a
  // set. Drafts and already queued/live snapshots retain their saved shape.
  if complete&&b.kind=="product"&&(b.value.trim().is_empty()||b.value.contains(',')){return Err(bad("Khối sản phẩm cần đúng một sản phẩm. Chọn một sản phẩm hoặc dùng khối nhóm sản phẩm."));}
  if complete&&b.value.trim().is_empty(){return Err(bad("Khối nội dung còn trống."));}
  if b.kind=="media"&&(!b.value.is_empty()&&!valid_media(&b.value)||complete&&b.alt.as_deref().unwrap_or("").trim().is_empty()){return Err(bad("Ảnh cần đường dẫn tài nguyên và mô tả thay thế."));}
  if complete&&b.kind=="category"&&(b.value.len()>100||b.value.trim().is_empty()||b.value.chars().any(char::is_control)){return Err(bad("Danh mục không hợp lệ."));}
  if complete&&b.kind=="related"&&!valid_slug(&b.value){return Err(bad("Tham chiếu nội dung không hợp lệ."));}
 }
 Ok(())
}
// Match the actual distinct requested label count with the DB-approved
// count; the DB query remains the authority for membership.
fn validate_taxonomy_count(requested:usize,distinct:usize,approved:i64)->Result<()>{
 if approved!=distinct as i64||distinct!=requested{return Err(bad("Phân loại chưa được quản trị phê duyệt hoặc trùng lặp."));}Ok(())
}
async fn check_tags(tx:&mut Transaction<'_,Postgres>,d:&Doc)->Result<()> {
 let tags:HashSet<&str>=d.tags.iter().map(String::as_str).collect();
 let labels:Vec<&str>=tags.into_iter().collect();
 let count:i64=sqlx::query_scalar("SELECT count(*) FROM editorial_taxonomy WHERE label=ANY($1)").bind(&labels).fetch_one(&mut **tx).await?;
 validate_taxonomy_count(d.tags.len(),labels.len(),count)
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
// Product references are an exact set for eligibility validation, not a
// new product list or copied pricing snapshot. Preserve existing trimming.
fn product_reference_ids(d:&Doc)->Result<HashSet<&str>>{
 let ids:HashSet<&str>=d.blocks.iter().filter(|b|b.kind=="product"||b.kind=="products").flat_map(|b|b.value.split(',').map(str::trim)).collect();
 if ids.len()>100||ids.iter().any(|id|!valid_id(id)){return Err(bad("Tham chiếu sản phẩm không hợp lệ."));}
 Ok(ids)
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
 
 let ids=product_reference_ids(d)?;
 if ids.is_empty(){return Ok(());}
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
// The actual DB deadline check is still authoritative. Once it says
// unpublish is due, that action wins over any pending publish snapshot.
enum DueSnapshot<'a>{Expire,Publish(&'a Doc),NoPending}
fn due_snapshot(expired:bool,queued:Option<&Doc>)->DueSnapshot<'_>{
 if expired{DueSnapshot::Expire}else if let Some(snapshot)=queued{DueSnapshot::Publish(snapshot)}else{DueSnapshot::NoPending}
}
/// Apply due snapshots under row locks on reads/writes; deadlines always use PostgreSQL/UTC time.
pub async fn apply_due(db:&PgPool)->Result<()>{
 loop {
  let mut tx=db.begin().await?;
  let rows:Vec<Row>=sqlx::query_as("SELECT * FROM editorial_content WHERE publish_at <= now() OR unpublish_at <= now() ORDER BY id LIMIT 32 FOR UPDATE SKIP LOCKED").fetch_all(&mut *tx).await?;
  if rows.is_empty(){tx.commit().await?;break;}
  for r in rows {
   let expired:bool=sqlx::query_scalar("SELECT COALESCE($1::timestamptz<=now(),false)").bind(r.unpublish_at).fetch_one(&mut *tx).await?;
   match due_snapshot(expired,r.queued.as_ref().map(|q|&q.0)){
   DueSnapshot::Expire=>{
    sqlx::query("UPDATE editorial_content SET live=NULL,live_order_at=NULL,status='unpublished',publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,queued=NULL,featured_rank=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;
   },
   DueSnapshot::Publish(snapshot)=>{
    match check_refs(&mut tx,snapshot).await {
      Ok(())=>{sqlx::query("UPDATE editorial_content SET live=queued,live_order_at=now(),status='published',publish_at=NULL,schedule_timezone=CASE WHEN unpublish_at IS NOT NULL THEN schedule_timezone ELSE NULL END,queued=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;},
      Err(error) if error.0==axum::http::StatusCode::UNPROCESSABLE_ENTITY => {sqlx::query("UPDATE editorial_content SET queued=NULL,publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,schedule_error=$2,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).bind(error.1).execute(&mut *tx).await?;},
      Err(error)=>return Err(error)
    }
   },
   DueSnapshot::NoPending=>{}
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
// Pure state guard reused by the publication command. Content/reference
// validation and the live snapshot write remain inside the transaction.
fn publication_action_state(current:&str,op:&str)->Result<&'static str>{
 if current=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 match op{"publish"=>Ok("published"),"unpublish" if current=="published"=>Ok("unpublished"),"unpublish"=>Err(conflict("Nội dung chưa xuất bản.")),"archive"=>Ok("archived"),_=>Err(notfound())}
}
async fn action(State(a):State<App>,Path((id,op)):Path<(Uuid,String)>,Json(rev):Json<Revision>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,rev.revision).await?;
 let state=publication_action_state(&prev.status,&op)?;
 if state=="published"{check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;}
 let r:Row=sqlx::query_as("UPDATE editorial_content SET live=CASE WHEN $2='published' THEN draft ELSE NULL END,live_order_at=CASE WHEN $2='published' THEN now() ELSE NULL END,status=$2,publish_at=NULL,unpublish_at=NULL,schedule_timezone=NULL,queued=NULL,featured_rank=CASE WHEN $2='published' THEN featured_rank ELSE NULL END,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(state).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(r.into()))
}
// The timezone is presentation metadata for the scheduled absolute instant.
// Old clients without a zone remain valid; null is honestly unknown, not a guess.
fn timezone_name_shape(v:&str)->bool{!v.is_empty()&&v.len()<=100&&v.bytes().all(|b|b.is_ascii_alphanumeric()||b"/_+-".contains(&b))}
#[derive(Deserialize)]struct Schedule{revision:i64,publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,schedule_timezone:Option<String>}
fn validate_schedule_window(status:&str,s:&Schedule,now:DateTime<Utc>)->Result<()>{
 if status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 if [s.publish_at,s.unpublish_at].iter().flatten().any(|t|t<=&now)||matches!((s.publish_at,s.unpublish_at),(Some(p),Some(u)) if p>=u){return Err(bad("Thời điểm lên lịch không hợp lệ."));}
 if s.unpublish_at.is_some()&&s.publish_at.is_none()&&status!="published"{return Err(conflict("Không thể gỡ nội dung chưa xuất bản."));}
 Ok(())
}
fn requested_schedule_zone(s:&Schedule)->Result<Option<&str>>{
 let zone=if s.publish_at.is_some()||s.unpublish_at.is_some(){s.schedule_timezone.as_deref()}else{None};
 if zone.is_some_and(|zone|!timezone_name_shape(zone)){return Err(bad("Múi giờ lên lịch không hợp lệ."))}
 Ok(zone)
}
async fn schedule(State(a):State<App>,Path(id):Path<Uuid>,Json(s):Json<Schedule>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,s.revision).await?;
 validate_schedule_window(&prev.status,&s,Utc::now())?;
 if s.publish_at.is_some(){check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;}
 let zone=requested_schedule_zone(&s)?;
 if let Some(zone)=zone{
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
 fn instant(v:&str)->DateTime<Utc>{DateTime::parse_from_rfc3339(v).unwrap().with_timezone(&Utc)}
 fn scheduled(p:Option<&str>,u:Option<&str>,zone:Option<&str>)->Schedule{Schedule{revision:3,publish_at:p.map(instant),unpublish_at:u.map(instant),schedule_timezone:zone.map(str::to_owned)}}
 // CNT-TAX-001/AS-14: deterministic cardinality guard used after DB
 // membership query. No claim about taxonomy DB contents.
 #[test]fn controlled_taxonomy_count_rejects_duplicate_or_unknown_labels(){
  assert!(validate_taxonomy_count(0,0,0).is_ok());
  assert!(validate_taxonomy_count(2,2,2).is_ok());
  assert_eq!(validate_taxonomy_count(3,2,2).err().map(|e|e.1),Some("Phân loại chưa được quản trị phê duyệt hoặc trùng lặp."));
  assert_eq!(validate_taxonomy_count(2,2,1).err().map(|e|e.1),Some("Phân loại chưa được quản trị phê duyệt hoặc trùng lặp."));
 }
 // CNT-BLK-001/004, CNT-CAT-001: a single Product reference is not a Product set.
 #[test]fn single_product_cardinality_is_required_only_for_new_publication(){
  let mut d=doc();
  for value in ["product-a","  product-a  "]{
   d.blocks=vec![Block{kind:"product".into(),value:value.into(),alt:None}];
   assert!(check_doc(&d,false).is_ok());
   assert!(check_doc(&d,true).is_ok());
   assert_eq!(product_reference_ids(&d).ok().unwrap(),HashSet::from(["product-a"]));
  }
  for value in ["","   ","product-a,product-b","product-a,product-a","product-a,"," ,product-a"]{
   d.blocks=vec![Block{kind:"product".into(),value:value.into(),alt:None}];
   assert!(check_doc(&d,false).is_ok());
   assert_eq!(check_doc(&d,true).err().map(|e|e.1),Some("Khối sản phẩm cần đúng một sản phẩm. Chọn một sản phẩm hoặc dùng khối nhóm sản phẩm."));
  }
  // Plural blocks and the resolver for already queued/live snapshots keep
  // their existing trimming and distinct-reference semantics.
  d.blocks=vec![Block{kind:"products".into(),value:"product-a, product-b, product-a".into(),alt:None}];
  assert!(check_doc(&d,true).is_ok());
  assert_eq!(product_reference_ids(&d).ok().unwrap(),HashSet::from(["product-a","product-b"]));
  d.blocks[0].kind="product".into();
  assert!(check_doc(&d,true).is_err());
  assert_eq!(product_reference_ids(&d).ok().unwrap(),HashSet::from(["product-a","product-b"]));
 }
 // CNT-CAT-001/003/004: actual reference-set shape before live Catalog
 // membership check. Multiple mentions of one ID don't multiply the count.
 #[test]fn content_reference_set_trims_deduplicates_and_preserves_exact_ids(){
  let mut d=doc();assert!(product_reference_ids(&d).ok().unwrap().is_empty());
  d.blocks=[
   Block{kind:"paragraph".into(),value:"Not a structured reference".into(),alt:None},
   Block{kind:"product".into(),value:"  product-a  ".into(),alt:None},
   Block{kind:"products".into(),value:"product-b, product-a, product-b".into(),alt:None}
  ].into();
  let ids=product_reference_ids(&d).ok().unwrap();
  assert_eq!(ids,HashSet::from(["product-a","product-b"]));
  for invalid in ["product-a,","",",product-b","bad id","https://example.invalid/x"]{
   d.blocks=vec![Block{kind:"products".into(),value:invalid.into(),alt:None}];
   assert_eq!(product_reference_ids(&d).err().map(|e|e.1),Some("Tham chiếu sản phẩm không hợp lệ."));
  }
 }
 #[test]fn content_reference_cap_counts_distinct_products_not_repeated_mentions(){
  let mut d=doc();let ids=(0..100).map(|i|format!("product-{i}")).collect::<Vec<_>>().join(",");
  d.blocks=vec![Block{kind:"products".into(),value:ids.clone(),alt:None},Block{kind:"product".into(),value:"product-0".into(),alt:None}];
  assert_eq!(product_reference_ids(&d).ok().unwrap().len(),100);
  d.blocks[0].value=ids+",product-100";
  assert_eq!(product_reference_ids(&d).err().map(|e|e.1),Some("Tham chiếu sản phẩm không hợp lệ."));
 }
 // CNT-PUB-004/005/008 and EDT-003: due precedence and chosen queued
 // snapshot, after the actual SQL deadline predicate has run.
 #[test]fn expired_unpublish_takes_precedence_and_publish_uses_queued_snapshot_only(){
  let mut queued=doc();queued.title="Queued revision".into();
  let mut working=queued.clone();working.title="New unscheduled draft".into();
  assert!(matches!(due_snapshot(true,Some(&queued)),DueSnapshot::Expire));
  assert!(matches!(due_snapshot(true,None),DueSnapshot::Expire));
  assert!(matches!(due_snapshot(false,None),DueSnapshot::NoPending));
  match due_snapshot(false,Some(&queued)){
   DueSnapshot::Publish(snapshot)=>{assert!(std::ptr::eq(snapshot,&queued));assert_eq!(snapshot.title,"Queued revision");assert_ne!(snapshot.title,working.title);},
   _=>panic!("queued snapshot was not selected")
  }
 }
 // CNT-PUB-001/002/003, CNT-ARC-001: deterministic lifecycle guard only;
 // publication reference/readiness and actual live write are separate.
 #[test]fn publication_action_state_distinguishes_publish_update_unpublish_and_archive(){
  for current in ["draft","unpublished","published"]{
   assert_eq!(publication_action_state(current,"publish").ok(),Some("published"));
   assert_eq!(publication_action_state(current,"archive").ok(),Some("archived"));
  }
  assert_eq!(publication_action_state("published","unpublish").ok(),Some("unpublished"));
  for current in ["draft","unpublished"]{assert_eq!(publication_action_state(current,"unpublish").err().map(|e|e.0),Some(axum::http::StatusCode::CONFLICT));}
  for operation in ["publish","unpublish","archive"]{assert_eq!(publication_action_state("archived",operation).err().map(|e|e.1),Some("Nội dung đã lưu trữ."));}
  assert_eq!(publication_action_state("draft","delete").err().map(|e|e.0),Some(axum::http::StatusCode::NOT_FOUND));
 }
 // CNT-PUB-004/005/007: exact current-time/order/status guard using a
 // fixed clock; no scheduling, sleeping or DB clock manipulation.
 #[test]fn schedule_window_enforces_future_order_and_eligible_unpublish_state(){
  let now=instant("2026-02-01T00:00:00Z");let past="2026-01-31T23:59:59Z";let equal="2026-02-01T00:00:00Z";let first="2026-02-02T00:00:00Z";let second="2026-02-03T00:00:00Z";
  assert!(validate_schedule_window("draft",&scheduled(Some(first),Some(second),Some("UTC")),now).is_ok());
  assert!(validate_schedule_window("unpublished",&scheduled(Some(first),None,None),now).is_ok());
  assert!(validate_schedule_window("published",&scheduled(None,Some(second),None),now).is_ok());
  assert!(validate_schedule_window("draft",&scheduled(None,None,None),now).is_ok());
  for (p,u) in [(Some(past),None),(Some(equal),None),(Some(second),Some(first)),(Some(first),Some(first)),(None,Some(past))]{
   assert_eq!(validate_schedule_window("published",&scheduled(p,u,None),now).err().map(|e|e.0),Some(axum::http::StatusCode::UNPROCESSABLE_ENTITY));
  }
  for status in ["draft","unpublished"]{
   assert_eq!(validate_schedule_window(status,&scheduled(None,Some(first),None),now).err().map(|e|e.1),Some("Không thể gỡ nội dung chưa xuất bản."));
  }
  for (p,u) in [(Some(first),None),(None,None)]{
   assert_eq!(validate_schedule_window("archived",&scheduled(p,u,None),now).err().map(|e|e.1),Some("Nội dung đã lưu trữ."));
  }
 }
 #[test]fn schedule_zone_metadata_is_optional_and_cleared_for_cancellation_without_changing_instant(){
  let utc="2026-02-02T00:00:00Z";let local="2026-02-02T07:00:00+07:00";
  let a=scheduled(Some(utc),None,None);let b=scheduled(Some(local),None,Some("Asia/Ho_Chi_Minh"));
  assert_eq!(a.publish_at,b.publish_at);
  assert_eq!(requested_schedule_zone(&a).ok(),Some(None));
  assert_eq!(requested_schedule_zone(&b).ok(),Some(Some("Asia/Ho_Chi_Minh")));
  assert_eq!(requested_schedule_zone(&scheduled(None,Some(utc),Some("UTC"))).ok(),Some(Some("UTC")));
  assert_eq!(requested_schedule_zone(&scheduled(None,None,Some("invalid zone"))).ok(),Some(None));
  assert_eq!(requested_schedule_zone(&scheduled(Some(utc),None,Some("invalid zone"))).err().map(|e|e.0),Some(axum::http::StatusCode::UNPROCESSABLE_ENTITY));
  // Known-zone membership remains a DB-backed check, not certified here.
 }
 // CNT-ADM-EDT-002/006, CNT-SEO-002: field bounds count characters,
 // and only publication requires complete introductory/body content.
 #[test]fn content_field_limits_and_draft_publication_requirements_are_distinct(){
  let mut d=doc();d.title="ấ".repeat(180);d.summary="ừ".repeat(500);d.seo_title="á".repeat(180);d.seo_description="ó".repeat(500);
  assert!(check_doc(&d,true).is_ok());
  d.seo_title.push('a');assert!(check_doc(&d,false).is_err());d.seo_title.pop();
  d.seo_description.push('a');assert!(check_doc(&d,false).is_err());d.seo_description.pop();
  d.title.push('a');assert!(check_doc(&d,false).is_err());d.title.pop();
  d.summary.clear();assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.title.clear();assert!(check_doc(&d,false).is_err());
 }
 // CNT-BLK-001/004, CNT-CAT/REL: intrinsic validation only, not Catalog
 // or related public eligibility (those require the actual DB/API).
 #[test]fn block_validation_preserves_incomplete_draft_but_rejects_invalid_publication_fields(){
  let mut d=doc();d.blocks=vec![Block{kind:"related".into(),value:"Not valid slug".into(),alt:None}];
  assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.blocks[0].value="related-story".into();assert!(check_doc(&d,true).is_ok());
  d.blocks[0]=Block{kind:"category".into(),value:"room\n".into(),alt:None};
  assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.blocks[0]=Block{kind:"paragraph".into(),value:" ".into(),alt:None};
  assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.blocks[0].value="é".repeat(5000);assert!(check_doc(&d,true).is_ok());
  d.blocks[0].value.push('a');assert!(check_doc(&d,false).is_err());
  d.blocks=vec![Block{kind:"paragraph".into(),value:"body".into(),alt:None};60];assert!(check_doc(&d,true).is_ok());
  d.blocks.push(d.blocks[0].clone());assert!(check_doc(&d,false).is_err());
  d.blocks=vec![Block{kind:"script".into(),value:"plain text".into(),alt:None}];assert!(check_doc(&d,false).is_err());
 }
 #[test]fn media_reference_shape_and_alt_boundaries_do_not_allow_external_assets(){
  let id=Uuid::from_u128(200);assert!(valid_media(&format!("media:{id}")));assert!(!valid_media("media:invalid"));
  assert!(valid_media("/assets/content/photo.avif"));assert!(!valid_media("https://example.invalid/photo.webp"));assert!(!valid_media("/assets/photo.svg"));
  let mut d=doc();d.blocks=vec![Block{kind:"media".into(),value:String::new(),alt:None}];
  assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.blocks[0].value="https://example.invalid/photo.webp".into();assert!(check_doc(&d,false).is_err());
  d.blocks[0].value=format!("media:{id}");d.blocks[0].alt=Some(" ".into());assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());
  d.blocks[0].alt=Some("Ả".repeat(500));assert!(check_doc(&d,true).is_ok());
  d.blocks[0].alt.as_mut().unwrap().push('a');assert!(check_doc(&d,false).is_err());
 }
 // CNT-MED-001: exercise the real upload MIME signature/size gate using
 // only synthetic bytes. These are not decoded or actual uploaded images.
 #[test]fn upload_signature_gate_accepts_only_supported_magic_and_bounded_payload(){
  let mut png=vec![0;16];png[..8].copy_from_slice(b"\x89PNG\r\n\x1a\n");png[12..16].copy_from_slice(b"IHDR");
  assert_eq!(detect_image(&png),Some("image/png"));png[12]=0;assert_eq!(detect_image(&png),None);
  let mut jpeg=vec![0;16];jpeg[..3].copy_from_slice(b"\xff\xd8\xff");jpeg[14..].copy_from_slice(b"\xff\xd9");
  assert_eq!(detect_image(&jpeg),Some("image/jpeg"));jpeg[15]=0;assert_eq!(detect_image(&jpeg),None);
  let mut webp=vec![0;20];webp[..4].copy_from_slice(b"RIFF");webp[8..12].copy_from_slice(b"WEBP");
  assert_eq!(detect_image(&webp),Some("image/webp"));assert_eq!(detect_image(&webp[..16]),None);
  assert_eq!(detect_image(b"GIF89a synthetic bytes"),None);assert_eq!(detect_image(&vec![0;4*1024*1024+1]),None);
 }
 fn stored_row(draft:Doc,live:Option<Doc>,queued:Option<Doc>,status:&str)->Row{
  let published=live.is_some();let pending=queued.is_some();
  Row{id:Uuid::from_u128(201),draft:DbJson(draft),live:live.map(DbJson),queued:queued.map(DbJson),status:status.into(),revision:5,
   featured_rank:published.then_some(2),publish_at:pending.then(||instant("2026-02-02T00:00:00Z")),unpublish_at:None,schedule_timezone:pending.then(||"UTC".into()),
   schedule_error:None,updated_at:instant("2026-02-01T12:00:00Z"),live_order_at:published.then(||instant("2026-01-31T00:00:00Z"))}
 }
 // CNT-ADM-EDT-003, CUR-003: actual staff/public DTO projection helpers
 // preserve draft-vs-live identity; SQL query/snapshot commit is separate.
 #[test]fn content_staff_dirty_state_and_public_dto_keep_live_snapshot_metadata_separate(){
  let live=doc();let mut draft=live.clone();draft.title="Working title".into();
  let staff=Staff::from(stored_row(draft.clone(),Some(live.clone()),Some(live.clone()),"published"));
  assert!(staff.has_draft_changes);assert_eq!(staff.draft.title,"Working title");assert_eq!(staff.revision,5);assert_eq!(staff.schedule_timezone.as_deref(),Some("UTC"));
  let unchanged=Staff::from(stored_row(live.clone(),Some(live.clone()),Some(draft.clone()),"published"));
  assert!(!unchanged.has_draft_changes); // queued/working version does not replace the live comparison
  let private=Staff::from(stored_row(draft,None,None,"draft"));assert!(private.has_draft_changes);
  let public=serde_json::to_value(Public{id:staff.id,doc:live.clone(),featured_rank:staff.featured_rank}).unwrap();
  assert_eq!(public["title"],serde_json::json!(live.title));assert_eq!(public["featured_rank"],serde_json::json!(2));
  for key in ["draft","queued","revision","schedule_timezone","live_order_at","has_draft_changes"]{assert!(public.get(key).is_none());}
 }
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
