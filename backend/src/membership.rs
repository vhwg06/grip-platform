//! Membership is intentionally independent from platform staff identity and Account profile updates.
use crate::common::{App,Result,Session,require_member,bad,notfound,conflict,email_ok,text_in,Error};
use axum::{Router,Json,Extension,extract::{Path,State},routing::{get,post,patch},http::StatusCode};
use serde::{Serialize,Deserialize};
use serde_json::{json,Value};
use sqlx::{FromRow,Transaction,Postgres};
use uuid::Uuid;
use chrono::{DateTime,Utc};
#[derive(Serialize,FromRow)]
struct Business{id:Uuid,name:String,status:String,role:String}
#[derive(Serialize,FromRow)]
struct Member{account_id:Uuid,display_name:String,role:String}
#[derive(Serialize,FromRow)]
struct Invite{id:Uuid,business_id:Uuid,business_name:String,email:String,role:String,status:String,expires_at:DateTime<Utc>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Name{name:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Role{role:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct InviteIn{email:String,role:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Decision{accept:bool}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Transfer{account_id:Uuid,confirm:bool}

fn denied()->Error{Error(StatusCode::FORBIDDEN,"Vai trò hiện tại không cho phép thao tác này.")}
fn role_ok(role:&str)->bool{matches!(role,"admin"|"member")}
fn must_manage(role:&str)->Result<()>{if matches!(role,"owner"|"admin"){Ok(())}else{Err(denied())}}

pub fn customer()->Router<App>{Router::new()
 .route("/membership/businesses",get(my_businesses).post(create))
 .route("/membership/businesses/{id}",get(detail).patch(rename))
 .route("/membership/businesses/{id}/deactivate",post(deactivate))
 .route("/membership/businesses/{id}/transfer",post(transfer))
 .route("/membership/businesses/{id}/members/{member}",patch(role).delete(remove))
 .route("/membership/businesses/{id}/invitations",post(invite))
 .route("/membership/invitations",get(inbox))
 .route("/membership/invitations/{id}",post(resolve_invite))}
pub fn public()->Router<App>{Router::new()}
pub fn staff()->Router<App>{Router::new().route("/admin/membership/businesses",get(staff_list)).route("/admin/membership/businesses/{id}",get(staff_detail))}

pub async fn checkout_context(tx:&mut Transaction<'_,Postgres>,account:Uuid,business:Uuid)->Result<Value>{
 let (name,role):(String,String)=sqlx::query_as("SELECT b.name,m.role FROM businesses b JOIN business_members m ON m.business_id=b.id WHERE b.id=$1 AND m.account_id=$2 AND b.status='active' AND m.status='active' FOR SHARE OF b,m")
 .bind(business).bind(account).fetch_optional(&mut **tx).await?.ok_or_else(denied)?;
 Ok(json!({"business_id":business,"business_name":name,"account_id":account,"role":role}))
}
pub async fn active_context(app:&App,account:Uuid,business:Uuid)->Result<()>{
 let mut tx=app.db.begin().await?;checkout_context(&mut tx,account,business).await?;tx.commit().await?;Ok(())
}
// Lock business first, then member: all changes to one business serialize in this order.
async fn locked(tx:&mut Transaction<'_,Postgres>,id:Uuid,user:Uuid)->Result<String>{
 let status:String=sqlx::query_scalar("SELECT status FROM businesses WHERE id=$1 FOR UPDATE").bind(id).fetch_optional(&mut **tx).await?.ok_or_else(notfound)?;
 let role:String=sqlx::query_scalar("SELECT role FROM business_members WHERE business_id=$1 AND account_id=$2 AND status='active'").bind(id).bind(user).fetch_optional(&mut **tx).await?.ok_or_else(notfound)?;
 if status!="active"{return Err(conflict("Doanh nghiệp không hoạt động."))}Ok(role)
}
async fn my_businesses(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Business>>>{let user=require_member(&s)?;
 Ok(Json(sqlx::query_as("SELECT b.id,b.name,b.status,m.role FROM business_members m JOIN businesses b ON b.id=m.business_id WHERE m.account_id=$1 AND m.status='active' ORDER BY b.created_at,b.id")
 .bind(user).fetch_all(&a.db).await?))}
async fn create(State(a):State<App>,Extension(s):Extension<Session>,Json(n):Json<Name>)->Result<(StatusCode,Json<Business>)>{
 let user=require_member(&s)?;if !text_in(&n.name,1,180){return Err(bad("Tên doanh nghiệp chưa hợp lệ."))}let id=Uuid::new_v4();let mut tx=a.db.begin().await?;
 sqlx::query("INSERT INTO businesses(id,name) VALUES($1,$2)").bind(id).bind(n.name.trim()).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO business_members(business_id,account_id,role) VALUES($1,$2,'owner')").bind(id).bind(user).execute(&mut *tx).await?;tx.commit().await?;
 Ok((StatusCode::CREATED,Json(Business{id,name:n.name.trim().into(),status:"active".into(),role:"owner".into()})))}
async fn member_data(app:&App,id:Uuid,manager:bool)->Result<Value>{
 let people:Vec<Member>=sqlx::query_as("SELECT m.account_id,a.display_name,m.role FROM business_members m JOIN accounts a ON a.id=m.account_id WHERE m.business_id=$1 AND m.status='active' ORDER BY CASE m.role WHEN 'owner' THEN 0 WHEN 'admin' THEN 1 ELSE 2 END,a.display_name")
 .bind(id).fetch_all(&app.db).await?;
 let invitations:Vec<Invite>=if manager{sqlx::query_as("SELECT i.id,i.business_id,b.name AS business_name,i.email,i.role,i.status,i.expires_at FROM business_invitations i JOIN businesses b ON b.id=i.business_id WHERE i.business_id=$1 AND i.status='pending' AND i.expires_at>now() ORDER BY i.created_at")
 .bind(id).fetch_all(&app.db).await?}else{vec![]};
 Ok(json!({"members":people,"invitations":invitations}))
}
async fn detail(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>)->Result<Json<Value>>{
 let user=require_member(&s)?;let b:Business=sqlx::query_as("SELECT b.id,b.name,b.status,m.role FROM businesses b JOIN business_members m ON m.business_id=b.id WHERE b.id=$1 AND m.account_id=$2 AND m.status='active'")
 .bind(id).bind(user).fetch_one(&a.db).await?;let mut d=member_data(&a,id,b.role!="member").await?;d["business"]=json!(b);Ok(Json(d))}
async fn rename(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(n):Json<Name>)->Result<StatusCode>{
 let user=require_member(&s)?;if !text_in(&n.name,1,180){return Err(bad("Tên doanh nghiệp chưa hợp lệ."))}
 let mut tx=a.db.begin().await?;must_manage(&locked(&mut tx,id,user).await?)?;
 sqlx::query("UPDATE businesses SET name=$2,updated_at=now() WHERE id=$1").bind(id).bind(n.name.trim()).execute(&mut *tx).await?;tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn deactivate(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(d):Json<Decision>)->Result<StatusCode>{
 let user=require_member(&s)?;if !d.accept{return Err(bad("Cần xác nhận đóng doanh nghiệp."))}
 let mut tx=a.db.begin().await?;if locked(&mut tx,id,user).await?!="owner"{return Err(denied())}
 sqlx::query("UPDATE businesses SET status='inactive',updated_at=now() WHERE id=$1").bind(id).execute(&mut *tx).await?;tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn transfer(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(v):Json<Transfer>)->Result<StatusCode>{
 let user=require_member(&s)?;if user==v.account_id||!v.confirm{return Err(bad("Xác nhận chuyển quyền cho một thành viên khác."))}
 let mut tx=a.db.begin().await?;if locked(&mut tx,id,user).await?!="owner"{return Err(denied())}
 sqlx::query("UPDATE business_members SET role='admin' WHERE business_id=$1 AND account_id=$2 AND role='owner'").bind(id).bind(user).execute(&mut *tx).await?;
 let n=sqlx::query("UPDATE business_members SET role='owner' WHERE business_id=$1 AND account_id=$2 AND status='active' AND role<>'owner'").bind(id).bind(v.account_id).execute(&mut *tx).await?.rows_affected();
 if n==0{return Err(notfound())}tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn role(State(a):State<App>,Extension(s):Extension<Session>,Path((id,member)):Path<(Uuid,Uuid)>,Json(v):Json<Role>)->Result<StatusCode>{
 let user=require_member(&s)?;if !role_ok(&v.role){return Err(bad("Chỉ chọn vai trò admin hoặc member."))}
 let mut tx=a.db.begin().await?;must_manage(&locked(&mut tx,id,user).await?)?;
 let n=sqlx::query("UPDATE business_members SET role=$3 WHERE business_id=$1 AND account_id=$2 AND status='active' AND role<>'owner'").bind(id).bind(member).bind(&v.role).execute(&mut *tx).await?.rows_affected();
 if n==0{return Err(conflict("Không thể sửa vai trò này."))}tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn remove(State(a):State<App>,Extension(s):Extension<Session>,Path((id,member)):Path<(Uuid,Uuid)>)->Result<StatusCode>{
 let user=require_member(&s)?;let mut tx=a.db.begin().await?;must_manage(&locked(&mut tx,id,user).await?)?;
 let n=sqlx::query("UPDATE business_members SET status='removed' WHERE business_id=$1 AND account_id=$2 AND status='active' AND role<>'owner'").bind(id).bind(member).execute(&mut *tx).await?.rows_affected();
 if n==0{return Err(conflict("Không thể xóa thành viên này."))}tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn invite(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(v):Json<InviteIn>)->Result<(StatusCode,Json<Invite>)>{
 let user=require_member(&s)?;let email=v.email.trim().to_lowercase();if !email_ok(&email)||!role_ok(&v.role){return Err(bad("Email hoặc vai trò chưa hợp lệ."))}
 let mut tx=a.db.begin().await?;must_manage(&locked(&mut tx,id,user).await?)?;
 let exists:bool=sqlx::query_scalar("SELECT EXISTS (SELECT 1 FROM business_members m JOIN accounts a ON a.id=m.account_id WHERE lower(a.email)=$1 AND m.business_id=$2 AND m.status='active')").bind(&email).bind(id).fetch_one(&mut *tx).await?;
 if exists{return Err(conflict("Tài khoản đã là thành viên."))}
 sqlx::query("UPDATE business_invitations SET status='expired' WHERE business_id=$1 AND status='pending' AND expires_at<=now()").bind(id).execute(&mut *tx).await?;
 let i=sqlx::query_as("INSERT INTO business_invitations(id,business_id,email,role,status,created_by) VALUES($1,$2,$3,$4,'pending',$5) RETURNING id,business_id,(SELECT name FROM businesses WHERE id=$2) AS business_name,email,role,status,expires_at")
 .bind(Uuid::new_v4()).bind(id).bind(email).bind(v.role).bind(user).fetch_one(&mut *tx).await?;tx.commit().await?;Ok((StatusCode::CREATED,Json(i)))}
async fn inbox(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Vec<Invite>>>{let user=require_member(&s)?;
 Ok(Json(sqlx::query_as("SELECT i.id,i.business_id,b.name AS business_name,i.email,i.role,i.status,i.expires_at FROM business_invitations i JOIN accounts a ON lower(a.email)=lower(i.email) JOIN businesses b ON b.id=i.business_id WHERE a.id=$1 AND i.status='pending' AND i.expires_at>now() AND b.status='active' ORDER BY i.created_at")
 .bind(user).fetch_all(&a.db).await?))}
async fn resolve_invite(State(a):State<App>,Extension(s):Extension<Session>,Path(id):Path<Uuid>,Json(d):Json<Decision>)->Result<StatusCode>{
 let user=require_member(&s)?;let mut tx=a.db.begin().await?;
 let business:Uuid=sqlx::query_scalar("SELECT i.business_id FROM business_invitations i JOIN accounts a ON lower(a.email)=lower(i.email) WHERE i.id=$1 AND a.id=$2").bind(id).bind(user).fetch_one(&mut *tx).await?;
 let status:String=sqlx::query_scalar("SELECT status FROM businesses WHERE id=$1 FOR UPDATE").bind(business).fetch_one(&mut *tx).await?;
 if status!="active"{return Err(conflict("Doanh nghiệp không hoạt động."))}
 let role:String=sqlx::query_scalar("UPDATE business_invitations i SET status=$3 FROM accounts a WHERE i.id=$1 AND a.id=$2 AND lower(a.email)=lower(i.email) AND i.status='pending' AND i.expires_at>now() RETURNING i.role")
 .bind(id).bind(user).bind(if d.accept{"accepted"}else{"rejected"}).fetch_one(&mut *tx).await?;
 if d.accept {sqlx::query("INSERT INTO business_members(business_id,account_id,role) VALUES($1,$2,$3) ON CONFLICT(business_id,account_id) DO UPDATE SET role=excluded.role,status='active',joined_at=now() WHERE business_members.status='removed'")
 .bind(business).bind(user).bind(role).execute(&mut *tx).await?;}
 tx.commit().await?;Ok(StatusCode::NO_CONTENT)}
async fn staff_list(State(a):State<App>)->Result<Json<Value>>{let rows:Vec<(Uuid,String,String,i64)>=sqlx::query_as("SELECT b.id,b.name,b.status,count(m.account_id) FROM businesses b LEFT JOIN business_members m ON m.business_id=b.id AND m.status='active' GROUP BY b.id ORDER BY b.created_at DESC LIMIT 500").fetch_all(&a.db).await?;
 Ok(Json(json!(rows.into_iter().map(|(id,name,status,members)|json!({"id":id,"name":name,"status":status,"member_count":members})).collect::<Vec<_>>())))}
async fn staff_detail(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{let (name,status):(String,String)=sqlx::query_as("SELECT name,status FROM businesses WHERE id=$1").bind(id).fetch_one(&a.db).await?;
 let mut d=member_data(&a,id,false).await?;d["business"]=json!({"id":id,"name":name,"status":status});Ok(Json(d))}


#[cfg(test)]
mod membership_contract_tests{
 use super::*;
 #[test]fn ordinary_assignable_roles_and_management_permission_are_distinct(){
  assert!(role_ok("admin"));assert!(role_ok("member"));
  assert!(!role_ok("owner"));assert!(!role_ok("unknown"));
  assert!(must_manage("owner").is_ok());assert!(must_manage("admin").is_ok());
  assert!(must_manage("member").is_err());assert!(must_manage("unknown").is_err());
 }
 #[test]fn chooser_business_projection_is_minimal_and_preserves_active_and_role(){
  let b=Business{id:Uuid::from_u128(1),name:"Synthetic business".into(),status:"active".into(),role:"member".into()};
  let value=serde_json::to_value(b).unwrap();
  assert_eq!(value.as_object().unwrap().len(),4);
  assert_eq!(value["status"],"active");assert_eq!(value["role"],"member");
  assert_eq!(value["id"],json!(Uuid::from_u128(1)));assert!(value.get("email").is_none());
 }
}
