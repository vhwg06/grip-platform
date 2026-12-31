//! V1 discounts. Server-resolved prices only. Preview does not reserve or redeem a code.
use axum::{Json, Router, extract::{Path,State},routing::{get,post}};
use chrono::{DateTime,Utc};
use serde::{Deserialize,Serialize};
use sqlx::{FromRow,Postgres,Transaction,types::Json as DbJson};
use uuid::Uuid;
use crate::common::{App,Result,bad,conflict,notfound,text_in};

#[derive(Debug,Clone,Serialize,FromRow)]
pub struct Promotion{
 pub id:Uuid,pub name:String,pub kind:String,pub code:Option<String>,pub effect:String,pub value:i64,
 pub apply_to:String,pub target_ids:DbJson<Vec<String>>,pub minimum_vnd:i64,pub usage_limit:Option<i64>,
 pub usage_count:i64,pub active:bool,pub valid_from:Option<DateTime<Utc>>,pub valid_until:Option<DateTime<Utc>>
}
#[derive(Debug,Deserialize)]
pub struct Input{
 pub name:String,pub kind:String,pub code:Option<String>,pub effect:String,#[serde(default)]pub value:i64,
 pub apply_to:String,#[serde(default)]pub target_ids:Vec<String>,#[serde(default)]pub minimum_vnd:i64,pub usage_limit:Option<i64>,
 pub valid_from:Option<DateTime<Utc>>,pub valid_until:Option<DateTime<Utc>>,
}
#[derive(Debug,Clone,Serialize,Deserialize)]
pub struct PricedLine{
 pub product_id:String,pub variant_id:Option<String>,pub category:String,pub unit_price_vnd:i64,pub quantity:i32
}
#[derive(Debug,Clone,Serialize,Deserialize)]
pub struct Snapshot{pub id:Uuid,pub name:String,pub code:Option<String>,pub effect:String,pub value:i64,pub valid_until:Option<DateTime<Utc>>}
impl From<&Promotion> for Snapshot{fn from(p:&Promotion)->Self{Self{id:p.id,name:p.name.clone(),code:p.code.clone(),effect:p.effect.clone(),value:p.value,valid_until:p.valid_until}}}
#[derive(Debug,Clone,Serialize,Deserialize)]
pub struct QuoteLine{
 pub product_id:String,pub variant_id:Option<String>,pub quantity:i32,pub base_unit_vnd:i64,pub effective_unit_vnd:i64,
 pub automatic_vnd:i64,pub coupon_vnd:i64,pub automatic:Option<Snapshot>
}
#[derive(Debug,Clone,Serialize,Deserialize)]
pub struct Quote{
 pub regular_merchandise_vnd:i64,pub automatic_discount_vnd:i64,pub coupon_discount_vnd:i64,pub shipping_vnd:i64,
 pub shipping_discount_vnd:i64,pub total_vnd:i64,pub lines:Vec<QuoteLine>,pub coupon:Option<Snapshot>,pub coupon_error:Option<String>
}
const COLUMNS:&str="id,name,kind,code,effect,value,apply_to,target_ids,minimum_vnd,usage_limit,usage_count,active,valid_from,valid_until";
fn normal(code:&str)->String{code.trim().to_uppercase()}
fn scoped(p:&Promotion,l:&PricedLine)->bool{ match p.apply_to.as_str(){
 "all"=>true,"products"=>p.target_ids.contains(&l.product_id),"categories"=>p.target_ids.contains(&l.category),_=>false}}
fn validity(p:&Promotion,now:DateTime<Utc>)->Option<&'static str>{
 if !p.active{Some("INVALID_CODE")}else if p.valid_from.is_some_and(|d|now<d){Some("NOT_STARTED")}
 else if p.valid_until.is_some_and(|d|now>=d){Some("EXPIRED")}
 else if p.usage_limit.is_some_and(|n|p.usage_count>=n){Some("USAGE_LIMIT_REACHED")}else{None}}
fn discount(p:&Promotion,amount:i64)->i64{match p.effect.as_str(){
 "fixed"=>p.value.clamp(0,amount),"percent"=>((amount as i128*i128::from(p.value.clamp(0,100)))/100)as i64,_=>0}}
fn add(a:i64,b:i64)->Result<i64>{a.checked_add(b).ok_or_else(||bad("Tổng tiền vượt giới hạn."))}
fn mul(a:i64,b:i32)->Result<i64>{a.checked_mul(i64::from(b)).ok_or_else(||bad("Tổng tiền vượt giới hạn."))}
/// Only one automatic discount per line: use greatest saving, ties resolved by stable ID.
pub fn calculate(prices:&[PricedLine],shipping:i64,code:Option<&str>,promos:&[Promotion],now:DateTime<Utc>)->Result<Quote>{
 if prices.is_empty()||prices.len()>200||shipping<0||prices.iter().any(|l|l.quantity<1||l.quantity>999||l.unit_price_vnd<0){return Err(bad("Giỏ hàng không hợp lệ."));}
 let mut q=Quote{regular_merchandise_vnd:0,automatic_discount_vnd:0,coupon_discount_vnd:0,shipping_vnd:shipping,shipping_discount_vnd:0,total_vnd:0,lines:vec![],coupon:None,coupon_error:None};
 let mut eligible=vec![];
 for p in promos.iter().filter(|p|p.kind=="automatic"&&validity(p,now).is_none()){
   let total=prices.iter().filter(|l|scoped(p,l)).try_fold(0_i64,|acc,l|add(acc,mul(l.unit_price_vnd,l.quantity)?))?;
   if total>=p.minimum_vnd{eligible.push(p)}
 }
 for l in prices{
   let base=mul(l.unit_price_vnd,l.quantity)?; q.regular_merchandise_vnd=add(q.regular_merchandise_vnd,base)?;
   let best=eligible.iter().copied().filter(|p|scoped(p,l)).map(|p|(discount(p,l.unit_price_vnd),p))
     .filter(|(d,_)|*d>0).max_by(|(a,p),(b,t)|a.cmp(b).then_with(||t.id.cmp(&p.id)));
   let unit_save=best.map_or(0,|(d,_)|d);let saving=mul(unit_save,l.quantity)?;
   q.automatic_discount_vnd=add(q.automatic_discount_vnd,saving)?;
   q.lines.push(QuoteLine{product_id:l.product_id.clone(),variant_id:l.variant_id.clone(),quantity:l.quantity,
    base_unit_vnd:l.unit_price_vnd,effective_unit_vnd:l.unit_price_vnd-unit_save,automatic_vnd:saving,coupon_vnd:0,automatic:best.map(|(_,p)|p.into())});
 }
 if let Some(code)=code.filter(|s|!s.trim().is_empty()){
  let code=normal(code);let p=promos.iter().find(|p|p.kind=="coupon"&&p.code.as_deref()==Some(code.as_str()));
  if let Some(p)=p {
   if let Some(reason)=validity(p,now){q.coupon_error=Some(reason.into());}
   else{
    let mut eligible=vec![];let mut eligible_total=0_i64;
    for(i,l)in prices.iter().enumerate(){if scoped(p,l){let amount=mul(q.lines[i].effective_unit_vnd,l.quantity)?;eligible.push((i,amount));eligible_total=add(eligible_total,amount)?;}}
    if eligible.is_empty(){q.coupon_error=Some("NOT_APPLICABLE".into());}
    else if eligible_total<p.minimum_vnd{q.coupon_error=Some("MINIMUM_NOT_MET".into());}
    else{
      q.coupon=Some(p.into());
      if p.effect=="free_shipping"{q.shipping_discount_vnd=shipping;}
      else if eligible_total>0 {
        q.coupon_discount_vnd=discount(p,eligible_total);
        // Largest remainder in integer VND; allocations sum to the historical discount.
        let mut assigned=0; let mut remainder=Vec::with_capacity(eligible.len());
        for(i,amt)in eligible{let w=i128::from(q.coupon_discount_vnd)*i128::from(amt);
          let share=(w/i128::from(eligible_total)) as i64;q.lines[i].coupon_vnd=share;assigned+=share;
          remainder.push((std::cmp::Reverse(w%i128::from(eligible_total)),i));}
        remainder.sort_unstable();
        for(_,i)in remainder.into_iter().take((q.coupon_discount_vnd-assigned)as usize){q.lines[i].coupon_vnd+=1;}
      }
    }
   }
  }else{q.coupon_error=Some("INVALID_CODE".into());}
 }
 q.total_vnd=add(q.regular_merchandise_vnd-q.automatic_discount_vnd-q.coupon_discount_vnd,shipping-q.shipping_discount_vnd)?;
 Ok(q)
}
/// Re-evaluate inside the order transaction. Locks configuration and usage at time of purchase.
pub async fn evaluate(tx:&mut Transaction<'_,Postgres>,lines:&[PricedLine],shipping_vnd:i64,coupon_code:Option<&str>,lock_for_order:bool)->Result<Quote>{
 let sql=format!("SELECT {COLUMNS} FROM promotions WHERE (kind='automatic' AND active) OR (kind='coupon' AND code=$1) ORDER BY id {}",if lock_for_order{"FOR UPDATE"}else{""});
 let promos=sqlx::query_as::<_,Promotion>(&sql).bind(coupon_code.map(normal)).fetch_all(&mut **tx).await?;
 calculate(lines,shipping_vnd,coupon_code,&promos,Utc::now())
}
/// Call only after order insertion and inside that same transaction. A rollback restores all usage.
pub async fn record_order(tx:&mut Transaction<'_,Postgres>,order_id:Uuid,q:&Quote)->Result<()>{
 if q.coupon_error.is_some(){return Err(bad("Mã khuyến mãi không còn áp dụng được."));}
 let inserted=sqlx::query("INSERT INTO order_promotions(order_id,evidence) VALUES($1,$2) ON CONFLICT(order_id) DO NOTHING")
  .bind(order_id).bind(DbJson(q)).execute(&mut **tx).await?.rows_affected();
 if inserted==0{return Ok(())}
 if let Some(p)=&q.coupon {
  let changed=sqlx::query("UPDATE promotions SET usage_count=usage_count+1 WHERE id=$1 AND (usage_limit IS NULL OR usage_count<usage_limit)").bind(p.id).execute(&mut **tx).await?.rows_affected();
  if changed!=1{return Err(conflict("USAGE_LIMIT_REACHED"));}
  sqlx::query("INSERT INTO coupon_redemptions(order_id,promotion_id) VALUES($1,$2)").bind(order_id).bind(p.id).execute(&mut **tx).await?;
 }
 Ok(())
}
fn validate(i:&mut Input)->Result<()>{
 i.name=i.name.trim().to_owned(); i.code=i.code.as_deref().map(normal).filter(|s|!s.is_empty());
 if !text_in(&i.name,1,160)||!matches!(i.kind.as_str(),"coupon"|"automatic")||!matches!(i.apply_to.as_str(),"all"|"products"|"categories"){return Err(bad("Kiểm tra tên, loại và phạm vi khuyến mãi."));}
 if (i.kind=="coupon"&&i.code.as_deref().is_none_or(|c|!text_in(c,1,60)))||(i.kind=="automatic"&&(i.code.is_some()||i.usage_limit.is_some()||i.effect=="free_shipping")){return Err(bad("Cấu hình mã khuyến mãi không hợp lệ."));}
 if !match i.effect.as_str(){"percent"=>(1..=100).contains(&i.value),"fixed"=>i.value>0,"free_shipping"=>i.value==0,_=>false}{return Err(bad("Kiểm tra giá trị giảm."));}
 if i.minimum_vnd<0||i.usage_limit.is_some_and(|n|n<1)||i.valid_from.zip(i.valid_until).is_some_and(|(a,b)|a>=b){return Err(bad("Kiểm tra giới hạn sử dụng và thời gian áp dụng."));}
 i.target_ids.sort_unstable();i.target_ids.dedup();
 if i.target_ids.len()>500 || i.target_ids.iter().any(|s|!text_in(s,1,160)) || ((i.apply_to=="all")!=i.target_ids.is_empty()){return Err(bad("Kiểm tra sản phẩm hoặc danh mục đã chọn."));} Ok(())
}
async fn check_targets(app:&App,i:&Input)->Result<()>{
 if i.apply_to=="all"{return Ok(())}
 let sql=if i.apply_to=="products"{"SELECT COUNT(DISTINCT id) FROM products WHERE id=ANY($1)"}else{"SELECT COUNT(DISTINCT category) FROM products WHERE category=ANY($1)"};
 let found:i64=sqlx::query_scalar(sql).bind(&i.target_ids).fetch_one(&app.db).await?;
 if found!=i.target_ids.len() as i64{return Err(bad("Có sản phẩm hoặc danh mục không tồn tại."));} Ok(())
}
async fn all(State(a):State<App>)->Result<Json<Vec<Promotion>>>{Ok(Json(sqlx::query_as(&format!("SELECT {COLUMNS} FROM promotions ORDER BY created_at DESC,id")).fetch_all(&a.db).await?))}
async fn one(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Promotion>>{Ok(Json(sqlx::query_as(&format!("SELECT {COLUMNS} FROM promotions WHERE id=$1")).bind(id).fetch_one(&a.db).await?))}
async fn create(State(a):State<App>,Json(mut i):Json<Input>)->Result<Json<Promotion>>{
 validate(&mut i)?;check_targets(&a,&i).await?;let id=Uuid::new_v4();let sql=format!("INSERT INTO promotions(id,name,kind,code,effect,value,apply_to,target_ids,minimum_vnd,usage_limit,valid_from,valid_until) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12) RETURNING {COLUMNS}");
 Ok(Json(sqlx::query_as(&sql).bind(id).bind(i.name).bind(i.kind).bind(i.code).bind(i.effect).bind(i.value).bind(i.apply_to).bind(DbJson(i.target_ids)).bind(i.minimum_vnd).bind(i.usage_limit).bind(i.valid_from).bind(i.valid_until).fetch_one(&a.db).await?))}
async fn edit(State(a):State<App>,Path(id):Path<Uuid>,Json(mut i):Json<Input>)->Result<Json<Promotion>>{
 validate(&mut i)?;check_targets(&a,&i).await?;let sql=format!("UPDATE promotions SET name=$2,code=$4,effect=$5,value=$6,apply_to=$7,target_ids=$8,minimum_vnd=$9,usage_limit=$10,valid_from=$11,valid_until=$12 WHERE id=$1 AND kind=$3 AND NOT active AND (usage_count=0 OR code IS NOT DISTINCT FROM $4) AND ($10 IS NULL OR $10>=usage_count) RETURNING {COLUMNS}");
 let p=sqlx::query_as(&sql).bind(id).bind(i.name).bind(i.kind).bind(i.code).bind(i.effect).bind(i.value).bind(i.apply_to).bind(DbJson(i.target_ids)).bind(i.minimum_vnd).bind(i.usage_limit).bind(i.valid_from).bind(i.valid_until).fetch_optional(&a.db).await?;
 Ok(Json(p.ok_or_else(||conflict("Tắt khuyến mãi trước khi sửa và kiểm tra giới hạn sử dụng."))?))}
async fn toggle(a:App,id:Uuid,active:bool)->Result<Json<Promotion>>{Ok(Json(sqlx::query_as(&format!("UPDATE promotions SET active=$2 WHERE id=$1 RETURNING {COLUMNS}")).bind(id).bind(active).fetch_one(&a.db).await?))}
async fn activate(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Promotion>>{toggle(a,id,true).await}
async fn deactivate(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Promotion>>{toggle(a,id,false).await}
#[derive(Deserialize)]struct CartItem {product_id:String,variant_id:Option<String>,quantity:i32}
#[derive(Deserialize)]struct CartQuote {items:Vec<CartItem>,coupon_code:Option<String>}
async fn preview(State(a):State<App>,Json(payload):Json<CartQuote>)->Result<Json<serde_json::Value>>{
 if payload.items.is_empty()||payload.items.len()>100||payload.items.iter().any(|i|i.quantity<1||i.quantity>99){return Err(bad("Giỏ hàng không hợp lệ."));}
 let mut tx=a.db.begin().await?;let mut lines=vec![];
 for i in payload.items{
   let row:Option<(String,i64,String)>=sqlx::query_as("SELECT p.category,sv.price_vnd,sv.variant_id FROM products p JOIN sellable_variants sv ON sv.product_id=p.id WHERE p.status='published' AND sv.active AND p.id=$1 AND sv.variant_id=$2")
    .bind(&i.product_id).bind(i.variant_id.as_deref().ok_or_else(||bad("Cần chọn phiên bản sản phẩm."))?).fetch_optional(&mut *tx).await?;
   let(category,unit_price_vnd,variant_id)=row.ok_or_else(notfound)?;
   lines.push(PricedLine{product_id:i.product_id,variant_id:Some(variant_id),category,unit_price_vnd,quantity:i.quantity});
 }
 let q=evaluate(&mut tx,&lines,0,payload.coupon_code.as_deref(),false).await?;tx.commit().await?;
 let mut v=serde_json::json!(q);v["shipping_pending"]=true.into();Ok(Json(v))
}
#[derive(Deserialize)]struct CatalogPriceRequest{items:Vec<CatalogPriceItem>}
#[derive(Deserialize)]struct CatalogPriceItem{product_id:String,variant_id:String}
/// Independent qty=1 evaluations: cards never subsidize the threshold for other cards.
async fn catalog_prices(State(a):State<App>,Json(payload):Json<CatalogPriceRequest>)->Result<Json<serde_json::Value>>{
 if payload.items.len()>100{return Err(bad("Tối đa 100 sản phẩm mỗi lần."));}
 let mut tx=a.db.begin().await?;
 sqlx::query("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY").execute(&mut *tx).await?;
 let promos:Vec<Promotion>=sqlx::query_as(&format!("SELECT {COLUMNS} FROM promotions WHERE active AND kind='automatic' ORDER BY id")).fetch_all(&mut *tx).await?;
 let mut lines=vec![];let now=Utc::now();
 for i in payload.items{
  // A public offer may extend only the same sale-ready selection exposed by Catalog.
  let rate:Option<(String,i64)>=sqlx::query_as("SELECT p.category,v.price_vnd FROM products p JOIN catalog_public_ready_variants v ON v.product_id=p.id WHERE p.status='published' AND p.id=$1 AND v.variant_id=$2").bind(&i.product_id).bind(&i.variant_id).fetch_optional(&mut *tx).await?;
  if let Some((category,unit_price_vnd))=rate{let line=PricedLine{product_id:i.product_id,variant_id:Some(i.variant_id),category,unit_price_vnd,quantity:1};let quote=calculate(&[line],0,None,&promos,now)?;lines.extend(quote.lines);}
 }
 tx.commit().await?;Ok(Json(serde_json::json!({"lines":lines})))
}
pub fn public()->Router<App>{Router::new().route("/promotions/quote",post(preview)).route("/promotions/catalog-prices",post(catalog_prices))}
pub fn staff()->Router<App>{Router::new().route("/admin/promotions",get(all).post(create)).route("/admin/promotions/{id}",get(one).put(edit))
 .route("/admin/promotions/{id}/activate",post(activate)).route("/admin/promotions/{id}/deactivate",post(deactivate))}
#[cfg(test)]
mod tests{
 use super::*;
 fn mk(kind:&str,effect:&str,v:i64)->Promotion{Promotion{id:Uuid::new_v4(),name:"Ưu đãi".into(),kind:kind.into(),code:(kind=="coupon").then(||"DEMO".into()),effect:effect.into(),value:v,apply_to:"all".into(),target_ids:DbJson(vec![]),minimum_vnd:0,usage_limit:None,usage_count:0,active:true,valid_from:None,valid_until:None}}
 fn line(id:&str,v:i64,qty:i32)->PricedLine{PricedLine{product_id:id.into(),variant_id:Some("x".into()),category:"Gỗ".into(),unit_price_vnd:v,quantity:qty}}
 fn ok<T>(r:Result<T>)->T{r.unwrap_or_else(|e| panic!("{}: {}",e.0,e.1))}
 #[test]fn auto_then_coupon_and_sum_allocations(){let a=mk("automatic","percent",10);let c=mk("coupon","fixed",101);
 let q=ok(calculate(&[line("x",100,2),line("y",100,1)],30,Some("  dEmO "),&[a,c],Utc::now()));assert_eq!((q.regular_merchandise_vnd,q.automatic_discount_vnd,q.coupon_discount_vnd,q.total_vnd),(300,30,101,199));assert_eq!(q.lines.iter().map(|l|l.coupon_vnd).sum::<i64>(),101);}
 #[test]fn window_and_usage_reasons(){let now=Utc::now();let mut c=mk("coupon","percent",50);c.usage_limit=Some(1);c.usage_count=1;let l=[line("a",100,1)];
 assert_eq!(ok(calculate(&l,0,Some("demo"),&[c.clone()],now)).coupon_error.as_deref(),Some("USAGE_LIMIT_REACHED"));
 c.usage_count=0;c.valid_until=Some(now);assert_eq!(ok(calculate(&l,0,Some("demo"),&[c],now)).coupon_error.as_deref(),Some("EXPIRED"));}
 #[test]fn nonnegative_and_scoped_minimum(){let mut c=mk("coupon","fixed",9999);c.apply_to="products".into();c.target_ids=DbJson(vec!["x".into()]);c.minimum_vnd=201;
 let lines=[line("x",100,2),line("y",500,1)];
 assert_eq!(ok(calculate(&lines,10,Some("demo"),&[c.clone()],Utc::now())).coupon_error.as_deref(),Some("MINIMUM_NOT_MET"));
 c.minimum_vnd=200;let q=ok(calculate(&lines,10,Some("demo"),&[c],Utc::now()));assert_eq!(q.total_vnd,510);assert_eq!(q.lines[1].coupon_vnd,0);}
 #[test]fn free_shipping_does_not_rewrite_base(){let q=ok(calculate(&[line("x",100,1)],25,Some("demo"),&[mk("coupon","free_shipping",0)],Utc::now()));assert_eq!(q.lines[0].base_unit_vnd,100);assert_eq!(q.shipping_discount_vnd,25);assert_eq!(q.total_vnd,100);}
 #[test]fn unknown_code_and_no_match(){let lines=[line("x",90,1)];let mut c=mk("coupon","percent",15);c.apply_to="categories".into();c.target_ids=DbJson(vec!["Khác".into()]);
 assert_eq!(ok(calculate(&lines,0,Some("demo"),&[c],Utc::now())).coupon_error.as_deref(),Some("NOT_APPLICABLE"));assert_eq!(ok(calculate(&lines,0,Some("no"),&[],Utc::now())).coupon_error.as_deref(),Some("INVALID_CODE"));}
 #[test]fn overflow_rejected(){assert!(calculate(&[line("x",i64::MAX,2)],0,None,&[],Utc::now()).is_err());}
 // Deterministic SRS cases: PRO-I01/I02/I04/I05/I07, §§6–13. These exercise
 // the real calculator and authoring validator, not persistence or redemption.
 fn fixed_now()->DateTime<Utc>{DateTime::<Utc>::from_timestamp(1_700_000_000,0).unwrap()}
 fn input(kind:&str,effect:&str,value:i64)->Input{Input{name:"  Ưu đãi  ".into(),kind:kind.into(),code:(kind=="coupon").then(||"  demo-1  ".into()),effect:effect.into(),value,apply_to:"all".into(),target_ids:vec![],minimum_vnd:0,usage_limit:None,valid_from:None,valid_until:None}}

 #[test]fn automatic_best_saving_once_with_stable_ties_and_base_price(){
  let mut later=mk("automatic","percent",20);later.id=Uuid::from_u128(20);
  let mut earlier=mk("automatic","fixed",20);earlier.id=Uuid::from_u128(10);
  let mut weaker=mk("automatic","percent",10);weaker.id=Uuid::from_u128(1);
  let lines=[line("x",100,3)];
  for promos in [[later.clone(),weaker.clone(),earlier.clone()],[earlier.clone(),later.clone(),weaker.clone()]]{
   let q=ok(calculate(&lines,0,None,&promos,fixed_now()));
   assert_eq!((q.regular_merchandise_vnd,q.automatic_discount_vnd,q.total_vnd),(300,60,240));
   assert_eq!((q.lines[0].base_unit_vnd,q.lines[0].effective_unit_vnd),(100,80));
   assert_eq!(q.lines[0].automatic.as_ref().map(|p|p.id),Some(earlier.id));
   assert_eq!(lines[0].unit_price_vnd,100);
  }
 }
 #[test]fn validity_start_inclusive_end_exclusive_and_inactive_automatic(){
  let now=fixed_now();let mut c=mk("coupon","percent",50);c.valid_from=Some(now);c.valid_until=Some(now+chrono::Duration::seconds(1));
  let l=[line("x",100,1)];
  let before=ok(calculate(&l,0,Some(" demo "),&[c.clone()],now-chrono::Duration::seconds(1)));
  assert_eq!(before.coupon_error.as_deref(),Some("NOT_STARTED"));assert_eq!(before.total_vnd,100);
  let at=ok(calculate(&l,0,Some("DeMo"),&[c.clone()],now));assert_eq!(at.coupon_discount_vnd,50);assert!(at.coupon_error.is_none());
  let end=ok(calculate(&l,0,Some("DEMO"),&[c.clone()],now+chrono::Duration::seconds(1)));
  assert_eq!(end.coupon_error.as_deref(),Some("EXPIRED"));assert_eq!(end.total_vnd,100);
  c.active=false;assert_eq!(ok(calculate(&l,0,Some("demo"),&[c],now)).coupon_error.as_deref(),Some("INVALID_CODE"));
  let mut auto=mk("automatic","fixed",100);auto.active=false;
  let mut scheduled=mk("automatic","fixed",100);scheduled.valid_from=Some(now+chrono::Duration::seconds(1));
  let mut expired=mk("automatic","fixed",100);expired.valid_until=Some(now);
  assert_eq!(ok(calculate(&l,0,None,&[auto,scheduled,expired],now)).automatic_discount_vnd,0);
 }
 #[test]fn scoped_coupon_minimum_is_post_automatic_and_excludes_shipping(){
  let mut a=mk("automatic","percent",25);a.apply_to="products".into();a.target_ids=DbJson(vec!["x".into()]);
  let mut c=mk("coupon","percent",10);c.apply_to="categories".into();c.target_ids=DbJson(vec!["Gỗ".into()]);c.minimum_vnd=151;
  let mut other=line("y",500,1);other.category="Kim loại".into();
  let l=[line("x",100,2),other];
  let rejected=ok(calculate(&l,1000,Some("DEMO"),&[a.clone(),c.clone()],fixed_now()));
  assert_eq!(rejected.coupon_error.as_deref(),Some("MINIMUM_NOT_MET"));assert_eq!(rejected.coupon_discount_vnd,0);
  c.minimum_vnd=150;let q=ok(calculate(&l,1000,Some("DEMO"),&[a,c],fixed_now()));
  assert_eq!((q.automatic_discount_vnd,q.coupon_discount_vnd,q.total_vnd),(50,15,1635));
  assert_eq!(q.lines[0].coupon_vnd,15);assert_eq!(q.lines[1].coupon_vnd,0);
 }
 #[test]fn remainder_conserves_discount_with_repeated_equal_rows_and_zero_value(){
  let l=[line("same",100,1),line("same",100,1),line("zero",0,1)];
  let p=mk("coupon","fixed",1);let q=ok(calculate(&l,0,Some("DEMO"),&[p],fixed_now()));
  assert_eq!(q.lines.iter().map(|x|x.coupon_vnd).collect::<Vec<_>>(),vec![1,0,0]);
  assert_eq!(q.coupon_discount_vnd,1);assert_eq!(q.total_vnd,199);
  // Deterministic mixed basket conservation for every possible fixed amount.
  let l=[line("a",7,2),line("b",11,1),line("c",3,3)];
  for requested in 1..=40{
   let q=ok(calculate(&l,5,Some("DEMO"),&[mk("coupon","fixed",requested)],fixed_now()));
   let expected=requested.min(34);
   assert_eq!(q.coupon_discount_vnd,expected);assert_eq!(q.total_vnd,34-expected+5);
   assert_eq!(q.lines.iter().map(|x|x.coupon_vnd).sum::<i64>(),expected);
   assert!(q.lines.iter().all(|x|x.coupon_vnd>=0&&x.coupon_vnd<=x.effective_unit_vnd*i64::from(x.quantity)));
  }
 }
 #[test]fn free_shipping_uses_only_service_fee_and_eligible_merchandise(){
  let mut c=mk("coupon","free_shipping",0);c.minimum_vnd=101;
  let l=[line("x",100,1)];
  let rejected=ok(calculate(&l,1000,Some("DEMO"),&[c.clone()],fixed_now()));
  assert_eq!(rejected.coupon_error.as_deref(),Some("MINIMUM_NOT_MET"));assert_eq!(rejected.shipping_discount_vnd,0);
  c.minimum_vnd=100;
  for shipping in [0,25,1000]{
   let q=ok(calculate(&l,shipping,Some("DEMO"),&[c.clone()],fixed_now()));
   assert_eq!((q.shipping_discount_vnd,q.coupon_discount_vnd,q.total_vnd),(shipping,0,100));
  }
 }
 #[test]fn commercial_evidence_snapshot_does_not_follow_later_promotion_edit(){
  let mut c=mk("coupon","fixed",20);c.id=Uuid::from_u128(12);c.name="Before".into();
  let l=[line("x",100,1)];let old=ok(calculate(&l,5,Some("DEMO"),&[c.clone()],fixed_now()));
  let original=serde_json::to_value(&old).unwrap();
  c.name="After".into();c.value=40;c.valid_until=Some(fixed_now()+chrono::Duration::days(1));
  let current=ok(calculate(&l,5,Some("DEMO"),&[c],fixed_now()));
  assert_eq!(serde_json::to_value(&old).unwrap(),original);
  assert_eq!(old.coupon.as_ref().unwrap().name,"Before");assert_eq!(old.total_vnd,85);assert_eq!(current.total_vnd,65);
  assert_eq!(old.lines[0].coupon_vnd,20);assert_eq!(current.lines[0].coupon_vnd,40);
 }
 #[test]fn authoring_normalizes_code_name_and_deduplicates_exact_scope(){
  let mut i=input("coupon","percent",100);i.apply_to="products".into();i.target_ids=vec!["p-b".into(),"p-a".into(),"p-b".into()];
  assert!(validate(&mut i).is_ok());assert_eq!(i.name,"Ưu đãi");assert_eq!(i.code.as_deref(),Some("DEMO-1"));assert_eq!(i.target_ids,vec!["p-a","p-b"]);
  assert!(validate(&mut input("coupon","free_shipping",0)).is_ok());
  assert!(validate(&mut input("automatic","fixed",1)).is_ok());
 }
 #[test]fn authoring_rejects_unsupported_effect_and_invalid_configuration(){
  for (kind,effect,value) in [("coupon","percent",0),("coupon","percent",101),("coupon","fixed",0),("coupon","free_shipping",1),("automatic","free_shipping",0),("coupon","unknown",1),("unknown","fixed",1)]{
   assert!(validate(&mut input(kind,effect,value)).is_err(),"{kind}/{effect}/{value}");
  }
  let mut i=input("coupon","fixed",1);i.code=Some("  ".into());assert!(validate(&mut i).is_err());
  let mut i=input("automatic","fixed",1);i.code=Some("CODE".into());assert!(validate(&mut i).is_err());
  let mut i=input("automatic","fixed",1);i.usage_limit=Some(2);assert!(validate(&mut i).is_err());
  let mut i=input("coupon","fixed",1);i.usage_limit=Some(0);assert!(validate(&mut i).is_err());
  let mut i=input("coupon","fixed",1);i.minimum_vnd=-1;assert!(validate(&mut i).is_err());
  let mut i=input("coupon","fixed",1);i.valid_from=Some(fixed_now());i.valid_until=i.valid_from;assert!(validate(&mut i).is_err());
  let mut i=input("coupon","fixed",1);i.target_ids=vec!["p".into()];assert!(validate(&mut i).is_err());
  let mut i=input("coupon","fixed",1);i.apply_to="categories".into();assert!(validate(&mut i).is_err());
 }
 #[test]fn calculator_rejects_invalid_basket_and_total_overflow(){
  for l in [vec![],vec![line("x",-1,1)],vec![line("x",1,0)],vec![line("x",1,1000)],vec![line("x",1,1);201]]{
   assert!(calculate(&l,0,None,&[],fixed_now()).is_err());
  }
  assert!(calculate(&[line("x",1,1)],-1,None,&[],fixed_now()).is_err());
  assert!(calculate(&[line("x",i64::MAX,1),line("y",1,1)],0,None,&[],fixed_now()).is_err());
  assert!(calculate(&[line("x",i64::MAX,1)],1,None,&[],fixed_now()).is_err());
 }

}
