//! Operator directory: no customer-account role mutation, no credential hashes in projections.
use crate::{common::*,auth};
use axum::{Router,Extension,Json,extract::{State,Path},routing::get,http::StatusCode};
use serde::{Serialize,Deserialize};use serde_json::{json,Value};use sqlx::FromRow;use uuid::Uuid;
#[derive(Serialize,FromRow,Clone)]
struct Principal{id:Uuid,email:String,display_name:String,role:String,active:bool,revision:i64}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]
struct Create{email:String,display_name:String,password:String,role:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]
struct Edit{revision:i64,display_name:Option<String>,role:Option<String>,active:Option<bool>}
const SELECT:&str="SELECT id,email,display_name,role,active,revision FROM staff_principals";
fn role_ok(x:&str)->bool{matches!(x,"admin"|"support")}
async fn list(State(a):State<App>)->Result<Json<Vec<Principal>>>{
 Ok(Json(sqlx::query_as(&format!("{SELECT} ORDER BY display_name,id")).fetch_all(&a.db).await?))
}
async fn create(State(a):State<App>,Extension(st):Extension<Staff>,Json(d):Json<Create>)->Result<(StatusCode,Json<Principal>)>{
 let email=d.email.trim().to_ascii_lowercase();
 if !email_ok(&email)||!text_in(&d.display_name,1,120)||!role_ok(&d.role)||!(12..=128).contains(&d.password.len()){return Err(bad("STAFF_PRINCIPAL_INVALID"))}
 limit(&a,format!("grip:staff-create:{}",st.actor_id),30,60).await?;
 let hash=auth::hash(&a,d.password).await?;let mut tx=a.db.begin().await?;
 // Serialize role mutations and first administrator creation.
 sqlx::query("SELECT pg_advisory_xact_lock(73341529)").execute(&mut *tx).await?;
 let id=Uuid::new_v4();
 let p:Principal=sqlx::query_as("INSERT INTO staff_principals(id,email,display_name,password_hash,role) VALUES($1,$2,$3,$4,$5) RETURNING id,email,display_name,role,active,revision").bind(id).bind(email).bind(d.display_name.trim()).bind(hash).bind(d.role).fetch_one(&mut *tx).await?;
 sqlx::query("INSERT INTO staff_principal_audit(principal_id,actor,action,changes) VALUES($1,$2,'created',$3)").bind(id).bind(st.actor_id).bind(json!({"role":p.role,"active":p.active})).execute(&mut *tx).await?;
 tx.commit().await?;Ok((StatusCode::CREATED,Json(p)))
}
async fn edit(State(a):State<App>,Extension(st):Extension<Staff>,Path(id):Path<Uuid>,Json(d):Json<Edit>)->Result<Json<Principal>>{
 if d.display_name.as_ref().is_some_and(|x|!text_in(x,1,120))||d.role.as_ref().is_some_and(|x|!role_ok(x)){return Err(bad("STAFF_PRINCIPAL_INVALID"))}
 let mut tx=a.db.begin().await?;sqlx::query("SELECT pg_advisory_xact_lock(73341529)").execute(&mut *tx).await?;
 let old:Principal=sqlx::query_as(&format!("{SELECT} WHERE id=$1 FOR UPDATE")).bind(id).fetch_one(&mut *tx).await?;
 if d.revision!=old.revision{return Err(conflict("STALE_STAFF_PRINCIPAL"))}
 let name=d.display_name.as_deref().unwrap_or(&old.display_name).trim();let role=d.role.as_deref().unwrap_or(&old.role);let active=d.active.unwrap_or(old.active);
 if old.active&&old.role=="admin"&&(!active||role!="admin"){
 let another:bool=sqlx::query_scalar("SELECT EXISTS(SELECT 1 FROM staff_principals WHERE id<>$1 AND active AND role='admin')").bind(id).fetch_one(&mut *tx).await?;
 if !another{return Err(conflict("LAST_ACTIVE_ADMIN"))}}
 let auth_changed=role!=old.role||active!=old.active;
 let p:Principal=sqlx::query_as("UPDATE staff_principals SET display_name=$2,role=$3,active=$4,revision=revision+1,auth_version=auth_version+CASE WHEN $5 THEN 1 ELSE 0 END,updated_at=now() WHERE id=$1 RETURNING id,email,display_name,role,active,revision").bind(id).bind(name).bind(role).bind(active).bind(auth_changed).fetch_one(&mut *tx).await?;
 sqlx::query("INSERT INTO staff_principal_audit(principal_id,actor,action,changes) VALUES($1,$2,'updated',$3)").bind(id).bind(st.actor_id).bind(json!({"before":{"role":old.role,"active":old.active},"after":{"role":p.role,"active":p.active}})).execute(&mut *tx).await?;
 tx.commit().await?;Ok(Json(p))
}
async fn audit(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Vec<Value>>>{Ok(Json(sqlx::query_scalar("SELECT jsonb_build_object('actor',actor,'action',action,'changes',changes,'created_at',created_at) FROM staff_principal_audit WHERE principal_id=$1 ORDER BY id DESC LIMIT 200").bind(id).fetch_all(&a.db).await?))}
pub fn staff()->Router<App>{Router::new().route("/admin/staff-principals",get(list).post(create)).route("/admin/staff-principals/{id}",axum::routing::patch(edit)).route("/admin/staff-principals/{id}/audit",get(audit))}
