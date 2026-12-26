//! A proposal/quotation is commercial intent only. Stock and final pricing stay in Checkout.
use crate::{common::*,membership};
use axum::{Extension,Json,Router,extract::{Path,Query,State},routing::{get,post},http::StatusCode};
use serde::{Deserialize,Serialize};
use serde_json::{json,Value};
use sqlx::{Postgres,Transaction};
use uuid::Uuid;
use chrono::{Utc,DateTime};
type Tx<'a>=Transaction<'a,Postgres>;
#[derive(Deserialize)]struct Intake{business_id:Uuid,request_type:String,summary:String,requirements:String,#[serde(default)]budget_note:String,#[serde(default)]preferred_contact:String}
#[derive(Deserialize)]struct Filter{business_id:Uuid}
#[derive(Deserialize)]struct ConsultationIn{channel:String,notes:String,outcome:String,scheduled_at:Option<DateTime<Utc>>}
#[derive(Deserialize,Serialize)]struct Item{product_id:String,variant_id:String,quantity:i32}
#[derive(Deserialize)]struct ProposalIn{summary:String,items:Vec<Item>,#[serde(default)]notes:String,#[serde(default)]draft:bool}
#[derive(Deserialize)]struct Issue{proposal_id:Uuid,valid_until:Option<DateTime<Utc>>,#[serde(default)]draft:bool}
#[derive(Deserialize)]struct Revision{note:String}
#[derive(Deserialize)]struct Decision{quotation_id:Uuid}
fn request_valid(d:&Intake)->bool{matches!(d.request_type.as_str(),"planning_help"|"order_assistance")&&text_in(&d.summary,2,200)&&text_in(&d.requirements,2,6000)&&text_in(&d.budget_note,0,300)&&text_in(&d.preferred_contact,0,200)}
async fn context(tx:&mut Tx<'_>,actor:Uuid,id:Uuid)->Result<Uuid>{let org:Uuid=sqlx::query_scalar("SELECT business_id FROM business_requests WHERE id=$1").bind(id).fetch_one(&mut **tx).await?;membership::checkout_context(tx,actor,org).await?;Ok(org)}
async fn locked(tx:&mut Tx<'_>,id:Uuid)->Result<(String,Uuid)>{Ok(sqlx::query_as("SELECT status,business_id FROM business_requests WHERE id=$1 FOR UPDATE").bind(id).fetch_one(&mut **tx).await?)}
async fn change(tx:&mut Tx<'_>,id:Uuid,status:&str)->Result<()>{sqlx::query("UPDATE business_requests SET status=$2,updated_at=now() WHERE id=$1").bind(id).bind(status).execute(&mut **tx).await?;Ok(())}
async fn detail(tx:&mut Tx<'_>,id:Uuid,staff:bool)->Result<Value>{
 let req:Value=sqlx::query_scalar("SELECT to_jsonb(r)||CASE WHEN $2 THEN jsonb_build_object('business_name',b.name,'acting_display_name',a.display_name) ELSE '{}'::jsonb END FROM business_requests r JOIN businesses b ON b.id=r.business_id JOIN accounts a ON a.id=r.owner_id WHERE r.id=$1").bind(id).bind(staff).fetch_one(&mut **tx).await?;
 let c:Vec<Value>=sqlx::query_scalar("SELECT CASE WHEN $2 THEN to_jsonb(c) ELSE to_jsonb(c)-'notes'-'operator_ref' END FROM consultations c WHERE request_id=$1 ORDER BY created_at").bind(id).bind(staff).fetch_all(&mut **tx).await?;
 let p:Vec<Value>=sqlx::query_scalar("SELECT CASE WHEN $2 THEN to_jsonb(p) ELSE to_jsonb(p)-'notes' END FROM proposals p WHERE request_id=$1 AND ($2 OR shared_at IS NOT NULL) ORDER BY version").bind(id).bind(staff).fetch_all(&mut **tx).await?;
 let q:Vec<Value>=sqlx::query_scalar("SELECT to_jsonb(q)||jsonb_build_object('status',CASE WHEN status='issued' AND valid_until<=now() THEN 'expired' ELSE status END) FROM quotations q WHERE request_id=$1 AND ($2 OR issued_at IS NOT NULL) ORDER BY created_at").bind(id).bind(staff).fetch_all(&mut **tx).await?;
 let revisions:Vec<Value>=sqlx::query_scalar("SELECT to_jsonb(r) FROM proposal_revisions r WHERE request_id=$1 ORDER BY created_at").bind(id).fetch_all(&mut **tx).await?;
 let handoff:Option<Value>=sqlx::query_scalar("SELECT to_jsonb(h) FROM purchase_handoffs h WHERE request_id=$1").bind(id).fetch_optional(&mut **tx).await?;
 Ok(json!({"request":req,"consultations":c,"proposals":p,"quotations":q,"revisions":revisions,"handoff":handoff}))
}
async fn start(State(a):State<App>,Extension(s):Extension<Session>,Json(d):Json<Intake>)->Result<(StatusCode,Json<Value>)>{
 let actor=require_member(&s)?;if !request_valid(&d){return Err(bad("Vui lòng kiểm tra nhu cầu và loại yêu cầu."))}let mut tx=a.db.begin().await?;membership::checkout_context(&mut tx,actor,d.business_id).await?;
 let req=sqlx::query_scalar("INSERT INTO business_requests(id,business_id,owner_id,request_type,summary,requirements,budget_note,preferred_contact,status) VALUES($1,$2,$3,$4,$5,$6,$7,$8,'submitted') RETURNING to_jsonb(business_requests)")
 .bind(Uuid::new_v4()).bind(d.business_id).bind(actor).bind(d.request_type).bind(d.summary.trim()).bind(d.requirements.trim()).bind(d.budget_note.trim()).bind(d.preferred_contact.trim()).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok((StatusCode::CREATED,Json(req)))
}
async fn list(State(a):State<App>,Extension(s):Extension<Session>,Query(f):Query<Filter>)->Result<Json<Vec<Value>>>{let mut tx=a.db.begin().await?;membership::checkout_context(&mut tx,require_member(&s)?,f.business_id).await?;
 let r=sqlx::query_scalar("SELECT to_jsonb(r) FROM business_requests r WHERE business_id=$1 ORDER BY created_at DESC").bind(f.business_id).fetch_all(&mut *tx).await?;tx.commit().await?;Ok(Json(r))}
async fn show(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;context(&mut tx,require_member(&s)?,id).await?;let r=detail(&mut tx,id,false).await?;tx.commit().await?;Ok(Json(r))}
async fn all(State(a):State<App>)->Result<Json<Vec<Value>>>{Ok(Json(sqlx::query_scalar("SELECT to_jsonb(r)||jsonb_build_object('business_name',b.name,'acting_display_name',a.display_name) FROM business_requests r JOIN businesses b ON b.id=r.business_id JOIN accounts a ON a.id=r.owner_id ORDER BY r.created_at DESC").fetch_all(&a.db).await?))}
async fn staff_detail(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{let mut tx=a.db.begin().await?;let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))}
async fn consult(State(a):State<App>,Extension(st):Extension<Staff>,Path(id):Path<Uuid>,Json(d):Json<ConsultationIn>)->Result<Json<Value>>{
 if !matches!(d.channel.as_str(),"online"|"offline"|"async")||!text_in(&d.notes,0,3000)||!text_in(&d.outcome,1,3000){return Err(bad("Ghi nhận tư vấn không hợp lệ."))}
 let mut tx=a.db.begin().await?;let(status,_)=locked(&mut tx,id).await?;if !matches!(status.as_str(),"submitted"|"consulting"|"revision_requested"){return Err(conflict("Yêu cầu không ở bước tư vấn."))}
 sqlx::query("INSERT INTO consultations(id,request_id,channel,notes,outcome,scheduled_at,operator_ref) VALUES($1,$2,$3,$4,$5,$6,$7)").bind(Uuid::new_v4()).bind(id).bind(d.channel).bind(d.notes).bind(d.outcome).bind(d.scheduled_at).bind(st.actor_id).execute(&mut *tx).await?;
 change(&mut tx,id,"consulting").await?;let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))
}
/// Resolve Pack composition by the exact catalog association, not by matching a display label.
/// Legacy free-text Pack labels have no inferred reference or composition.
pub async fn pack_details(tx:&mut Tx<'_>,pid:&str,vid:&str,label:&str)->Result<Option<Value>>{
 if label.is_empty(){return Ok(None)}
 let details:Option<Value>=sqlx::query_scalar("SELECT jsonb_build_object('reference_id',r.id,'name',r.name,'selling_unit',r.selling_unit,'base_unit',r.base_unit,'quantity',r.quantity)
 FROM catalog_refs r WHERE r.kind='pack' AND r.id=(
 SELECT c.reference_id FROM (
 SELECT a.pack_id AS reference_id,0 AS priority,0 AS position FROM catalog_variant_pack_refs a WHERE a.product_id=$1 AND a.variant_id=$2
 UNION ALL SELECT o.reference_id,1,md.position FROM catalog_tuple_values t JOIN catalog_model_dimensions md USING(product_id,definition_id) JOIN catalog_dimension_options o USING(product_id,definition_id,option_key)
 WHERE t.product_id=$1 AND t.variant_id=$2 AND md.role='pack'
 UNION ALL SELECT f.reference_id,2,d.position FROM catalog_fixed_values f JOIN catalog_refs d ON d.id=f.definition_id
 WHERE f.product_id=$1 AND d.value_kind='master_reference' AND d.target_kind='pack'
 AND NOT EXISTS(SELECT 1 FROM catalog_model_dimensions md WHERE md.product_id=$1 AND md.role='pack')
 ) c JOIN catalog_refs ref ON ref.id=c.reference_id AND ref.kind='pack'
 ORDER BY c.priority,c.position,c.reference_id LIMIT 1) FOR SHARE OF r")
 .bind(pid).bind(vid).fetch_optional(&mut **tx).await?;
 // A fixed definition can be edited independently of the stored sellable SKU.
 // Never present a contradictory unit label and reference as a valid purchase.
 if details.as_ref().is_some_and(|d|d["name"].as_str()!=Some(label)){return Err(conflict("Quy cách bán không nhất quán. Vui lòng kiểm tra lại cấu hình sản phẩm."))}
 Ok(details)
}
async fn price_lines(tx:&mut Tx<'_>,items:&[Item])->Result<(Vec<Value>,i64)>{
 if items.is_empty()||items.len()>75{return Err(bad("Đề xuất cần từ 1 đến 75 dòng."))}let mut seen=std::collections::HashSet::new();let mut out=vec![];let mut total=0i64;
 for l in items{if !valid_id(&l.product_id)||!valid_id(&l.variant_id)||!seen.insert((&l.product_id,&l.variant_id))||!(1..=99).contains(&l.quantity){return Err(bad("Cấu hình/số lượng đề xuất không hợp lệ."))}
 let (name,sku,label,price,pack)=sqlx::query_as::<_,(String,String,String,i64,String)>("SELECT p.name,v.sku,v.label,v.price_vnd,v.pack FROM products p JOIN catalog_public_ready_variants v ON v.product_id=p.id WHERE p.id=$1 AND v.variant_id=$2 AND v.active AND p.status='published' FOR SHARE OF p")
 .bind(&l.product_id).bind(&l.variant_id).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Sản phẩm không còn được bán."))?;total=total.checked_add(price*l.quantity as i64).ok_or_else(||bad("Tổng tiền ngoài giới hạn."))?;
 let details=pack_details(tx,&l.product_id,&l.variant_id,&pack).await?;
 out.push(json!({"pack":pack,"pack_details":details,"product_id":l.product_id,"variant_id":l.variant_id,"name":name,"sku":sku,"label":label,"quantity":l.quantity,"quoted_unit_price_vnd":price}));}Ok((out,total))
}
async fn share_in(tx:&mut Tx<'_>,request:Uuid,draft:Uuid)->Result<()> {
 let (status,_)=locked(tx,request).await?;
 if !matches!(status.as_str(),"submitted"|"consulting"|"revision_requested"){return Err(conflict("Chưa thể chia sẻ đề xuất."))}
 let raw:Value=sqlx::query_scalar("SELECT lines FROM proposals WHERE id=$1 AND request_id=$2 AND status='draft'").bind(draft).bind(request).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Đề xuất không còn là bản nháp."))?;
 let items:Vec<Item>=serde_json::from_value(raw).map_err(|_|bad("Đề xuất không hợp lệ."))?;let (lines,_)=price_lines(tx,&items).await?;
 sqlx::query("UPDATE proposals SET status='superseded' WHERE request_id=$1 AND status='shared'").bind(request).execute(&mut **tx).await?;
 sqlx::query("UPDATE quotations SET status='superseded' WHERE request_id=$1 AND status IN ('issued','draft')").bind(request).execute(&mut **tx).await?;
 sqlx::query("UPDATE proposals SET status='shared',shared_at=now(),lines=$2 WHERE id=$1").bind(draft).bind(json!(lines)).execute(&mut **tx).await?;
 change(tx,request,"proposal_shared").await
}
async fn propose(State(a):State<App>,Path(id):Path<Uuid>,Json(d):Json<ProposalIn>)->Result<Json<Value>>{
 if !text_in(&d.summary,2,1000)||!text_in(&d.notes,0,3000){return Err(bad("Mô tả đề xuất không hợp lệ."))}
 let mut tx=a.db.begin().await?;let(status,_)=locked(&mut tx,id).await?;if !matches!(status.as_str(),"submitted"|"consulting"|"revision_requested"){return Err(conflict("Chưa thể tạo đề xuất."))}
 let (lines,_)=price_lines(&mut tx,&d.items).await?;
 let existing:Option<Uuid>=sqlx::query_scalar("SELECT id FROM proposals WHERE request_id=$1 AND status='draft'").bind(id).fetch_optional(&mut *tx).await?;
 let draft=if let Some(pid)=existing{sqlx::query("UPDATE proposals SET summary=$2,notes=$3,lines=$4 WHERE id=$1").bind(pid).bind(&d.summary).bind(&d.notes).bind(json!(lines)).execute(&mut *tx).await?;pid}else{
 let version:i32=sqlx::query_scalar("SELECT coalesce(max(version),0)+1 FROM proposals WHERE request_id=$1").bind(id).fetch_one(&mut *tx).await?;let pid=Uuid::new_v4();
 sqlx::query("INSERT INTO proposals(id,request_id,version,summary,notes,lines,status,shared_at) VALUES($1,$2,$3,$4,$5,$6,'draft',NULL)").bind(pid).bind(id).bind(version).bind(&d.summary).bind(&d.notes).bind(json!(lines)).execute(&mut *tx).await?;pid};
 if !d.draft{share_in(&mut tx,id,draft).await?}let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))
}
async fn share(State(a):State<App>,Path((id,pid)):Path<(Uuid,Uuid)>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;share_in(&mut tx,id,pid).await?;let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))
}
async fn issue_in(tx:&mut Tx<'_>,id:Uuid,qid:Uuid)->Result<()> {
 let(status,_)=locked(tx,id).await?;if status!="proposal_shared"{return Err(conflict("Cần có đề xuất đang chia sẻ."))}
 let (raw,valid):(Value,Option<DateTime<Utc>>)=sqlx::query_as("SELECT p.lines,q.valid_until FROM quotations q JOIN proposals p ON p.id=q.proposal_id WHERE q.id=$1 AND q.request_id=$2 AND q.status='draft' AND p.status='shared'").bind(qid).bind(id).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Báo giá không còn khả dụng."))?;
 if valid.is_some_and(|t|t<=Utc::now()){return Err(bad("Thời hạn báo giá đã qua."))}
 let items:Vec<Item>=serde_json::from_value(raw).map_err(|_|bad("Đề xuất không hợp lệ."))?;let(lines,total)=price_lines(tx,&items).await?;
 sqlx::query("UPDATE quotations SET status='issued',issued_at=now(),lines=$2,total_vnd=$3 WHERE id=$1").bind(qid).bind(json!(lines)).bind(total).execute(&mut **tx).await?;
 change(tx,id,"quotation_issued").await
}
async fn issue(State(a):State<App>,Path(id):Path<Uuid>,Json(d):Json<Issue>)->Result<Json<Value>>{
 if d.valid_until.is_some_and(|t|t<=Utc::now()){return Err(bad("Thời hạn báo giá đã qua."))}
 let mut tx=a.db.begin().await?;let(status,biz)=locked(&mut tx,id).await?;if status!="proposal_shared"{return Err(conflict("Cần có đề xuất đang chia sẻ."))}
 let raw:Value=sqlx::query_scalar("SELECT lines FROM proposals WHERE id=$1 AND request_id=$2 AND status='shared'").bind(d.proposal_id).bind(id).fetch_one(&mut *tx).await?;
 let items:Vec<Item>=serde_json::from_value(raw).map_err(|_|conflict("Đề xuất không hợp lệ."))?;let(lines,total)=price_lines(&mut tx,&items).await?;
 let existing:Option<Uuid>=sqlx::query_scalar("SELECT id FROM quotations WHERE request_id=$1 AND status='draft'").bind(id).fetch_optional(&mut *tx).await?;
 let draft=if let Some(qid)=existing{sqlx::query("UPDATE quotations SET proposal_id=$2,lines=$3,total_vnd=$4,valid_until=$5 WHERE id=$1").bind(qid).bind(d.proposal_id).bind(json!(lines)).bind(total).bind(d.valid_until).execute(&mut *tx).await?;qid}else{
 let qid=Uuid::new_v4();sqlx::query("INSERT INTO quotations(id,request_id,proposal_id,business_id,lines,total_vnd,status,valid_until,issued_at) VALUES($1,$2,$3,$4,$5,$6,'draft',$7,NULL)").bind(qid).bind(id).bind(d.proposal_id).bind(biz).bind(json!(lines)).bind(total).bind(d.valid_until).execute(&mut *tx).await?;qid};
 if !d.draft{issue_in(&mut tx,id,draft).await?}let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))
}
async fn issue_draft(State(a):State<App>,Path((id,qid)):Path<(Uuid,Uuid)>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;issue_in(&mut tx,id,qid).await?;let r=detail(&mut tx,id,true).await?;tx.commit().await?;Ok(Json(r))
}
async fn revision(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(d):Json<Revision>)->Result<Json<Value>>{
 if !text_in(&d.note,1,3000){return Err(bad("Cần mô tả nội dung muốn sửa."))}let mut tx=a.db.begin().await?;context(&mut tx,require_member(&s)?,id).await?;let(status,_)=locked(&mut tx,id).await?;if !matches!(status.as_str(),"proposal_shared"|"quotation_issued"){return Err(conflict("Không thể yêu cầu chỉnh sửa ở trạng thái hiện tại."))}
 sqlx::query("INSERT INTO proposal_revisions(id,request_id,proposal_id,note) SELECT $1,$2,id,$3 FROM proposals WHERE request_id=$2 AND status='shared'").bind(Uuid::new_v4()).bind(id).bind(d.note).execute(&mut *tx).await?;
 sqlx::query("UPDATE quotations SET status='superseded' WHERE request_id=$1 AND status IN ('issued','draft')").bind(id).execute(&mut *tx).await?;
 change(&mut tx,id,"revision_requested").await?;let r=detail(&mut tx,id,false).await?;tx.commit().await?;Ok(Json(r))
}
async fn decide(a:&App,s:&Session,id:Uuid,qid:Uuid,accept:bool)->Result<Json<Value>>{let actor=require_member(s)?;let mut tx=a.db.begin().await?;let biz=context(&mut tx,actor,id).await?;let(status,_)=locked(&mut tx,id).await?;
 if status!="quotation_issued"{return Err(conflict("Báo giá không còn chờ xác nhận."))}
 let proposal:Uuid=sqlx::query_scalar("UPDATE quotations SET status=$3 WHERE id=$1 AND request_id=$2 AND status='issued' AND (valid_until IS NULL OR valid_until>now()) RETURNING proposal_id")
 .bind(qid).bind(id).bind(if accept{"accepted"}else{"declined"}).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Báo giá đã hết hạn hoặc thay đổi."))?;
 sqlx::query("UPDATE proposals SET status=$2 WHERE id=$1").bind(proposal).bind(if accept{"accepted"}else{"declined"}).execute(&mut *tx).await?;
 if accept{sqlx::query("INSERT INTO purchase_handoffs(id,request_id,business_id,proposal_id,quotation_id,accepted_by) VALUES($1,$2,$3,$4,$5,$6)").bind(Uuid::new_v4()).bind(id).bind(biz).bind(proposal).bind(qid).bind(actor).execute(&mut *tx).await?;}
 change(&mut tx,id,if accept{"accepted"}else{"declined"}).await?;let r=detail(&mut tx,id,false).await?;tx.commit().await?;Ok(Json(r))}
async fn accept(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(d):Json<Decision>)->Result<Json<Value>>{decide(&a,&s,id,d.quotation_id,true).await}
async fn decline(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(d):Json<Decision>)->Result<Json<Value>>{decide(&a,&s,id,d.quotation_id,false).await}
pub async fn checkout_handoff(tx:&mut Tx<'_>,actor:Uuid,biz:Uuid,handoff:Uuid)->Result<Value>{membership::checkout_context(tx,actor,biz).await?;
 let v:Value=sqlx::query_scalar("SELECT jsonb_build_object('handoff_id',h.id,'quotation_ref',q.id,'proposal_ref',h.proposal_id,'business_ref',h.business_id,'lines',q.lines,'quoted_total_vnd',q.total_vnd) FROM purchase_handoffs h JOIN quotations q ON q.id=h.quotation_id WHERE h.id=$1 AND h.business_id=$2 AND h.order_id IS NULL AND q.status='accepted' AND (q.valid_until IS NULL OR q.valid_until>now()) FOR SHARE OF h,q")
 .bind(handoff).bind(biz).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Báo giá đã hết hạn, đã mua hoặc không khả dụng."))?;Ok(v)}
/// Read-only revalidation for an accepted, still-purchasable business handoff.
/// The returned lines are current catalog facts, never a rewrite of the quotation.
async fn handoff_current(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Value>>{
 let actor=require_member(&s)?;let mut tx=a.db.begin().await?;let biz=context(&mut tx,actor,id).await?;
 let h:Uuid=sqlx::query_scalar("SELECT id FROM purchase_handoffs WHERE request_id=$1 AND business_id=$2").bind(id).bind(biz).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Chưa có báo giá được chấp nhận."))?;
 let historic=checkout_handoff(&mut tx,actor,biz,h).await?;
 let items:Vec<Item>=serde_json::from_value(historic["lines"].clone()).map_err(|_|conflict("Báo giá không hợp lệ."))?;
 let (mut lines,total)=price_lines(&mut tx,&items).await?;
 for l in &items{
  let qty:Option<i32>=sqlx::query_scalar("SELECT qty FROM inventory WHERE product_id=$1 AND variant_id=$2 FOR SHARE").bind(&l.product_id).bind(&l.variant_id).fetch_optional(&mut *tx).await?;
  if qty.unwrap_or(0)<l.quantity{return Err(conflict("Cấu hình không còn đủ số lượng để mua."))}
 }
 for line in &mut lines{let price=line.as_object_mut().and_then(|l|l.remove("quoted_unit_price_vnd")).ok_or_else(||conflict("Giá hiện tại không hợp lệ."))?;line["current_unit_price_vnd"]=price;}
 tx.commit().await?;Ok(Json(json!({"lines":lines,"quoted_total_vnd":historic["quoted_total_vnd"],"current_merchandise_vnd":total})))
}
pub async fn mark_placed(tx:&mut Tx<'_>,handoff:Uuid,order:Uuid)->Result<()>{let req:Uuid=sqlx::query_scalar("UPDATE purchase_handoffs SET order_id=$2 WHERE id=$1 AND order_id IS NULL RETURNING request_id").bind(handoff).bind(order).fetch_optional(&mut **tx).await?.ok_or_else(||conflict("Báo giá đã được đặt."))?;change(tx,req,"purchased").await}
pub fn customer()->Router<App>{Router::new().route("/business/requests",get(list).post(start)).route("/business/requests/{id}",get(show))
 .route("/business/requests/{id}/handoff/current",get(handoff_current)).route("/business/requests/{id}/revisions",post(revision)).route("/business/requests/{id}/accept",post(accept)).route("/business/requests/{id}/decline",post(decline))}
pub fn staff()->Router<App>{Router::new().route("/admin/business/requests",get(all)).route("/admin/business/requests/{id}",get(staff_detail))
 .route("/admin/business/requests/{id}/consultation",post(consult)).route("/admin/business/requests/{id}/proposal",post(propose)).route("/admin/business/requests/{id}/proposal/{pid}/share",post(share)).route("/admin/business/requests/{id}/quotation",post(issue)).route("/admin/business/requests/{id}/quotation/{qid}/issue",post(issue_draft))}
