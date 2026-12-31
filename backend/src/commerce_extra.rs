//! Historical/rescheduling/support projections. These handlers have no payment/refund/provider side effects.
use crate::common::*;
use axum::{Router,Extension,Json,extract::{State,Path},routing::{get,post}};
use chrono::{Utc,NaiveDate,DateTime};
use serde::{Serialize,Deserialize};use serde_json::{json,Value};
use sqlx::{FromRow,types::Json as DbJson};
use std::collections::BTreeMap;
use uuid::Uuid;
type Tx<'a>=sqlx::Transaction<'a,sqlx::Postgres>;
#[derive(Deserialize)]struct Lookup{reference:String,phone:String}
#[derive(Deserialize,Serialize,Clone,Debug)]struct Alloc{line_id:Uuid,quantity:i32}
#[derive(FromRow,Serialize)]struct Group{id:Uuid,service_id:String,label:String,method:String,slot:NaiveDate,status:String,allocations:DbJson<Vec<Alloc>>,version:i64}
#[derive(Deserialize)]struct Schedule{slot:NaiveDate,version:i64}
#[derive(Deserialize)]struct Split{items:Vec<Alloc>,version:i64}
#[derive(Deserialize)]struct Transition{status:String,version:i64}
#[derive(Deserialize)]struct NewCase{line_id:Uuid,quantity:i32,intent:String,description:String}
#[derive(Deserialize)]struct CaseUpdate{status:String,next_step:Option<String>}
#[derive(Serialize,FromRow)]struct Case{id:Uuid,order_id:Uuid,line_id:Uuid,quantity:i32,intent:String,description:String,status:String,next_step:Option<String>,created_at:DateTime<Utc>,updated_at:DateTime<Utc>}
async fn lookup(State(a):State<App>,Extension(s):Extension<Session>,Json(i):Json<Lookup>)->Result<Json<Value>>{
 limit(&a,format!("grip:lookup:{}",s.owner),8,300).await?;
 let phone=lookup_phone_digits(&i.phone).ok_or_else(notfound)?;if !text_in(&i.reference,5,32){return Err(notfound())}
 let reference=i.reference.trim().to_uppercase();if !reference.bytes().all(|b|b.is_ascii_alphanumeric()||b==b'-'){return Err(notfound())}
 limit(&a,format!("grip:lookup-ref:{reference}"),30,300).await?;
 let v:Option<Value>=sqlx::query_scalar("SELECT jsonb_build_object('code',code,'status',status,'created_at',created_at,'total_vnd',total_vnd,'items',(SELECT jsonb_agg(jsonb_build_object('name',item->>'name','quantity',item->'quantity','variant_label',item->>'variant_label')) FROM jsonb_array_elements(items) item),'fulfillment_groups',(SELECT coalesce(jsonb_agg(jsonb_build_object('label',s.label,'method',s.method,'slot',f.slot,'status',f.status) ORDER BY f.created_at),'[]'::jsonb) FROM order_fulfillments f JOIN fulfillment_services s ON s.id=f.service_id WHERE f.order_id=orders.id)) FROM orders WHERE code=$1 AND regexp_replace(phone,'[^0-9]','','g')=$2")
 .bind(reference).bind(phone).fetch_optional(&a.db).await?;Ok(Json(v.ok_or_else(notfound)?))
}
const GROUP:&str="SELECT f.id,f.service_id,s.label,s.method,f.slot,f.status,f.allocations,f.version FROM order_fulfillments f JOIN fulfillment_services s ON s.id=f.service_id";
async fn access(tx:&mut Tx<'_>,oid:Uuid,owner:Option<Uuid>)->Result<String>{
 sqlx::query_scalar("SELECT status FROM orders WHERE id=$1 AND ($2::uuid IS NULL OR owner_id=$2) FOR UPDATE").bind(oid).bind(owner).fetch_optional(&mut **tx).await?.ok_or_else(notfound)
}
async fn slots(tx:&mut Tx<'_>,service:&str)->Result<Vec<NaiveDate>>{
 Ok(sqlx::query_scalar("SELECT CURRENT_DATE+n AS d FROM fulfillment_services s CROSS JOIN LATERAL generate_series(s.min_days,LEAST(s.max_days,45)) n LEFT JOIN fulfillment_slot_usage u ON u.service_id=s.id AND u.slot=CURRENT_DATE+n WHERE s.id=$1 AND s.active AND coalesce(u.used,0)<s.capacity ORDER BY d").bind(service).fetch_all(&mut **tx).await?)
}
async fn take_slot(tx:&mut Tx<'_>,service:&str,slot:NaiveDate)->Result<()>{
 let capacity:Option<i32>=sqlx::query_scalar("SELECT capacity FROM fulfillment_services WHERE id=$1 AND active AND $2::date BETWEEN CURRENT_DATE+min_days AND CURRENT_DATE+LEAST(max_days,45) FOR SHARE")
 .bind(service).bind(slot).fetch_optional(&mut **tx).await?;let cap=capacity.ok_or_else(||conflict("Lịch không còn khả dụng."))?;
 let n=sqlx::query("INSERT INTO fulfillment_slot_usage(service_id,slot,used) VALUES($1,$2,1) ON CONFLICT(service_id,slot) DO UPDATE SET used=fulfillment_slot_usage.used+1 WHERE fulfillment_slot_usage.used<$3").bind(service).bind(slot).bind(cap).execute(&mut **tx).await?.rows_affected();
 if n!=1{return Err(conflict("Lịch đã đầy."))}Ok(())
}
async fn events(tx:&mut Tx<'_>,gid:Uuid)->Result<Vec<Value>>{Ok(sqlx::query_scalar("SELECT jsonb_build_object('event',event,'slot',slot,'created_at',created_at) FROM fulfillment_events WHERE group_id=$1 ORDER BY id").bind(gid).fetch_all(&mut **tx).await?)}
async fn assembly_affected(tx:&mut Tx<'_>,oid:Uuid,gid:Uuid)->Result<bool>{
 Ok(sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM orders o JOIN order_fulfillments f ON f.order_id=o.id CROSS JOIN LATERAL jsonb_array_elements(o.items) item CROSS JOIN LATERAL jsonb_array_elements(coalesce(o.checkout_snapshot->'assembly_lines','[]'::jsonb)) a CROSS JOIN LATERAL jsonb_array_elements(f.allocations) alloc WHERE o.id=$1 AND f.id=$2 AND item->>'line_id'=alloc->>'line_id' AND item->>'product_id'=a->>'product_id' AND item->>'variant_id'=a->>'variant_id')").bind(oid).bind(gid).fetch_one(&mut **tx).await?)
}
async fn describe(a:&App,oid:Uuid,owner:Option<Uuid>)->Result<Value>{
 let mut tx=a.db.begin().await?;let parent=access(&mut tx,oid,owner).await?;
 let gs=sqlx::query_as::<_,Group>(&format!("{GROUP} WHERE f.order_id=$1 ORDER BY f.created_at,f.id")).bind(oid).fetch_all(&mut *tx).await?;let mut out=vec![];
 for g in gs{let affected=assembly_affected(&mut tx,oid,g.id).await?;let mut available=if !affected&&g.status=="preparing"&&matches!(parent.as_str(),"pending"|"confirmed"){slots(&mut tx,&g.service_id).await?}else{vec![]};available.retain(|d|*d!=g.slot);
 let mut v=json!(&g);v["reschedule_slots"]=json!(available);v["reschedule_blocked_reason"]=if affected{json!("ASSEMBLY_REPLAN_REQUIRED")}else{Value::Null};v["events"]=json!(events(&mut tx,g.id).await?);out.push(v);}
 let history:Vec<Value>=sqlx::query_scalar("SELECT jsonb_build_object('status',status,'created_at',created_at) FROM order_events WHERE order_id=$1 ORDER BY id").bind(oid).fetch_all(&mut *tx).await?;
 tx.commit().await?;Ok(json!({"groups":out,"history":history}))
}
async fn detail(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Value>>{Ok(Json(describe(&a,id,Some(s.owner)).await?))}
async fn staff_detail(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{Ok(Json(describe(&a,id,None).await?))}
async fn reschedule(State(a):State<App>,Extension(s):Extension<Session>,Path((oid,gid)):Path<(Uuid,Uuid)>,Json(b):Json<Schedule>)->Result<Json<Value>>{reschedule_guarded(a,oid,gid,b,Some(s.owner)).await}
async fn staff_reschedule(State(a):State<App>,Path((oid,gid)):Path<(Uuid,Uuid)>,Json(b):Json<Schedule>)->Result<Json<Value>>{reschedule_guarded(a,oid,gid,b,None).await}
fn reschedule_allowed(parent:&str,g:&Group,b:&Schedule)->bool{
 g.version==b.version&&g.status=="preparing"&&matches!(parent,"pending"|"confirmed")&&b.slot!=g.slot
}
async fn reschedule_guarded(a:App,oid:Uuid,gid:Uuid,b:Schedule,owner:Option<Uuid>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let parent=access(&mut tx,oid,owner).await?;
 let g=sqlx::query_as::<_,Group>(&format!("{GROUP} WHERE f.id=$1 AND f.order_id=$2 FOR UPDATE OF f")).bind(gid).bind(oid).fetch_one(&mut *tx).await?;
 if !reschedule_allowed(&parent,&g,&b){return Err(conflict("Lịch giao nhận đã thay đổi hoặc không còn có thể đổi lịch."))}
 if assembly_affected(&mut tx,oid,gid).await?{return Err(conflict("Nhóm này có lịch lắp đặt đã chấp nhận. Cần xác nhận lại lịch dịch vụ trước khi đổi ngày."))}
 take_slot(&mut tx,&g.service_id,b.slot).await?;sqlx::query("UPDATE fulfillment_slot_usage SET used=GREATEST(used-1,0) WHERE service_id=$1 AND slot=$2").bind(&g.service_id).bind(g.slot).execute(&mut *tx).await?;
 sqlx::query("UPDATE order_fulfillments SET slot=$2,version=version+1 WHERE id=$1").bind(gid).bind(b.slot).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO fulfillment_events(group_id,event,slot) VALUES($1,'rescheduled',$2)").bind(gid).bind(b.slot).execute(&mut *tx).await?;
 tx.commit().await?;Ok(Json(describe(&a,oid,owner).await?))
}
fn split_remaining(allocations:&[Alloc],items:&[Alloc])->Result<Vec<Alloc>>{
 let mut remain:BTreeMap<Uuid,i32>=allocations.iter().map(|x|(x.line_id,x.quantity)).collect();
 let mut seen=std::collections::BTreeSet::new();
 for l in items{
  if l.quantity<=0||!seen.insert(l.line_id){return Err(bad("Số lượng tách không hợp lệ."))}
  let q=remain.get_mut(&l.line_id).ok_or_else(||bad("Dòng không thuộc nhóm."))?;
  if *q<l.quantity{return Err(bad("Số lượng vượt phân bổ."))}*q-=l.quantity;
 }
 let keep:Vec<Alloc>=remain.into_iter().filter(|(_,v)|*v>0).map(|(line_id,quantity)|Alloc{line_id,quantity}).collect();
 if keep.is_empty(){return Err(bad("Phải giữ ít nhất một sản phẩm trong nhóm gốc."))}
 Ok(keep)
}
async fn split(State(a):State<App>,Path((oid,gid)):Path<(Uuid,Uuid)>,Json(b):Json<Split>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let p=access(&mut tx,oid,None).await?;
 let g=sqlx::query_as::<_,Group>(&format!("{GROUP} WHERE f.id=$1 AND f.order_id=$2 FOR UPDATE OF f")).bind(gid).bind(oid).fetch_one(&mut *tx).await?;
 if b.version!=g.version||!matches!(p.as_str(),"pending"|"confirmed")||g.status!="preparing"||b.items.is_empty(){return Err(conflict("Không thể tách nhóm ở trạng thái hiện tại."))}
 if assembly_affected(&mut tx,oid,gid).await?{return Err(conflict("Nhóm này có lịch lắp đặt đã chấp nhận. Cần lập lại dịch vụ trước khi tách nhóm."))}
 let keep=split_remaining(&g.allocations.0,&b.items)?;
 take_slot(&mut tx,&g.service_id,g.slot).await?;
 let new:Uuid=sqlx::query_scalar("INSERT INTO order_fulfillments(order_id,service_id,slot,status,allocations) VALUES($1,$2,$3,'preparing',$4) RETURNING id").bind(oid).bind(&g.service_id).bind(g.slot).bind(json!(b.items)).fetch_one(&mut *tx).await?;
 sqlx::query("UPDATE order_fulfillments SET allocations=$2,version=version+1 WHERE id=$1").bind(gid).bind(json!(keep)).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO fulfillment_events(group_id,event,slot) VALUES($1,'split',$3),($2,'created',$3)").bind(gid).bind(new).bind(g.slot).execute(&mut *tx).await?;tx.commit().await?;Ok(Json(describe(&a,oid,None).await?))
}
fn fulfillment_transition_allowed(parent:&str,g:&Group,b:&Transition)->bool{
 let ok=matches!((g.method.as_str(),g.status.as_str(),b.status.as_str()),("delivery","preparing","in_transit")|("delivery","in_transit","completed")|("pickup","preparing","ready")|("pickup","ready","completed"));
 !matches!(parent,"cancelled"|"delivered")&&g.version==b.version&&ok
}
async fn transition(State(a):State<App>,Path((oid,gid)):Path<(Uuid,Uuid)>,Json(b):Json<Transition>)->Result<Json<Value>>{
 let mut tx=a.db.begin().await?;let p=access(&mut tx,oid,None).await?;
 let g=sqlx::query_as::<_,Group>(&format!("{GROUP} WHERE f.id=$1 AND f.order_id=$2 FOR UPDATE OF f")).bind(gid).bind(oid).fetch_one(&mut *tx).await?;
 if !fulfillment_transition_allowed(&p,&g,&b){return Err(conflict("Trạng thái nhóm đã đổi hoặc thao tác không được phép."))}
 sqlx::query("UPDATE order_fulfillments SET status=$2,version=version+1 WHERE id=$1").bind(gid).bind(&b.status).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO fulfillment_events(group_id,event,slot) VALUES($1,$2,$3)").bind(gid).bind(&b.status).bind(g.slot).execute(&mut *tx).await?;
 let unfinished:i64=sqlx::query_scalar("SELECT count(*) FROM order_fulfillments WHERE order_id=$1 AND status NOT IN ('completed','cancelled')").bind(oid).fetch_one(&mut *tx).await?;
 if unfinished==0{sqlx::query("UPDATE orders SET status='delivered' WHERE id=$1").bind(oid).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO order_events(order_id,status,actor) VALUES($1,'delivered','fulfillment')").bind(oid).execute(&mut *tx).await?;}
 tx.commit().await?;Ok(Json(describe(&a,oid,None).await?))
}
async fn receipt(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Value>>{
 let row=sqlx::query_scalar("SELECT jsonb_build_object('kind','order_confirmation','reference',code,'issued_at',created_at,'currency','VND','items',items,'total_vnd',total_vnd,'snapshot',checkout_snapshot,'note','Xác nhận đơn hàng; không phải hóa đơn thuế hoặc chứng từ hoàn tiền.') FROM orders WHERE id=$1 AND owner_id=$2").bind(id).bind(s.owner).fetch_one(&a.db).await?;Ok(Json(row))
}
fn support_input_valid(b:&NewCase)->bool{
 matches!(b.intent.as_str(),"damaged"|"missing"|"part"|"quality"|"warranty")&&text_in(&b.description,2,1000)&&b.quantity>=1
}
fn support_item_allowed(status:&str,purchased:Option<i32>,quantity:i32)->bool{
 status!="cancelled"&&purchased.unwrap_or(0)>=quantity&&quantity>=1
}
fn support_fulfillment_allowed(intent:&str,status:&str,active:bool)->bool{
 if intent=="missing"{!active}else{status=="delivered"}
}
async fn submit_case(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(b):Json<NewCase>)->Result<Json<Case>>{
 if !support_input_valid(&b){return Err(bad("Kiểm tra loại yêu cầu, số lượng và mô tả."))}
 limit(&a,format!("grip:aftercase:{}",s.owner),20,300).await?;
 let mut tx=a.db.begin().await?;let status=access(&mut tx,id,Some(s.owner)).await?;
 let max:Option<i32>=sqlx::query_scalar("SELECT (x->>'quantity')::int FROM orders o,jsonb_array_elements(o.items) x WHERE o.id=$1 AND x->>'line_id'=$2").bind(id).bind(b.line_id.to_string()).fetch_optional(&mut *tx).await?;
 if !support_item_allowed(&status,max,b.quantity){return Err(conflict("Sản phẩm không đủ điều kiện."))}
 if b.intent=="missing"{
   let active:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM order_fulfillments f,jsonb_array_elements(f.allocations) x WHERE f.order_id=$1 AND x->>'line_id'=$2 AND f.status NOT IN('completed','cancelled'))").bind(id).bind(b.line_id.to_string()).fetch_one(&mut *tx).await?;
   if !support_fulfillment_allowed(&b.intent,&status,active){return Err(conflict("Sản phẩm vẫn có lượt giao nhận đang hoạt động. Vui lòng kiểm tra nhóm giao."))}
 }else if !support_fulfillment_allowed(&b.intent,&status,false){return Err(conflict("Hỗ trợ sản phẩm áp dụng sau khi giao nhận."))}
 let c=sqlx::query_as("INSERT INTO support_cases(id,order_id,line_id,quantity,intent,description,status) VALUES($1,$2,$3,$4,$5,$6,'submitted') RETURNING *").bind(Uuid::new_v4()).bind(id).bind(b.line_id).bind(b.quantity).bind(b.intent).bind(b.description.trim()).fetch_one(&mut *tx).await?;
 tx.commit().await?;Ok(Json(c))
}
async fn cases(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Case>>>{Ok(Json(sqlx::query_as("SELECT c.* FROM support_cases c JOIN orders o ON o.id=c.order_id WHERE o.owner_id=$1 ORDER BY c.created_at DESC").bind(s.owner).fetch_all(&a.db).await?))}
async fn staff_cases(State(a):State<App>)->Result<Json<Vec<Case>>>{Ok(Json(sqlx::query_as("SELECT * FROM support_cases ORDER BY updated_at DESC LIMIT 500").fetch_all(&a.db).await?))}
async fn staff_case(State(a):State<App>,Path(id):Path<Uuid>,Json(b):Json<CaseUpdate>)->Result<Json<Case>>{
 if b.next_step.as_ref().is_some_and(|s|!text_in(s,1,1000)){return Err(bad("Nội dung hướng dẫn không hợp lệ."))}
 let from=match b.status.as_str(){"in_review"=>"submitted","closed"=>"in_review",_=>return Err(bad("Thao tác không khả dụng."))};
 let c=sqlx::query_as("UPDATE support_cases SET status=$2,next_step=$3,updated_at=now() WHERE id=$1 AND status=$4 RETURNING *").bind(id).bind(b.status).bind(b.next_step).bind(from).fetch_optional(&a.db).await?.ok_or_else(||conflict("Yêu cầu đã thay đổi."))?;Ok(Json(c))
}
pub fn customer()->Router<App>{Router::new().route("/orders/lookup",post(lookup)).route("/orders/{id}/fulfillment",get(detail))
 .route("/orders/{id}/receipt",get(receipt)).route("/orders/{id}/fulfillments/{group}/reschedule",post(reschedule))
 .route("/orders/{id}/support",post(submit_case)).route("/support-cases",get(cases))}
pub fn staff()->Router<App>{Router::new().route("/admin/orders/{id}/fulfillment",get(staff_detail))
 .route("/admin/orders/{id}/fulfillments/{group}/reschedule",post(staff_reschedule)).route("/admin/orders/{id}/fulfillments/{group}/split",post(split)).route("/admin/orders/{id}/fulfillments/{group}/transition",post(transition))
 .route("/admin/support-cases",get(staff_cases)).route("/admin/support-cases/{id}/transition",post(staff_case))}


#[cfg(test)]
mod fulfillment_and_support_tests{
 use super::*;
 fn alloc(id:u128,quantity:i32)->Alloc{Alloc{line_id:Uuid::from_u128(id),quantity}}
 fn group(method:&str,status:&str)->Group{
  Group{id:Uuid::from_u128(1),service_id:"service".into(),label:"Synthetic".into(),method:method.into(),slot:NaiveDate::from_ymd_opt(2027,1,1).unwrap(),status:status.into(),allocations:DbJson(vec![alloc(1,3),alloc(2,2)]),version:7}
 }
 fn schedule(slot:NaiveDate,version:i64)->Schedule{Schedule{slot,version}}
 fn change(to:&str,version:i64)->Transition{Transition{status:to.into(),version}}
 fn case(intent:&str,quantity:i32,description:&str)->NewCase{NewCase{line_id:Uuid::from_u128(1),quantity,intent:intent.into(),description:description.into()}}
 #[test]fn split_conserves_each_exact_line_and_keeps_original_group(){
  let original=[alloc(1,3),alloc(2,2)];let moved=[alloc(1,2),alloc(2,2)];
  let keep=split_remaining(&original,&moved).ok().unwrap();
  assert_eq!(keep.len(),1);assert_eq!(keep[0].line_id,Uuid::from_u128(1));assert_eq!(keep[0].quantity,1);
  for l in &original{
   let remainder:i32=keep.iter().filter(|x|x.line_id==l.line_id).map(|x|x.quantity).sum();
   let transfer:i32=moved.iter().filter(|x|x.line_id==l.line_id).map(|x|x.quantity).sum();
   assert_eq!(remainder+transfer,l.quantity);
  }
  assert_eq!(original[0].quantity,3);
 }
 #[test]fn split_rejects_foreign_duplicate_excess_or_allocation_exhaustion(){
  let original=[alloc(1,3),alloc(2,2)];
  for moved in [vec![alloc(9,1)],vec![alloc(1,1),alloc(1,1)],vec![alloc(1,0)],vec![alloc(1,4)],vec![alloc(1,3),alloc(2,2)]]{
   assert!(split_remaining(&original,&moved).is_err());
  }
  assert_eq!(original[0].quantity,3);assert_eq!(original[1].quantity,2);
 }
 #[test]fn reschedule_requires_current_version_preparing_group_and_different_date(){
  let mut g=group("delivery","preparing");let next=NaiveDate::from_ymd_opt(2027,1,2).unwrap();
  for parent in ["pending","confirmed"]{assert!(reschedule_allowed(parent,&g,&schedule(next,7)))}
  assert!(!reschedule_allowed("confirmed",&g,&schedule(g.slot,7)));
  assert!(!reschedule_allowed("confirmed",&g,&schedule(next,6)));
  assert!(!reschedule_allowed("cancelled",&g,&schedule(next,7)));
  g.status="in_transit".into();assert!(!reschedule_allowed("confirmed",&g,&schedule(next,7)));
 }
 #[test]fn delivery_and_pickup_have_distinct_valid_transitions_and_stale_guard(){
  let mut delivery=group("delivery","preparing");let mut pickup=group("pickup","preparing");
  assert!(fulfillment_transition_allowed("confirmed",&delivery,&change("in_transit",7)));
  assert!(!fulfillment_transition_allowed("confirmed",&delivery,&change("ready",7)));
  assert!(!fulfillment_transition_allowed("confirmed",&delivery,&change("completed",7)));
  assert!(fulfillment_transition_allowed("confirmed",&pickup,&change("ready",7)));
  assert!(!fulfillment_transition_allowed("confirmed",&pickup,&change("in_transit",7)));
  delivery.status="in_transit".into();pickup.status="ready".into();
  assert!(fulfillment_transition_allowed("confirmed",&delivery,&change("completed",7)));
  assert!(fulfillment_transition_allowed("confirmed",&pickup,&change("completed",7)));
  assert!(!fulfillment_transition_allowed("confirmed",&pickup,&change("completed",6)));
  for parent in ["delivered","cancelled"]{assert!(!fulfillment_transition_allowed(parent,&pickup,&change("completed",7)))}
 }
 #[test]fn support_requires_supported_intent_valid_input_and_existing_purchased_units(){
  for intent in ["damaged","missing","part","quality","warranty"]{assert!(support_input_valid(&case(intent,1,"  Thiếu  ")))}
  assert!(!support_input_valid(&case("exchange",1,"Synthetic")));
  assert!(!support_input_valid(&case("missing",0,"Synthetic")));
  assert!(!support_input_valid(&case("missing",1," é ")));
  assert!(support_item_allowed("delivered",Some(3),3));
  assert!(!support_item_allowed("delivered",Some(3),4));assert!(!support_item_allowed("delivered",None,1));
  assert!(!support_item_allowed("cancelled",Some(3),1));
 }
 #[test]fn missing_support_checks_active_group_while_other_intents_require_delivery(){
  assert!(!support_fulfillment_allowed("missing","confirmed",true));
  assert!(support_fulfillment_allowed("missing","confirmed",false));
  assert!(support_fulfillment_allowed("missing","delivered",false));
  for intent in ["damaged","part","quality","warranty"]{
   assert!(!support_fulfillment_allowed(intent,"confirmed",false));
   assert!(support_fulfillment_allowed(intent,"delivered",false));
  }
 }
}
