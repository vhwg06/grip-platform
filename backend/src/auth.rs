use crate::{common::*,model::Profile};
use argon2::{Argon2,PasswordHash,PasswordHasher,PasswordVerifier,password_hash::{SaltString,rand_core::OsRng}};
use axum::{Extension,Json,extract::{State,Request},http::{HeaderMap,StatusCode,header},response::{IntoResponse,Response},middleware::Next};
use redis::AsyncCommands;
use serde::{Serialize,Deserialize};
use std::{hash::{DefaultHasher,Hash,Hasher},sync::Arc};
use uuid::Uuid;
use subtle::ConstantTimeEq;
#[derive(Deserialize)] pub struct Login {email:String,password:String}
#[derive(Deserialize)] pub struct PasswordChange {current_password:String,new_password:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)] pub struct StaffLogin {token:Option<String>,email:Option<String>,password:Option<String>}
#[derive(Serialize,Deserialize)]struct StaffSession{principal:Option<Uuid>,role:String,version:i64}
pub async fn session_layer(State(app):State<App>,mut req:Request,next:Next)->Result<Response>{
 let mut r=app.cache.clone();let cookie=cookie_id(req.headers(),USER_COOKIE);let mut maybe=None;
 if let Some(id)=cookie{let s:Option<String>=r.get(format!("grip:s:{id}")).await?;maybe=s.and_then(|v|serde_json::from_str::<Session>(&v).ok());}
 if let Some(s)=&maybe {if s.member{let ok:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM accounts WHERE id=$1 AND account_state='active' AND auth_version=$2)").bind(s.owner).bind(s.version).fetch_one(&app.db).await?;if !ok{maybe=None;}}}
 let (session,new)=if let Some(s)=maybe{(s,None)}else{let s=Session{owner:Uuid::new_v4(),member:false,version:0};let id=rotate_session(&app,None,&s).await?;(s,Some(id))};
 req.extensions_mut().insert(session);
 let mut resp=next.run(req).await;
 if let Some(id)=new{if !resp.headers().contains_key(header::SET_COOKIE){set_cookie(&mut resp,&app,USER_COOKIE,&id.to_string(),604800,"/api/v1");}else{let _:redis::RedisResult<usize>=r.del(format!("grip:s:{id}")).await;}}
 Ok(resp)
}
pub async fn staff_guard(State(app):State<App>,mut req:Request,next:Next)->Result<Response>{
 let id=cookie_id(req.headers(),ADMIN_COOKIE).ok_or_else(unauth)?;
 let raw:Option<String>=app.cache.clone().get(format!("grip:staff:{id}")).await?;
 let stored:StaffSession=raw.as_deref().and_then(|x|serde_json::from_str(x).ok()).ok_or_else(unauth)?;
 let (actor_id,role)=if let Some(pid)=stored.principal{
 let role:String=sqlx::query_scalar("SELECT role FROM staff_principals WHERE id=$1 AND active AND auth_version=$2").bind(pid).bind(stored.version).fetch_optional(&app.db).await?.ok_or_else(unauth)?;
 (pid.to_string(),role)
 }else{
 if std::env::var("STAFF_BOOTSTRAP_DISABLED").is_ok_and(|s|s=="true"){return Err(unauth())}
 let actor=if stored.role=="support"{app.support_actor.to_string()}else{app.admin_actor.to_string()};(actor,stored.role)
 };
 let path=req.uri().path();let scope=path.strip_prefix("/api/v1").unwrap_or(path);
 if role=="support" && !(req.method()==axum::http::Method::GET && (scope=="/admin/accounts" || scope.starts_with("/admin/accounts/") || scope=="/admin/session")){
 return Err(Error(StatusCode::FORBIDDEN,"Tài khoản hỗ trợ chỉ có quyền xem khách hàng."));}
 req.extensions_mut().insert(Staff{actor_id,role});Ok(next.run(req).await)
}
fn fingerprint(s:&str)->u64{let mut h=DefaultHasher::new();s.hash(&mut h);h.finish()}
async fn auth_rate(a:&App,id:&str)->Result<()>{limit(a,format!("grip:auth-attempt:{:x}",fingerprint(id)),15,300).await?;limit(a,"grip:auth-budget".into(),1000,60).await}
pub(crate) async fn hash(a:&App,pass:String)->Result<String>{let permit=Arc::clone(&a.hash_slots).acquire_owned().await.map_err(|_|bad("Máy chủ bận."))?;
 tokio::task::spawn_blocking(move||{let _p=permit;Argon2::default().hash_password(pass.as_bytes(),&SaltString::generate(&mut OsRng)).map(|h|h.to_string()).map_err(|_|Error(StatusCode::INTERNAL_SERVER_ERROR,"Không thể tạo tài khoản."))}).await.map_err(|_|bad("Máy chủ bận."))?
}
async fn verified(a:&App,pass:String,hash:String)->Result<bool>{let permit=Arc::clone(&a.hash_slots).acquire_owned().await.map_err(|_|bad("Máy chủ bận."))?;
 tokio::task::spawn_blocking(move||{let _p=permit;PasswordHash::new(&hash).ok().is_some_and(|encoded|Argon2::default().verify_password(pass.as_bytes(),&encoded).is_ok())}).await.map_err(|_|bad("Máy chủ bận."))
}
async fn login_ok(a:&App,h:&HeaderMap,guest:&Session,p:Profile,code:StatusCode)->Result<Response>{
 if !guest.member {let mut tx=a.db.begin().await?;
 sqlx::query("UPDATE orders SET owner_id=$1 WHERE owner_id=$2").bind(p.id).bind(guest.owner).execute(&mut *tx).await?;
 sqlx::query("INSERT INTO saved_products(owner_id,product_id) SELECT $1,product_id FROM saved_products WHERE owner_id=$2 ON CONFLICT DO NOTHING").bind(p.id).bind(guest.owner).execute(&mut *tx).await?;
 sqlx::query("DELETE FROM saved_products WHERE owner_id=$1").bind(guest.owner).execute(&mut *tx).await?;tx.commit().await?;}
 let version:i64=sqlx::query_scalar("SELECT auth_version FROM accounts WHERE id=$1 AND account_state='active'").bind(p.id).fetch_one(&a.db).await?;let token=rotate_session(a,cookie_id(h,USER_COOKIE),&Session{owner:p.id,member:true,version}).await?;
 let mut resp=(code,Json(p)).into_response();set_cookie(&mut resp,a,USER_COOKIE,&token.to_string(),604800,"/api/v1");Ok(resp)
}
fn password_change_shape_valid(d:&PasswordChange)->bool{
 (12..=128).contains(&d.new_password.len())&&d.current_password.len()<=128&&d.current_password!=d.new_password
}
pub async fn change_password(State(a):State<App>,Extension(s):Extension<Session>,h:HeaderMap,Json(d):Json<PasswordChange>)->Result<Response>{
 let id=require_member(&s)?;if !password_change_shape_valid(&d){return Err(bad("Kiểm tra mật khẩu hiện tại và mật khẩu mới (12–128 byte)."))}
 limit(&a,format!("grip:change:{id}"),8,300).await?;
 let prior:String=sqlx::query_scalar("SELECT password_hash FROM accounts WHERE id=$1").bind(id).fetch_one(&a.db).await?;
 if !verified(&a,d.current_password,prior.clone()).await?{return Err(unauth())}
 let new=hash(&a,d.new_password).await?;
 let version:i64=sqlx::query_scalar("UPDATE accounts SET password_hash=$2,auth_version=auth_version+1 WHERE id=$1 AND password_hash=$3 RETURNING auth_version").bind(id).bind(new).bind(prior).fetch_optional(&a.db).await?.ok_or_else(||conflict("Thông tin bảo mật đã thay đổi."))?;
 let token=rotate_session(&a,cookie_id(&h,USER_COOKIE),&Session{owner:id,member:true,version}).await?;let mut resp=StatusCode::NO_CONTENT.into_response();set_cookie(&mut resp,&a,USER_COOKIE,&token.to_string(),604800,"/api/v1");Ok(resp)
}
pub async fn login(State(a):State<App>,Extension(s):Extension<Session>,h:HeaderMap,Json(body):Json<Login>)->Result<Response>{
 let email=body.email.trim().to_ascii_lowercase();
 if !email_ok(&email)||body.password.len()>128{return Err(unauth())}
 auth_rate(&a,&email).await?;
 let row=sqlx::query_as::<_,(Uuid,String,String,String)>("SELECT id,email,display_name,password_hash FROM accounts WHERE email=$1 AND account_state='active'").bind(&email).fetch_optional(&a.db).await?;
 let dummy="$argon2id$v=19$m=19456,t=2,p=1$c29tZXNhbHQxMjM0NTY3OA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
 let ok=verified(&a,body.password,row.as_ref().map(|v|v.3.as_str()).unwrap_or(dummy).to_string()).await?;
 let (id,email,display_name,_)=row.filter(|_|ok).ok_or_else(unauth)?;login_ok(&a,&h,&s,Profile{id,email,display_name},StatusCode::OK).await
}
pub async fn logout(State(a):State<App>,h:HeaderMap)->Result<Response>{if let Some(id)=cookie_id(&h,USER_COOKIE){let _:usize=a.cache.clone().del(format!("grip:s:{id}")).await?;}let mut r=StatusCode::NO_CONTENT.into_response();set_cookie(&mut r,&a,USER_COOKIE,"",0,"/api/v1");Ok(r)}
pub async fn me(State(a):State<App>,Extension(s):Extension<Session>)->Result<Json<Profile>>{
 Ok(Json(sqlx::query_as("SELECT id,email,display_name FROM accounts WHERE id=$1").bind(require_member(&s)?).fetch_one(&a.db).await?))
}
pub async fn staff_login(State(a):State<App>,h:HeaderMap,Json(b):Json<StaffLogin>)->Result<Response>{
 let session=match (b.token,b.email,b.password) {
 (Some(token),None,None)=>{
 if std::env::var("STAFF_BOOTSTRAP_DISABLED").is_ok_and(|s|s=="true"){return Err(unauth())}
 limit(&a,"grip:staff-bootstrap-login".into(),30,300).await?;
 let role=if bool::from(token.as_bytes().ct_eq(a.admin_token.as_bytes())){"admin"}else if a.support_token.as_ref().is_some_and(|t|bool::from(token.as_bytes().ct_eq(t.as_bytes()))){"support"}else{return Err(unauth())};
 StaffSession{principal:None,role:role.into(),version:0}
 },
 (None,Some(email),Some(password))=>{
 let email=email.trim().to_ascii_lowercase();if !email_ok(&email)||password.len()>128{return Err(unauth())}
 auth_rate(&a,&format!("staff:{email}")).await?;
 let row:Option<(Uuid,String,String,i64)>=sqlx::query_as("SELECT id,role,password_hash,auth_version FROM staff_principals WHERE email=$1 AND active").bind(email).fetch_optional(&a.db).await?;
 let dummy="$argon2id$v=19$m=19456,t=2,p=1$c29tZXNhbHQxMjM0NTY3OA$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
 let valid=verified(&a,password,row.as_ref().map(|r|r.2.as_str()).unwrap_or(dummy).to_string()).await?;
 let (id,role,_,version)=row.filter(|_|valid).ok_or_else(unauth)?;StaffSession{principal:Some(id),role,version}
 },_=>return Err(unauth())};
 let id=Uuid::new_v4();let mut cache=a.cache.clone();let mut pipe=redis::pipe();pipe.atomic();
 pipe.cmd("SETEX").arg(format!("grip:staff:{id}")).arg(3600).arg(serde_json::to_string(&session).unwrap()).ignore();
 if let Some(old)=cookie_id(&h,ADMIN_COOKIE){pipe.cmd("DEL").arg(format!("grip:staff:{old}")).ignore();}
 pipe.query_async::<()>(&mut cache).await?;
 let mut r=StatusCode::NO_CONTENT.into_response();set_cookie(&mut r,&a,ADMIN_COOKIE,&id.to_string(),3600,"/api/v1/admin");Ok(r)
}
pub async fn staff_logout(State(a):State<App>,h:HeaderMap)->Result<Response>{if let Some(id)=cookie_id(&h,ADMIN_COOKIE){let _:usize=a.cache.clone().del(format!("grip:staff:{id}")).await?;}let mut r=StatusCode::NO_CONTENT.into_response();set_cookie(&mut r,&a,ADMIN_COOKIE,"",0,"/api/v1/admin");Ok(r)}


#[cfg(test)]
mod credential_shape_tests{
 use super::*;
 fn change(current:&str,next:&str)->PasswordChange{PasswordChange{current_password:current.into(),new_password:next.into()}}
 // Shape only. No credential verification, authentication, session or account
 // operation is executed by these pure tests.
 #[test]fn new_credential_shape_uses_exact_inclusive_utf8_byte_bounds(){
  let current="synthetic-current";
  for n in [12,128]{assert!(password_change_shape_valid(&change(current,&"a".repeat(n))))}
  for n in [11,129]{assert!(!password_change_shape_valid(&change(current,&"a".repeat(n))))}
  assert!(password_change_shape_valid(&change(current,&"é".repeat(6))));
  assert!(!password_change_shape_valid(&change(current,&"é".repeat(5))));
  assert!(password_change_shape_valid(&change(current,&"😀".repeat(32))));
  assert!(!password_change_shape_valid(&change(current,&"😀".repeat(33))));
 }
 #[test]fn current_credential_shape_bound_and_inequality_preserve_exact_input(){
  assert!(password_change_shape_valid(&change(&"é".repeat(64),"synthetic-new")));
  assert!(!password_change_shape_valid(&change(&"é".repeat(65),"synthetic-new")));
  assert!(!password_change_shape_valid(&change("synthetic-same","synthetic-same")));
  assert!(password_change_shape_valid(&change("synthetic-same ","synthetic-same")));
  assert!(password_change_shape_valid(&change(&"é".repeat(6),&"e\u{301}".repeat(6))));
 }
}
