use axum::{http::{HeaderMap,StatusCode,HeaderValue,header},response::{IntoResponse,Response},Json};
use redis::{aio::ConnectionManager,AsyncCommands};
use serde_json::json;
use sqlx::PgPool;
use std::sync::Arc;
use tokio::sync::Semaphore;
use uuid::Uuid;
use serde::{Serialize,Deserialize};
#[derive(Clone)]
pub struct App {pub db:PgPool,pub cache:ConnectionManager,pub admin_token:Arc<str>,pub admin_actor:Arc<str>,pub support_token:Option<Arc<str>>,pub support_actor:Arc<str>,pub cookie_secure:bool,pub hash_slots:Arc<Semaphore>}
pub struct Error(pub StatusCode,pub &'static str);
pub type Result<T>=std::result::Result<T,Error>;
impl IntoResponse for Error {fn into_response(self)->Response{(self.0,Json(json!({"error":self.1}))).into_response()}}
impl From<sqlx::Error> for Error {fn from(e:sqlx::Error)->Self{match &e{
 sqlx::Error::RowNotFound=>notfound(),
 sqlx::Error::Database(d) if d.is_unique_violation()=>Error(StatusCode::CONFLICT,"Bản ghi đã tồn tại."),
 _=>{tracing::error!(error_kind=%e.as_database_error().map(|e|e.code().unwrap_or_default().into_owned()).unwrap_or_else(||"connection/query".into()),"database operation failed");Error(StatusCode::INTERNAL_SERVER_ERROR,"Lỗi cơ sở dữ liệu.")}
}}}
impl From<redis::RedisError> for Error {fn from(_:redis::RedisError)->Self{Error(StatusCode::SERVICE_UNAVAILABLE,"Dịch vụ phiên tạm thời chưa sẵn sàng.")}}
pub fn bad(msg:&'static str)->Error{Error(StatusCode::UNPROCESSABLE_ENTITY,msg)}
pub fn unauth()->Error{Error(StatusCode::UNAUTHORIZED,"Vui lòng đăng nhập.")}
pub fn notfound()->Error{Error(StatusCode::NOT_FOUND,"Không tìm thấy.")}
pub fn conflict(msg:&'static str)->Error{Error(StatusCode::CONFLICT,msg)}
pub fn text_in(s:&str,min:usize,max:usize)->bool{let n=s.trim().chars().count(); n>=min && n<=max && !s.contains('\0')}
pub fn valid_id(s:&str)->bool{(1..=90).contains(&s.len()) && s.bytes().all(|b|b.is_ascii_alphanumeric()||b==b'-'||b==b'_')}
pub fn email_ok(s:&str)->bool{s.len()<=254 && s.split_once('@').is_some_and(|(a,b)|!a.is_empty()&&b.contains('.')&&!b.contains('@'))&&!s.chars().any(char::is_whitespace)}
pub fn cookie_id(headers:&HeaderMap,name:&str)->Option<Uuid>{
 headers.get(header::COOKIE)?.to_str().ok()?.split(';').find_map(|p|{let(k,v)=p.trim().split_once('=')?;if k==name{Uuid::parse_str(v).ok()}else{None}})
}
pub fn set_cookie(resp:&mut Response,app:&App,name:&str,value:&str,age:u64,path:&str){
 let secure=if app.cookie_secure{"; Secure"}else{""};
 let val=format!("{name}={value}; HttpOnly; SameSite=Strict; Path={path}; Max-Age={age}{secure}");
 resp.headers_mut().append(header::SET_COOKIE,HeaderValue::from_str(&val).expect("safe cookie"));
}
pub const USER_COOKIE:&str="grip_sid";
pub const ADMIN_COOKIE:&str="grip_staff";
#[derive(Clone,Serialize,Deserialize)]pub struct Session{pub owner:Uuid,pub member:bool,#[serde(default)] pub version:i64}
pub fn require_member(s:&Session)->Result<Uuid>{if s.member{Ok(s.owner)}else{Err(unauth())}}
pub async fn rotate_session(app:&App,old:Option<Uuid>,session:&Session)->Result<Uuid>{
 let sid=Uuid::new_v4();let mut r=app.cache.clone();let mut p=redis::pipe();p.atomic();
 p.cmd("SETEX").arg(format!("grip:s:{sid}")).arg(604800).arg(serde_json::to_string(session).unwrap()).ignore();
 if let Some(old)=old{p.cmd("DEL").arg(format!("grip:s:{old}")).ignore();}
 p.query_async::<()>(&mut r).await?;Ok(sid)
}
pub async fn increment_catalog(app:&App){
 let _:redis::RedisResult<u64>=app.cache.clone().incr("grip:catalog:generation",1).await;
}
/// Restrict sign-in pressure without logging user identifiers or trusting forwarded IPs.
pub async fn limit(app:&App,key:String,max:i64,seconds:i64)->Result<()>{
 let mut r=app.cache.clone();
 let n:i64=redis::Script::new("local n=redis.call('incr',KEYS[1]); if n==1 then redis.call('expire',KEYS[1],ARGV[1]); end; return n")
 .key(key).arg(seconds).invoke_async(&mut r).await?;
 if n>max{Err(Error(StatusCode::TOO_MANY_REQUESTS,"Vui lòng thử lại sau."))}else{Ok(())}
}

#[derive(Clone)] pub struct Staff{pub actor_id:String,pub role:String}
