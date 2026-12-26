use crate::common::*;
use axum::{Router,Extension,Json,extract::{Path,Query,State},routing::get};
use serde::Deserialize;use serde_json::{Value,json};use uuid::Uuid;
#[derive(Deserialize)]struct Search{q:Option<String>}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Edit{display_name:String,phone:String}
#[derive(Deserialize)]#[serde(deny_unknown_fields)]struct Status{status:String}
pub fn staff()->Router<App>{Router::new().route("/admin/accounts",get(list)).route("/admin/accounts/{id}",get(show).patch(edit))
.route("/admin/accounts/{id}/status",axum::routing::patch(state)).route("/admin/principals",get(principals)).route("/admin/session",get(session))}
async fn session(State(a):State<App>,Extension(s):Extension<Staff>)->Result<Json<Value>>{
 let display_name=if let Ok(id)=Uuid::parse_str(&s.actor_id){sqlx::query_scalar::<_,String>("SELECT display_name FROM staff_principals WHERE id=$1 AND active").bind(id).fetch_optional(&a.db).await?.unwrap_or_else(||s.actor_id.clone())}else{s.actor_id.clone()};
 Ok(Json(json!({"actor":s.actor_id,"actor_id":s.actor_id,"display_name":display_name,"role":s.role,"permissions":if s.role=="support"{vec!["accounts:read"]}else{vec!["staff:all"]}})))}

async fn principals(State(a):State<App>)->Json<Value>{let mut items=vec![json!({"actor_id":a.admin_actor.to_string(),"role":"admin","source":"environment","mutable":false})];if a.support_token.is_some(){items.push(json!({"actor_id":a.support_actor.to_string(),"role":"support","source":"environment","mutable":false}));}Json(json!(items))}
async fn list(State(a):State<App>,Query(q):Query<Search>)->Result<Json<Vec<Value>>>{let term=q.q.unwrap_or_default();if !text_in(&term,0,160){return Err(bad("Từ khóa quá dài."))}
 Ok(Json(sqlx::query_scalar("SELECT jsonb_build_object('id',id,'display_name',display_name,'email',email,'phone',phone,'status',account_state) FROM accounts WHERE strpos(lower(email||' '||display_name||' '||phone),lower($1))>0 ORDER BY display_name,id LIMIT 250").bind(term.trim()).fetch_all(&a.db).await?))}
async fn show(State(a):State<App>,Path(id):Path<Uuid>)->Result<Json<Value>>{Ok(Json(sqlx::query_scalar("SELECT jsonb_build_object('id',id,'display_name',display_name,'email',email,'phone',phone,'status',account_state,'addresses',coalesce((SELECT jsonb_agg(to_jsonb(d)-'owner_id' ORDER BY is_primary DESC,created_at) FROM delivery_addresses d WHERE owner_id=a.id),'[]'::jsonb)) FROM accounts a WHERE id=$1").bind(id).fetch_one(&a.db).await?))}
async fn edit(State(a):State<App>,Extension(op):Extension<Staff>,Path(id):Path<Uuid>,Json(d):Json<Edit>)->Result<Json<Value>>{if !text_in(&d.display_name,1,120)||!text_in(&d.phone,0,24){return Err(bad("Tên hoặc điện thoại không hợp lệ."))}
 let mut tx=a.db.begin().await?;sqlx::query("UPDATE accounts SET display_name=$2,phone=$3 WHERE id=$1 RETURNING id").bind(id).bind(d.display_name.trim()).bind(d.phone.trim()).fetch_one(&mut *tx).await?;
 sqlx::query("INSERT INTO account_audit(account_id,action,actor) VALUES($1,'profile_updated',$2)").bind(id).bind(op.actor_id).execute(&mut *tx).await?;tx.commit().await?;show(State(a),Path(id)).await}
async fn state(State(a):State<App>,Extension(op):Extension<Staff>,Path(id):Path<Uuid>,Json(d):Json<Status>)->Result<Json<Value>>{
 if !matches!(d.status.as_str(),"active"|"disabled"){return Err(bad("Trạng thái không hợp lệ."))}
 let mut tx=a.db.begin().await?;sqlx::query("UPDATE accounts SET account_state=$2,auth_version=auth_version+1 WHERE id=$1 AND account_state<>$2 RETURNING id").bind(id).bind(&d.status).fetch_optional(&mut *tx).await?.ok_or_else(||conflict("Không có thay đổi trạng thái."))?;
 sqlx::query("INSERT INTO account_audit(account_id,action,actor) VALUES($1,$2,$3)").bind(id).bind(format!("account_{}",d.status)).bind(op.actor_id).execute(&mut *tx).await?;tx.commit().await?;show(State(a),Path(id)).await}
