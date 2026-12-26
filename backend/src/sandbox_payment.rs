//! Explicit test-only payment provider. No card, bank, wallet or external gateway data is accepted.
use crate::common::*;
use axum::{Router,Extension,Json,extract::State,routing::{get,post},http::StatusCode};
use chrono::{DateTime,Utc};
use serde::Deserialize;
use serde_json::{json,Value};
use sqlx::{Postgres,Transaction};
use uuid::Uuid;
fn enabled()->bool{std::env::var("GRIP_SANDBOX_TENDER").is_ok_and(|x|x=="true")}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]
struct Attempt{quote_id:Uuid,outcome:String}
async fn methods()->Json<Value>{
 let mut methods=vec![json!({"id":"cod","label":"Thanh toán khi nhận hàng"})];
 if enabled(){methods.push(json!({"id":"sandbox","label":"Thanh toán mô phỏng (QA, không thu tiền)"}));}
 Json(json!({"methods":methods}))
}
async fn attempt(State(a):State<App>,Extension(s):Extension<Session>,Json(req):Json<Attempt>)->Result<(StatusCode,Json<Value>)>{
 if !enabled(){return Err(notfound())}
 let status=match req.outcome.as_str(){"approve"=>"authorized","decline"=>"declined",_=>return Err(bad("Chỉ hỗ trợ kết quả mô phỏng hợp lệ."))};
 limit(&a,format!("grip:sandbox-tender:{}",s.owner),30,60).await?;
 let mut tx=a.db.begin().await?;
 let (amount,expires):(i64,DateTime<Utc>)=sqlx::query_as("SELECT (snapshot->>'total_vnd')::bigint,expires_at FROM checkout_quotes WHERE id=$1 AND owner_id=$2 AND NOT consumed AND expires_at>now() FOR SHARE").bind(req.quote_id).bind(s.owner).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Báo giá không hợp lệ hoặc đã hết hạn."))?;
 let id=Uuid::new_v4();
 sqlx::query("INSERT INTO sandbox_payment_attempts(id,quote_id,owner_id,amount_vnd,status,expires_at) VALUES($1,$2,$3,$4,$5,$6)").bind(id).bind(req.quote_id).bind(s.owner).bind(amount).bind(status).bind(expires).execute(&mut *tx).await?;
 tx.commit().await?;Ok((StatusCode::CREATED,Json(json!({"id":id,"status":status,"expires_at":expires,"amount_vnd":amount,"quote_id":req.quote_id}))))
}
pub async fn verify(tx:&mut Transaction<'_,Postgres>,owner:Uuid,quote:Uuid,attempt:Uuid,amount:i64)->Result<()>{
 if !enabled(){return Err(conflict("Thanh toán mô phỏng đã bị tắt."))}
 let good:Option<Uuid>=sqlx::query_scalar("SELECT id FROM sandbox_payment_attempts WHERE id=$1 AND owner_id=$2 AND quote_id=$3 AND amount_vnd=$4 AND status='authorized' AND expires_at>now() FOR UPDATE").bind(attempt).bind(owner).bind(quote).bind(amount).fetch_optional(&mut **tx).await?;
 if good.is_none(){return Err(conflict("Thanh toán chưa được xác nhận hoặc không hợp lệ."))}Ok(())
}
pub async fn consume(tx:&mut Transaction<'_,Postgres>,attempt:Uuid,order:Uuid)->Result<()>{
 let changed=sqlx::query("UPDATE sandbox_payment_attempts SET status='consumed',order_id=$2 WHERE id=$1 AND status='authorized'").bind(attempt).bind(order).execute(&mut **tx).await?.rows_affected();
 if changed!=1{return Err(conflict("Lần thanh toán đã được sử dụng."))}Ok(())
}
pub fn customer()->Router<App>{Router::new().route("/checkout/payment-methods",get(methods)).route("/checkout/payment-attempts",post(attempt))}
