mod fulfillment_address;
use crate::{common::*,model::*};
use axum::{Extension,Json,extract::{Path,Query,State},http::{HeaderMap,StatusCode}};
use serde::{Deserialize,Serialize};
use serde_json::{json,Value};
use std::collections::BTreeMap;
use uuid::Uuid;
#[derive(Serialize,Deserialize)]#[serde(deny_unknown_fields)]pub struct RequestLine{product_id:String,variant_id:String,quantity:i32}
#[derive(Serialize,Deserialize)]#[serde(deny_unknown_fields)]pub struct NewOrder{items:Vec<RequestLine>,quote_id:Uuid,customer_name:String,phone:String,#[serde(default,skip_serializing_if="Option::is_none")]customer_email:Option<String>,#[serde(default)]delivery_address:String,payment_method:String,payment_attempt_id:Option<Uuid>,#[serde(default,skip_serializing_if="is_false")]handoff_revalidation_accepted:bool,#[serde(default)]note:String}
fn is_false(v:&bool)->bool{!*v}
/// A captured optional contact, not the account identity. Normalize only
/// whitespace around the address and domain case; retain mailbox case.
fn captured_email(value:Option<&str>)->Result<Option<String>>{
 let Some(raw)=value else{return Ok(None)};let address=raw.trim();
 if address.is_empty(){return Ok(None)}
 let invalid=||bad("Email người mua không hợp lệ.");
 let (local,domain)=address.split_once('@').ok_or_else(invalid)?;
 if address.len()>254||local.len()>64||local.is_empty()||local.starts_with('.')||local.ends_with('.')||local.contains("..")
  ||!local.bytes().all(|c|c.is_ascii_alphanumeric()||b".!#$%&'*+-/=?^_`{|}~".contains(&c))
  ||!domain.contains('.')||domain.split('.').any(|label|label.is_empty()||label.len()>63||label.starts_with('-')||label.ends_with('-')||!label.bytes().all(|c|c.is_ascii_alphanumeric()||c==b'-')){
  return Err(invalid())
 }
 Ok(Some(format!("{}@{}",local,domain.to_ascii_lowercase())))
}
#[derive(Deserialize)]pub struct NewReturn{line_id:Option<Uuid>,product_id:Option<String>,quantity:i32,reason:String}
#[derive(Deserialize)]pub struct Change{pub status:String}
fn query_order()->&'static str{"SELECT o.*,(o.status IN ('pending','confirmed') AND NOT EXISTS(SELECT 1 FROM order_fulfillments f WHERE f.order_id=o.id AND f.status NOT IN ('preparing','cancelled'))) AS can_cancel,
(o.status='delivered' AND EXISTS(SELECT 1 FROM jsonb_array_elements(o.items) x WHERE (x->>'quantity')::int >
 (SELECT coalesce(sum(r.quantity),0) FROM return_requests r WHERE r.order_id=o.id AND r.line_id=(x->>'line_id')::uuid AND r.status<>'rejected'))) AS can_return FROM orders o"}
fn prepare(b:&NewOrder)->Result<BTreeMap<(String,String),i32>>{
 // Keep the prior structural guard for recognizing an identical historical
 // request. The new phone validity check below gates ALL new transactions.
 if !text_in(&b.customer_name,1,120)||!text_in(&b.phone,6,32)||!text_in(&b.delivery_address,0,550)||!text_in(&b.note,0,1000)||!matches!(b.payment_method.as_str(),"cod"|"sandbox") || (b.payment_method=="cod"&&b.payment_attempt_id.is_some())||b.items.is_empty()||b.items.len()>100{return Err(bad("Kiểm tra thông tin giao hàng, thanh toán và giỏ hàng."))}
 let mut m=BTreeMap::new();for x in &b.items{if !valid_id(&x.product_id)||!valid_id(&x.variant_id)||!(1..=99).contains(&x.quantity){return Err(bad("Biến thể/số lượng không hợp lệ."));}
 if m.insert((x.product_id.clone(),x.variant_id.clone()),x.quantity).is_some(){return Err(bad("Trùng cấu hình trong giỏ."));}}Ok(m)
}
fn validate_new_buyer_phone(phone:&str)->Result<()>{
 if buyer_phone_valid(phone){Ok(())}else{Err(bad("Số điện thoại cần có từ 7 đến 18 chữ số, tối đa 24 ký tự, chỉ dùng chữ số, dấu cách hoặc dấu +."))}
}
fn replay_id(existing:Option<(Uuid,Option<Value>)>,body:&Value)->Result<Option<Uuid>>{
 match existing{
  None=>Ok(None),
  Some((id,input)) if input.as_ref()==Some(body)=>Ok(Some(id)),
  Some(_)=>Err(conflict("Khóa xác nhận đã dùng cho nội dung khác.")),
 }
}
pub async fn place(State(a):State<App>,Extension(s):Extension<Session>,h:HeaderMap,Json(mut b):Json<NewOrder>)->Result<(StatusCode,Json<Order>)>{
 b.customer_email=captured_email(b.customer_email.as_deref())?;
 let lines=prepare(&b)?;let key=h.get("idempotency-key").and_then(|v|v.to_str().ok()).filter(|s|(16..=120).contains(&s.len())&&s.bytes().all(|b|b.is_ascii_alphanumeric()||b"-_.".contains(&b))).ok_or_else(||bad("Thiếu khóa xác nhận đơn hợp lệ."))?;
 let body=serde_json::to_value(&b).expect("typed order JSON");
 if let Err(invalid)=validate_new_buyer_phone(&b.phone){
  // A previously accepted historical request may contain a now-invalid
  // phone. Preserve exact identical idempotent replay without a transaction,
  // write, stock/slot mutation or reconstructed snapshot. Owner/key and
  // exact stored input remain required; any new invalid order is refused.
  let existing=sqlx::query_as::<_,(Uuid,Option<Value>)>("SELECT id,request_body FROM orders WHERE owner_id=$1 AND idempotency_key=$2").bind(s.owner).bind(key).fetch_optional(&a.db).await?;
  if let Some(id)=replay_id(existing,&body)?{
   let o=sqlx::query_as::<_,Order>(&format!("{} WHERE o.id=$1 AND o.owner_id=$2",query_order())).bind(id).bind(s.owner).fetch_one(&a.db).await?;
   return Ok((StatusCode::OK,Json(o)))
  }
  return Err(invalid)
 }
 let mut tx=a.db.begin().await?;sqlx::query("SELECT pg_advisory_xact_lock(hashtextextended($1,0))").bind(format!("{}:{key}",s.owner)).execute(&mut *tx).await?;
 let existing=sqlx::query_as::<_,(Uuid,Option<Value>)>("SELECT id,request_body FROM orders WHERE owner_id=$1 AND idempotency_key=$2").bind(s.owner).bind(key).fetch_optional(&mut *tx).await?;
 if let Some(id)=replay_id(existing,&body)?{
 let o=sqlx::query_as::<_,Order>(&format!("{} WHERE o.id=$1",query_order())).bind(id).fetch_one(&mut *tx).await?;tx.commit().await?;return Ok((StatusCode::OK,Json(o)))}
 let mut snapshots=vec![];
 for ((product_id,variant_id),quantity) in lines{
 let row=sqlx::query_as::<_,(String,String,String,String,String,String,i64,i32)>("SELECT p.name,v.sku,v.label,v.finish,v.size_label,v.pack,v.price_vnd,i.qty FROM products p JOIN sellable_variants v ON v.product_id=p.id JOIN inventory i USING(product_id,variant_id) WHERE p.id=$1 AND v.variant_id=$2 AND p.status='published' AND v.active FOR UPDATE OF p,i FOR SHARE OF v")
 .bind(&product_id).bind(&variant_id).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Cấu hình không còn được bán."))?;
 if row.7<quantity{return Err(conflict("Cấu hình không còn đủ số lượng."));}
 sqlx::query("UPDATE inventory SET qty=qty-$3 WHERE product_id=$1 AND variant_id=$2").bind(&product_id).bind(&variant_id).bind(quantity).execute(&mut *tx).await?;
 sqlx::query("UPDATE products SET revision=revision+1 WHERE id=$1").bind(&product_id).execute(&mut *tx).await?;sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(&product_id).execute(&mut *tx).await?;
 let (pack,pack_details,variant_label)=crate::business::current_pack(&mut tx,&product_id,&variant_id).await?;
 snapshots.push(Line{pack_details,line_id:Uuid::new_v4(),product_id,variant_id,quantity,name:row.0,sku:row.1,variant_label,finish:row.3,size:row.4,pack,unit_price_vnd:row.6});
 }
 let settlement=crate::commerce_quote::consume(&mut tx,&a,&s,b.quote_id,&snapshots).await?;
 let revalidation=settlement.snapshot.pointer("/handoff/revalidation_required").and_then(Value::as_bool).unwrap_or(false);
 if revalidation&&!b.handoff_revalidation_accepted{return Err(conflict("Cần xác nhận điều kiện hiện tại khác báo giá đã chấp nhận."))}
 if b.handoff_revalidation_accepted&&settlement.snapshot["handoff"].is_null(){return Err(bad("Xác nhận thay đổi chỉ áp dụng cho báo giá doanh nghiệp."))}
 // Fulfillment method is authoritative from the consumed, revalidated quote.
 // A missing delivery address must roll back all reservations, including the
 // quote and inventory. Pickup never persists an invented delivery address.
 let delivery_address=fulfillment_address::accepted_address(settlement.snapshot.pointer("/fulfillment/method").and_then(Value::as_str),&b.delivery_address)
  .map_err(|e|match e{fulfillment_address::AddressError::MissingDelivery=>bad("Cần địa chỉ giao hàng."),fulfillment_address::AddressError::InvalidMethod=>conflict("Phương thức giao nhận không hợp lệ.")})?;
 if settlement.promotion.coupon_error.is_some(){return Err(conflict("Ưu đãi cần được xác nhận lại."))}
 let total=settlement.snapshot.get("total_vnd").and_then(Value::as_i64).filter(|v|*v>=0).ok_or_else(||conflict("Báo giá không hợp lệ."))?;
 let payment_attempt=if b.payment_method=="sandbox"{let attempt=b.payment_attempt_id.ok_or_else(||conflict("Thiếu xác nhận thanh toán."))?; crate::sandbox_payment::verify(&mut tx,s.owner,b.quote_id,attempt,total).await?;Some(attempt)}else{None};
 let mut checkout_snapshot=settlement.snapshot.clone();if revalidation{checkout_snapshot["handoff"]["revalidation_accepted"]=json!(true);}checkout_snapshot["payment"]=json!({"method":b.payment_method,"status":if payment_attempt.is_some(){"sandbox_authorized"}else{"cash_on_delivery"},"attempt_id":payment_attempt});
 let handoff=settlement.snapshot.pointer("/handoff/handoff_id").and_then(Value::as_str).and_then(|x|Uuid::parse_str(x).ok());
 let id=Uuid::new_v4();let code=format!("GR-{}",&id.simple().to_string()[..12].to_ascii_uppercase()); 
 sqlx::query("INSERT INTO orders(id,code,owner_id,idempotency_key,status,total_vnd,items,customer_name,phone,delivery_address,payment_method,note,request_body,checkout_snapshot,customer_email) VALUES($1,$2,$3,$4,'pending',$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)")
 .bind(id).bind(code).bind(s.owner).bind(key).bind(total).bind(sqlx::types::Json(&snapshots)).bind(b.customer_name.trim()).bind(b.phone.trim()).bind(delivery_address).bind(b.payment_method).bind(b.note.trim()).bind(body).bind(checkout_snapshot).bind(b.customer_email.as_deref()).execute(&mut *tx).await?;
 if let Some(attempt)=payment_attempt{crate::sandbox_payment::consume(&mut tx,attempt,id).await?;}crate::promotions::record_order(&mut tx,id,&settlement.promotion).await?;if let Some(h)=handoff{crate::business::mark_placed(&mut tx,h,id).await?;}
 sqlx::query("INSERT INTO order_events(order_id,status,actor) VALUES($1,'pending','customer')").bind(id).execute(&mut *tx).await?;
 let o=sqlx::query_as::<_,Order>(&format!("{} WHERE o.id=$1",query_order())).bind(id).fetch_one(&mut *tx).await?;tx.commit().await?;increment_catalog(&a).await;Ok((StatusCode::CREATED,Json(o)))
}
pub async fn mine(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Order>>>{Ok(Json(sqlx::query_as(&format!("{} WHERE o.owner_id=$1 ORDER BY o.created_at DESC,o.id DESC",query_order())).bind(s.owner).fetch_all(&a.db).await?))}

/// Additive bounded own-history contract; legacy array endpoint remains supported.
#[derive(Deserialize)]pub struct OrderPageQuery{limit:Option<String>,cursor:Option<String>}
#[derive(Serialize)]pub struct OrderPage{orders:Vec<Order>,next_cursor:Option<String>}
type HistoryKey=(chrono::DateTime<chrono::Utc>,Uuid);
fn history_limit(raw:Option<&str>)->Result<usize>{
 let limit=match raw{None=>10,Some(v)=>v.parse::<usize>().map_err(|_|bad("Kích thước trang đơn hàng không hợp lệ."))?};
 if !(1..=100).contains(&limit){return Err(bad("Kích thước trang đơn hàng không hợp lệ."))}
 Ok(limit)
}
fn history_cursor(raw:Option<&str>)->Result<Option<HistoryKey>>{
 let Some(value)=raw else{return Ok(None)};
 let invalid=||bad("Trang tiếp theo của đơn hàng không hợp lệ.");
 if value.len()>100{return Err(invalid())}
 let (date,id)=value.split_once('~').ok_or_else(invalid)?;
 let at=chrono::DateTime::parse_from_rfc3339(date).map_err(|_|invalid())?.with_timezone(&chrono::Utc);
 let id=Uuid::parse_str(id).map_err(|_|invalid())?;
 Ok(Some((at,id)))
}
fn history_page<T>(mut rows:Vec<T>,limit:usize,key:impl Fn(&T)->HistoryKey)->(Vec<T>,Option<String>){
 let more=rows.len()>limit;
 rows.truncate(limit);
 let next=if more{rows.last().map(|row|{let(at,id)=key(row);format!("{}~{}",at.to_rfc3339(),id)})}else{None};
 (rows,next)
}
pub async fn mine_page(State(a):State<App>,Extension(s):Extension<Session>,Query(q):Query<OrderPageQuery>)->Result<Json<OrderPage>>{
 let limit=history_limit(q.limit.as_deref())?;
 let cursor=history_cursor(q.cursor.as_deref())?;
 // Both queries apply the existing owner boundary. A cursor is a position,
 // never permission to read another customer's order.
 let rows:Vec<Order>=if let Some((created,id))=cursor{
  sqlx::query_as(&format!("{} WHERE o.owner_id=$1 AND (o.created_at,o.id)<($2,$3) ORDER BY o.created_at DESC,o.id DESC LIMIT $4",query_order())).bind(s.owner).bind(created).bind(id).bind((limit+1) as i64).fetch_all(&a.db).await?
 }else{
  sqlx::query_as(&format!("{} WHERE o.owner_id=$1 ORDER BY o.created_at DESC,o.id DESC LIMIT $2",query_order())).bind(s.owner).bind((limit+1) as i64).fetch_all(&a.db).await?
 };
 let (orders,next_cursor)=history_page(rows,limit,|o|(o.created_at,o.id));Ok(Json(OrderPage{orders,next_cursor}))
}
#[cfg(test)]
mod history_page_tests{
 use super::*;
 fn key(t:i64,id:u128)->HistoryKey{(chrono::DateTime::from_timestamp_micros(t).unwrap(),Uuid::from_u128(id))}
 #[test]fn bounded_limit_and_cursor_validation(){
  assert_eq!(history_limit(None).ok(),Some(10));assert_eq!(history_limit(Some("1")).ok(),Some(1));assert_eq!(history_limit(Some("100")).ok(),Some(100));
  for bad in ["0","101","-1","bad",""]{assert!(history_limit(Some(bad)).is_err())}
  for bad in ["bad","2026-12-28T08:00:00Z~bad","~00000000-0000-0000-0000-000000000001",""]{assert!(history_cursor(Some(bad)).is_err())}
  assert!(history_cursor(None).ok().flatten().is_none());
 }
 #[test]fn page_boundary_retains_timestamp_precision_and_tie_key(){
  // Pure dummy ordering, no records created. SQL uses the same strict tuple ordering.
  let rows=vec![key(1000001,5),key(1000001,4),key(1000001,3),key(1000000,9)];
  let (first,next)=history_page(rows[..3].to_vec(),2,|v|*v);
  assert_eq!(first,rows[..2]);let cursor=history_cursor(next.as_deref()).ok().flatten().unwrap();assert_eq!(cursor,rows[1]);
  let remainder=rows.iter().copied().filter(|v|*v<cursor).collect();
  let (last,next)=history_page(remainder,2,|v|*v);assert_eq!(last,rows[2..]);assert!(next.is_none());
  let (none,next)=history_page(Vec::<HistoryKey>::new(),2,|v|*v);assert!(none.is_empty()&&next.is_none());
 }
}

pub async fn detail(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Order>>{Ok(Json(sqlx::query_as(&format!("{} WHERE o.id=$1 AND o.owner_id=$2",query_order())).bind(id).bind(s.owner).fetch_one(&a.db).await?))}
pub async fn staff_orders(State(a):State<App>)->Result<Json<Vec<Order>>>{Ok(Json(sqlx::query_as(&format!("{} ORDER BY created_at DESC",query_order())).fetch_all(&a.db).await?))}
async fn transition(a:&App,id:Uuid,owner:Option<Uuid>,to:&str,actor:&str)->Result<Json<Order>>{
 let mut tx=a.db.begin().await?;
 let (current,lines)=sqlx::query_as::<_,(String,sqlx::types::Json<Vec<Line>>)>("SELECT status,items FROM orders WHERE id=$1 AND ($2::uuid IS NULL OR owner_id=$2) FOR UPDATE")
 .bind(id).bind(owner).fetch_one(&mut *tx).await?;
 if !matches!((current.as_str(),to),("pending","confirmed")|("confirmed","shipping")|("shipping","delivered")|("pending"|"confirmed","cancelled")){return Err(conflict("Trạng thái đơn hàng đã thay đổi hoặc thao tác không hợp lệ."))}
 if to=="cancelled"{if sqlx::query_scalar::<_,String>("SELECT status FROM order_fulfillments WHERE order_id=$1 ORDER BY id FOR UPDATE").bind(id).fetch_all(&mut *tx).await?.iter().any(|s|s!="preparing" && s!="cancelled"){return Err(conflict("Đã bắt đầu thực hiện đơn; không thể huỷ."))}for line in &lines.0{sqlx::query("UPDATE products SET revision=revision+1 WHERE id=$1").bind(&line.product_id).execute(&mut *tx).await?;sqlx::query("UPDATE catalog_model_schema SET revision=revision+1 WHERE product_id=$1").bind(&line.product_id).execute(&mut *tx).await?;sqlx::query("UPDATE inventory SET qty=qty+$3 WHERE product_id=$1 AND variant_id=$2").bind(&line.product_id).bind(&line.variant_id).bind(line.quantity).execute(&mut *tx).await?;}}
 sqlx::query("UPDATE orders SET status=$2 WHERE id=$1").bind(id).bind(to).execute(&mut *tx).await?;sqlx::query("INSERT INTO order_events(order_id,status,actor) VALUES($1,$2,$3)").bind(id).bind(to).bind(actor).execute(&mut *tx).await?;
 let o=sqlx::query_as(&format!("{} WHERE o.id=$1",query_order())).bind(id).fetch_one(&mut *tx).await?;tx.commit().await?;if to=="cancelled"{increment_catalog(a).await;}Ok(Json(o))
}
pub async fn cancel(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Order>>{transition(&a,id,Some(s.owner),"cancelled","customer").await}
pub async fn staff_transition(State(a):State<App>,Extension(st):Extension<Staff>,Path(id):Path<Uuid>,Json(body):Json<Change>)->Result<Json<Order>>{transition(&a,id,None,&body.status,&st.actor_id).await}
fn return_input_valid(body:&NewReturn)->bool{text_in(&body.reason,2,1000)&&(1..=99).contains(&body.quantity)}
fn return_line<'a>(lines:&'a[Line],body:&NewReturn)->Result<&'a Line>{
 let mut candidates=lines.iter().filter(|l|body.line_id.map_or_else(||body.product_id.as_deref()==Some(&l.product_id),|id|id==l.line_id));
 let line=candidates.next().ok_or_else(||bad("Dòng sản phẩm không có trong đơn."))?;
 if candidates.next().is_some(){return Err(bad("Vui lòng chọn đúng dòng sản phẩm."))}
 Ok(line)
}
fn return_quantity_allowed(purchased:i32,used:i64,requested:i32)->bool{
 used>=0&&requested>0&&used.checked_add(i64::from(requested)).is_some_and(|q|q<=i64::from(purchased))
}
pub async fn submit_return(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(body):Json<NewReturn>)->Result<(StatusCode,Json<Return>)>{
 if !return_input_valid(&body){return Err(bad("Vui lòng kiểm tra lý do và số lượng."))}
 let mut tx=a.db.begin().await?;let (status,lines)=sqlx::query_as::<_,(String,sqlx::types::Json<Vec<Line>>)>("SELECT status,items FROM orders WHERE id=$1 AND owner_id=$2 FOR UPDATE")
 .bind(id).bind(s.owner).fetch_one(&mut *tx).await?;if status!="delivered"{return Err(conflict("Đơn hàng chưa đủ điều kiện trả hàng."))}
 let line=return_line(&lines.0,&body)?;
 let used:i64=sqlx::query_scalar("SELECT coalesce(sum(quantity),0) FROM return_requests WHERE order_id=$1 AND line_id=$2 AND status<>'rejected'").bind(id).bind(line.line_id).fetch_one(&mut *tx).await?;if !return_quantity_allowed(line.quantity,used,body.quantity){return Err(conflict("Số lượng trả vượt số lượng đủ điều kiện."))}
 let r=sqlx::query_as("INSERT INTO return_requests(id,order_id,product_id,line_id,quantity,reason) VALUES($1,$2,$3,$4,$5,$6) RETURNING *").bind(Uuid::new_v4()).bind(id).bind(&line.product_id).bind(line.line_id).bind(body.quantity).bind(body.reason.trim()).fetch_one(&mut *tx).await?;tx.commit().await?;Ok((StatusCode::CREATED,Json(r)))
}
pub async fn returns(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Return>>>{Ok(Json(sqlx::query_as("SELECT r.* FROM return_requests r JOIN orders o ON o.id=r.order_id WHERE o.owner_id=$1 ORDER BY r.created_at DESC").bind(s.owner).fetch_all(&a.db).await?))}
pub async fn staff_returns(State(a):State<App>)->Result<Json<Vec<Return>>>{Ok(Json(sqlx::query_as("SELECT * FROM return_requests ORDER BY created_at DESC").fetch_all(&a.db).await?))}
pub async fn update_return(State(a):State<App>,Path(id):Path<Uuid>,Json(body):Json<Change>)->Result<Json<Return>>{
 let to=body.status;let from=match to.as_str(){"approved"|"rejected"=>"requested","received"=>"approved",_=>return Err(bad("Trạng thái yêu cầu không hợp lệ."))};
 Ok(Json(sqlx::query_as("UPDATE return_requests SET status=$3 WHERE id=$1 AND status=$2 RETURNING *").bind(id).bind(from).bind(to).fetch_optional(&a.db).await?.ok_or_else(||conflict("Yêu cầu không đủ điều kiện thay đổi."))?))}
pub async fn review_purchase(app:&App,owner:Uuid,product:&str)->Result<Option<Uuid>>{Ok(sqlx::query_scalar("SELECT id FROM orders WHERE owner_id=$1 AND status='delivered' AND items @> $2::jsonb ORDER BY created_at DESC LIMIT 1").bind(owner).bind(json!([{"product_id":product}])).fetch_optional(&app.db).await?)}


#[cfg(test)]
mod email_snapshot_tests {
 use super::*;
 #[test]
 fn optional_email_is_normalized_without_inference() {
  assert_eq!(captured_email(None).ok().unwrap(),None);
  assert_eq!(captured_email(Some("  ")).ok().unwrap(),None);
  assert_eq!(captured_email(Some("  QA+Case@EXAMPLE.TEST  ")).ok().unwrap().as_deref(),Some("QA+Case@example.test"));
 }
 #[test]
 fn rejects_invalid_email_before_consuming_checkout() {
  for value in ["not-email","x@@example.test","x@.test","x@example.","x@y","x..y@example.test","x@-example.test","x@example..test","x y@example.test","x@exa_mple.test","x\0@example.test"] {
   assert!(captured_email(Some(value)).is_err(),"{value}");
  }
  assert!(captured_email(Some(&format!("{}@example.test","x".repeat(65)))).is_err());
 }
 #[test]
 fn omitted_email_does_not_change_legacy_idempotency_payload() {
  let raw=json!({"items":[],"quote_id":"00000000-0000-0000-0000-000000000001","customer_name":"Synthetic QA","phone":"0900000000","delivery_address":"","payment_method":"cod","payment_attempt_id":null,"note":""});
  let b:NewOrder=serde_json::from_value(raw.clone()).unwrap();
  assert_eq!(serde_json::to_value(b).unwrap(),raw);
 }
}

#[cfg(test)]
mod buyer_phone_prepare_tests {
 use super::*;
 #[test]fn new_contact_guard_rejects_invalid_without_any_transaction(){
  // Pure dummy DTO only; never invokes place, a database, or any order endpoint.
  let mut raw=json!({"items":[{"product_id":"dummy","variant_id":"dummy","quantity":1}],"quote_id":"00000000-0000-0000-0000-000000000001","customer_name":"Synthetic QA","phone":"+84 900 123 456","payment_method":"cod"});
  let good:NewOrder=serde_json::from_value(raw.clone()).unwrap();
  assert_eq!(prepare(&good).ok().unwrap().len(),1);
  assert!(validate_new_buyer_phone(&good.phone).is_ok());
  assert_eq!(good.phone,"+84 900 123 456");
  let body=serde_json::to_value(&good).unwrap();assert_eq!(body["phone"],raw["phone"]);
  for value in ["090123","   +   ","1234567spam","1234567890123456789"]{
   raw["phone"]=json!(value);let bad:NewOrder=serde_json::from_value(raw.clone()).unwrap();
   let err=validate_new_buyer_phone(&bad.phone).err().expect("reject invalid new contact before transaction");
   assert_eq!(err.0,StatusCode::UNPROCESSABLE_ENTITY);
  }
 }
 #[test]fn identical_legacy_replay_only_pure_comparison(){
  let id=Uuid::from_u128(42);
  let old=json!({"phone":"090123","note":"dummy"});let changed=json!({"phone":"090123","note":"different"});
  assert!(validate_new_buyer_phone("090123").is_err());
  assert_eq!(replay_id(None,&old).ok().unwrap(),None);
  assert_eq!(replay_id(Some((id,Some(old.clone()))),&old).ok().unwrap(),Some(id));
  assert_eq!(replay_id(Some((id,Some(old))),&changed).err().unwrap().0,StatusCode::CONFLICT);
  assert_eq!(replay_id(Some((id,None)),&changed).err().unwrap().0,StatusCode::CONFLICT);
 }

}


#[cfg(test)]
mod exact_order_and_return_tests{
 use super::*;
 fn dto(items:Value)->NewOrder{
  serde_json::from_value(json!({"items":items,"quote_id":Uuid::from_u128(1),"customer_name":"Synthetic","phone":"0900000000","payment_method":"cod"})).unwrap()
 }
 fn line(id:u128,product:&str,variant:&str,quantity:i32)->Line{
  Line{line_id:Uuid::from_u128(id),product_id:product.into(),variant_id:variant.into(),sku:variant.into(),name:"Synthetic".into(),variant_label:"Choice".into(),finish:String::new(),size:String::new(),pack:"Pack 6".into(),pack_details:Some(json!({"quantity":6})),quantity,unit_price_vnd:100}
 }
 fn returning(line_id:Option<Uuid>,product_id:Option<&str>,quantity:i32,reason:&str)->NewReturn{
  NewReturn{line_id,product_id:product_id.map(str::to_owned),quantity,reason:reason.into()}
 }

 #[test]fn request_distinguishes_variants_and_preserves_selling_unit_quantity(){
  let b=dto(json!([{"product_id":"chair","variant_id":"red","quantity":99},{"product_id":"chair","variant_id":"blue","quantity":1}]));
  let m=prepare(&b).ok().unwrap();
  assert_eq!(m.len(),2);assert_eq!(m.get(&("chair".to_owned(),"red".to_owned())),Some(&99));assert_eq!(m.get(&("chair".to_owned(),"blue".to_owned())),Some(&1));
 }
 #[test]fn request_rejects_duplicate_selection_invalid_quantity_and_wrong_tender_shape(){
  let l=json!({"product_id":"chair","variant_id":"red","quantity":1});
  assert!(prepare(&dto(json!([l.clone(),l.clone()]))).is_err());
  for quantity in [0,100,-1]{assert!(prepare(&dto(json!([{"product_id":"chair","variant_id":"red","quantity":quantity}]))).is_err());}
  assert!(prepare(&dto(json!([]))).is_err());
  let mut b=dto(json!([l.clone()]));b.payment_attempt_id=Some(Uuid::from_u128(2));assert!(prepare(&b).is_err());
  b.payment_method="unsupported".into();b.payment_attempt_id=None;assert!(prepare(&b).is_err());
 }
 #[test]fn order_wire_contract_does_not_accept_client_commercial_total(){
  let b=dto(json!([{"product_id":"chair","variant_id":"red","quantity":1}]));
  let mut raw=serde_json::to_value(b).unwrap();raw["total_vnd"]=json!(1);
  assert!(serde_json::from_value::<NewOrder>(raw).is_err());
  let b=dto(json!([{"product_id":"chair","variant_id":"red","quantity":1}]));
  let mut raw=serde_json::to_value(b).unwrap();raw["items"][0]["unit_price_vnd"]=json!(1);
  assert!(serde_json::from_value::<NewOrder>(raw).is_err());
 }
 #[test]fn return_exact_line_ref_wins_and_legacy_product_must_be_unique(){
  let lines=[line(1,"chair","red",2),line(2,"chair","blue",3),line(3,"desk","natural",1)];
  let b=returning(Some(Uuid::from_u128(2)),Some("desk"),1,"Damaged");
  assert_eq!(return_line(&lines,&b).ok().unwrap().line_id,Uuid::from_u128(2));
  assert!(return_line(&lines,&returning(None,Some("chair"),1,"Damaged")).is_err());
  assert_eq!(return_line(&lines,&returning(None,Some("desk"),1,"Damaged")).ok().unwrap().line_id,Uuid::from_u128(3));
  assert!(return_line(&lines,&returning(Some(Uuid::from_u128(9)),Some("desk"),1,"Damaged")).is_err());
 }
 #[test]fn return_quantity_is_remaining_purchased_units_not_pack_pieces(){
  let l=line(1,"chair","red",3);
  assert!(return_quantity_allowed(l.quantity,2,1));
  assert!(!return_quantity_allowed(l.quantity,2,2));assert!(!return_quantity_allowed(l.quantity,3,1));
  assert!(!return_quantity_allowed(l.quantity,0,18));assert!(!return_quantity_allowed(l.quantity,-1,1));assert!(!return_quantity_allowed(l.quantity,i64::MAX,1));
 }
 #[test]fn return_reason_and_quantity_validate_trimmed_unicode_not_bytes(){
  assert!(return_input_valid(&returning(Some(Uuid::from_u128(1)),None,99,"  lỗi  ")));
  for (quantity,reason) in [(0,"valid"),(100,"valid"),(1," é "),(1,"a\0b"),(1,"  ")]{assert!(!return_input_valid(&returning(None,Some("chair"),quantity,reason)));}
  assert!(!return_input_valid(&returning(None,Some("chair"),1,&"é".repeat(1001))));
 }
}
