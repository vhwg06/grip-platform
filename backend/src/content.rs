//! Content SRS: draft vs public snapshot, typed refs, controlled taxonomy, scheduled publication.
use crate::common::{bad, conflict, notfound, valid_id, App, Result};
use axum::{extract::{Path, State}, routing::{get, post, put}, Json, Router};
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use sqlx::{PgPool, Postgres, Transaction, types::Json as DbJson};
use std::collections::HashSet;
use uuid::Uuid;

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
 featured_rank:Option<i32>,publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,
 schedule_error:Option<String>,updated_at:DateTime<Utc>
}
#[derive(Serialize)]
struct Staff {
 id:Uuid,#[serde(flatten)] draft:Doc,status:String,revision:i64,has_draft_changes:bool,featured_rank:Option<i32>,
 publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>,schedule_error:Option<String>,updated_at:DateTime<Utc>
}
impl From<Row> for Staff {fn from(r:Row)->Self {
 let dirty=r.live.as_ref().map(|l|&l.0)!=Some(&r.draft.0);
 Self{id:r.id,draft:r.draft.0,status:r.status,revision:r.revision,has_draft_changes:dirty,featured_rank:r.featured_rank,publish_at:r.publish_at,unpublish_at:r.unpublish_at,schedule_error:r.schedule_error,updated_at:r.updated_at}
}}
#[derive(Serialize)]
struct Public {id:Uuid,#[serde(flatten)] doc:Doc, featured_rank:Option<i32>}
fn valid_slug(v:&str)->bool{!v.is_empty()&&v.len()<=90&&v.split('-').all(|p|!p.is_empty()&&p.bytes().all(|b|b.is_ascii_lowercase()||b.is_ascii_digit()))}
fn valid_media(v:&str)->bool{v.starts_with("/assets/")&&!v.contains("..")&&!v.contains("//")&&v.bytes().all(|b|b.is_ascii_alphanumeric()||b"/_-.".contains(&b))&&[".png",".jpg",".jpeg",".webp",".avif"].iter().any(|ext|v.ends_with(ext))}
fn check_doc(d:&Doc,complete:bool)->Result<()>{
 if !valid_slug(&d.slug)||d.title.trim().is_empty()||d.title.chars().count()>180||d.summary.chars().count()>500||!["guide","article","landing"].contains(&d.kind.as_str()){return Err(bad("Loại, tiêu đề, slug hoặc giới thiệu không hợp lệ."));}
 if d.tags.len()>10||d.tags.iter().any(|t|!TAGS.contains(&t.as_str()))||d.blocks.len()>60||d.seo_title.chars().count()>180||d.seo_description.chars().count()>500 {return Err(bad("Nhãn, SEO hoặc số lượng khối không hợp lệ."));}
 if complete&&(d.summary.trim().is_empty()||d.blocks.is_empty()){return Err(bad("Cần giới thiệu và nội dung trước khi xuất bản."));}
 for b in &d.blocks{
  if !["heading","paragraph","callout","media","product","products","category","related","business"].contains(&b.kind.as_str())||b.value.chars().count()>5000||b.alt.as_ref().is_some_and(|s|s.chars().count()>500) {return Err(bad("Khối không hợp lệ."));}
  if complete&&b.value.trim().is_empty(){return Err(bad("Khối nội dung còn trống."));}
  if b.kind=="media"&&(!b.value.is_empty()&&!valid_media(&b.value)||complete&&b.alt.as_deref().unwrap_or("").trim().is_empty()){return Err(bad("Ảnh cần đường dẫn tài nguyên và mô tả thay thế."));}
  if complete&&b.kind=="category"&&!["all","bench","sofa"].contains(&b.value.as_str()){return Err(bad("Danh mục không hợp lệ."));}
  if complete&&b.kind=="related"&&!valid_slug(&b.value){return Err(bad("Tham chiếu nội dung không hợp lệ."));}
 }
 Ok(())
}
async fn check_refs(tx:&mut Transaction<'_,Postgres>,d:&Doc)->Result<()>{
 let ids:HashSet<&str>=d.blocks.iter().filter(|b|b.kind=="product"||b.kind=="products").flat_map(|b|b.value.split(',').map(str::trim)).collect();
 if ids.is_empty(){return Ok(());} if ids.len()>100||ids.iter().any(|id|!valid_id(id)){return Err(bad("Tham chiếu sản phẩm không hợp lệ."));}
 let args:Vec<&str>=ids.into_iter().collect();let count:i64=sqlx::query_scalar("SELECT count(*) FROM products WHERE status='published' AND id=ANY($1)").bind(&args).fetch_one(&mut **tx).await?;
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
    sqlx::query("UPDATE editorial_content SET live=NULL,status='unpublished',publish_at=NULL,unpublish_at=NULL,queued=NULL,featured_rank=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;
   }else if let Some(snapshot)=r.queued{
    match check_refs(&mut tx,&snapshot.0).await {
      Ok(())=>{sqlx::query("UPDATE editorial_content SET live=queued,status='published',publish_at=NULL,queued=NULL,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).execute(&mut *tx).await?;},
      Err(error) if error.0==axum::http::StatusCode::UNPROCESSABLE_ENTITY => {sqlx::query("UPDATE editorial_content SET queued=NULL,publish_at=NULL,unpublish_at=NULL,schedule_error=$2,revision=revision+1,updated_at=now() WHERE id=$1").bind(r.id).bind(error.1).execute(&mut *tx).await?;},
      Err(error)=>return Err(error)
    }
   }
  }
  tx.commit().await?;
 }
 Ok(())
}
pub fn public()->Router<App>{
 Router::new().route("/content",get(public_list)).route("/content/{slug}",get(public_one))
}
pub fn staff()->Router<App>{
 Router::new().route("/admin/content",get(staff_list).post(create))
 .route("/admin/content/{id}",get(staff_one).put(save))
 .route("/admin/content/{id}/schedule",put(schedule))
 .route("/admin/content/{id}/feature",put(feature))
 .route("/admin/content/{id}/{action}",post(action))
}
async fn public_list(State(a):State<App>)->Result<Json<Vec<Public>>>{
 apply_due(&a.db).await?;
 let rs:Vec<(Uuid,DbJson<Doc>,Option<i32>)>=sqlx::query_as("SELECT id,live,featured_rank FROM editorial_content WHERE status='published' AND (unpublish_at IS NULL OR unpublish_at>now()) ORDER BY featured_rank NULLS LAST,updated_at DESC,id").fetch_all(&a.db).await?;
 Ok(Json(rs.into_iter().map(|(id,d,featured_rank)|Public{id,doc:d.0,featured_rank}).collect()))
}
async fn public_one(State(a):State<App>,Path(slug):Path<String>)->Result<Json<Public>>{
 apply_due(&a.db).await?;
 let (id,d,featured_rank):(Uuid,DbJson<Doc>,Option<i32>)=sqlx::query_as("SELECT id,live,featured_rank FROM editorial_content WHERE status='published' AND live->>'slug'=$1 AND (unpublish_at IS NULL OR unpublish_at>now())").bind(slug).fetch_one(&a.db).await?;
 Ok(Json(Public{id,doc:d.0,featured_rank}))
}
async fn staff_list(State(a):State<App>)->Result<Json<Vec<Staff>>>{apply_due(&a.db).await?;let rs:Vec<Row>=sqlx::query_as("SELECT * FROM editorial_content ORDER BY updated_at DESC,id").fetch_all(&a.db).await?;Ok(Json(rs.into_iter().map(Staff::from).collect()))}
async fn staff_one(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Staff>>{apply_due(&a.db).await?;let r:Row=sqlx::query_as("SELECT * FROM editorial_content WHERE id=$1").bind(id).fetch_one(&a.db).await?;Ok(Json(r.into()))}
async fn create(State(a):State<App>,Json(d):Json<Doc>)->Result<Json<Staff>>{check_doc(&d,false)?;let id=Uuid::new_v4();let mut tx=a.db.begin().await?;
 let r:Row=sqlx::query_as("INSERT INTO editorial_content(id,draft,status) VALUES($1,$2,'draft') RETURNING *").bind(id).bind(DbJson(&d)).fetch_one(&mut *tx).await?;
 reserve(&mut tx,id,&d.slug).await?;tx.commit().await?;Ok(Json(r.into()))}
#[derive(Deserialize)]struct Edit {revision:i64,#[serde(flatten)] doc:Doc}
async fn save(State(a):State<App>,Path(id):Path<Uuid>,Json(e):Json<Edit>)->Result<Json<Staff>>{check_doc(&e.doc,false)?;apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let current=lock(&mut tx,id,e.revision).await?;
 if current.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}reserve(&mut tx,id,&e.doc.slug).await?;
 let r:Row=sqlx::query_as("UPDATE editorial_content SET draft=$2,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(DbJson(e.doc)).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(r.into()))}
#[derive(Deserialize)]struct Revision{revision:i64}
async fn action(State(a):State<App>,Path((id,op)):Path<(Uuid,String)>,Json(rev):Json<Revision>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,rev.revision).await?;if prev.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 let state=match op.as_str(){"publish"=>{check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;"published"},"unpublish" if prev.status=="published"=>"unpublished","unpublish"=>return Err(conflict("Nội dung chưa xuất bản.")),"archive"=>"archived",_=>return Err(notfound())};
 let r:Row=sqlx::query_as("UPDATE editorial_content SET live=CASE WHEN $2='published' THEN draft ELSE NULL END,status=$2,publish_at=NULL,unpublish_at=NULL,queued=NULL,featured_rank=CASE WHEN $2='published' THEN featured_rank ELSE NULL END,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(state).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(r.into()))
}
#[derive(Deserialize)]struct Schedule{revision:i64,publish_at:Option<DateTime<Utc>>,unpublish_at:Option<DateTime<Utc>>}
async fn schedule(State(a):State<App>,Path(id):Path<Uuid>,Json(s):Json<Schedule>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let prev=lock(&mut tx,id,s.revision).await?;
 if prev.status=="archived"{return Err(conflict("Nội dung đã lưu trữ."));}
 let now=Utc::now();if [s.publish_at,s.unpublish_at].iter().flatten().any(|t|t<=&now)||matches!((s.publish_at,s.unpublish_at),(Some(p),Some(u)) if p>=u){return Err(bad("Thời điểm lên lịch không hợp lệ."));}
 if s.unpublish_at.is_some()&&s.publish_at.is_none()&&prev.status!="published"{return Err(conflict("Không thể gỡ nội dung chưa xuất bản."));}
 if s.publish_at.is_some(){check_doc(&prev.draft.0,true)?;check_refs(&mut tx,&prev.draft.0).await?;}
 let r:Row=sqlx::query_as("UPDATE editorial_content SET publish_at=$2,unpublish_at=$3,queued=CASE WHEN $2::timestamptz IS NOT NULL THEN draft ELSE NULL END,schedule_error=NULL,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(s.publish_at).bind(s.unpublish_at).fetch_one(&mut *tx).await?;tx.commit().await?;Ok(Json(r.into()))
}
#[derive(Deserialize)]struct Placement{revision:i64,featured_rank:Option<i32>}
async fn feature(State(a):State<App>,Path(id):Path<Uuid>,Json(p):Json<Placement>)->Result<Json<Staff>>{
 apply_due(&a.db).await?;let mut tx=a.db.begin().await?;let r=lock(&mut tx,id,p.revision).await?;
 if p.featured_rank.is_some_and(|n|!(0..=10000).contains(&n))||p.featured_rank.is_some()&&r.status!="published"{return Err(bad("Chỉ xếp thứ tự nội dung đang xuất bản."));}
 let row:Row=sqlx::query_as("UPDATE editorial_content SET featured_rank=$2,revision=revision+1,updated_at=now() WHERE id=$1 RETURNING *").bind(id).bind(p.featured_rank).fetch_one(&mut *tx).await?;tx.commit().await?;Ok(Json(row.into()))
}
#[cfg(test)]
mod tests {use super::*;
 fn doc()->Doc{Doc{kind:"article".into(),title:"Nội dung".into(),slug:"noi-dung".into(),summary:"Tóm tắt".into(),tags:vec![TAGS[0].into()],blocks:vec![Block{kind:"paragraph".into(),value:"Nội dung mẫu".into(),alt:None}],seo_title:String::new(),seo_description:String::new()}}
 #[test]fn complete_document(){assert!(check_doc(&doc(),true).is_ok());}
 #[test]fn incomplete_draft_is_not_publishable(){let mut d=doc();d.blocks.clear();assert!(check_doc(&d,false).is_ok());assert!(check_doc(&d,true).is_err());}
 #[test]fn controlled_taxonomy(){let mut d=doc();d.tags.push("uncontrolled".into());assert!(check_doc(&d,true).is_err());}
 #[test]fn informative_media_requires_alt(){let mut d=doc();d.blocks=vec![Block{kind:"media".into(),value:"/assets/content/photo.webp".into(),alt:None}];assert!(check_doc(&d,true).is_err());d.blocks[0].alt=Some("Phòng khách".into());assert!(check_doc(&d,true).is_ok());}
 #[test]fn validate_slug_and_asset_path(){assert!(valid_slug("abc-1"));assert!(!valid_slug("x--2"));assert!(!valid_media("/assets/../private.png"));assert!(!valid_media("//cdn/image.png"));}
}
