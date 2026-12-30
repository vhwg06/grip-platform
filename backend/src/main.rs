mod catalog_public;mod catalog_refs;mod catalog_dimensions;mod engagement;mod common;mod model;mod auth;mod catalog;mod orders;mod account_extra;mod admin_accounts;mod staff_principals;mod membership;mod business;mod commerce_extra;mod commerce_quote;mod sandbox_payment;mod content;mod promotions;
use axum::{Router,Json,routing::{get,post,delete,put,patch},middleware::{self,Next},extract::{Request,State,DefaultBodyLimit},http::{StatusCode,header,HeaderValue,Method},response::{Response,IntoResponse}};
use common::App;use serde_json::json;use sqlx::postgres::PgPoolOptions;use std::{sync::Arc,env,time::Duration};use tokio::sync::Semaphore;
async fn headers(req:Request,next:Next)->Response{
 if !matches!(*req.method(),Method::GET|Method::HEAD|Method::OPTIONS){
 let h=req.headers();let cross=h.get("sec-fetch-site").and_then(|v|v.to_str().ok())==Some("cross-site");
 let origin_ok=h.get(header::ORIGIN).is_none_or(|o|o.to_str().is_ok_and(|o|{let host=h.get(header::HOST).and_then(|x|x.to_str().ok()).unwrap_or("");
 o.strip_prefix("https://").or_else(||o.strip_prefix("http://")).is_some_and(|x|x==host) || env::var("PUBLIC_ORIGIN").ok().is_some_and(|allowed|!allowed.is_empty()&&o==allowed)}));
 if cross||!origin_ok{return (StatusCode::FORBIDDEN,Json(json!({"error":"Nguồn yêu cầu không hợp lệ."}))).into_response()}}
 let mut res=next.run(req).await;res.headers_mut().insert(header::CACHE_CONTROL,HeaderValue::from_static("no-store"));res.headers_mut().insert(header::X_CONTENT_TYPE_OPTIONS,HeaderValue::from_static("nosniff"));res
}
async fn ready(State(a):State<App>)->Response{let p=sqlx::query("SELECT 1").execute(&a.db).await.is_ok();let r:redis::RedisResult<String>=redis::cmd("PING").query_async(&mut a.cache.clone()).await;
 (if p&&r.is_ok(){StatusCode::OK}else{StatusCode::SERVICE_UNAVAILABLE},Json(json!({"postgres":p,"redis":r.is_ok()}))).into_response()}
fn routes(a:App)->Router {
 let public=Router::new().route("/products",get(catalog::products)).route("/products/{id}",get(catalog::product)).route("/admin/session",post(auth::staff_login).delete(auth::staff_logout))
 .merge(catalog_public::public()).merge(engagement::public()).merge(content::public()).merge(promotions::public()).merge(membership::public());
 let customer=Router::new().route("/auth/login",post(auth::login)).route("/auth/session",delete(auth::logout)).route("/me",get(auth::me)).route("/me/password",post(auth::change_password))
 .route("/saved",get(catalog::saved)).route("/saved/{id}",put(catalog::save).delete(catalog::unsave))
 .route("/orders",get(orders::mine).post(orders::place)).route("/orders/page",get(orders::mine_page)).route("/orders/{id}",get(orders::detail)).route("/orders/{id}/cancel",post(orders::cancel)).route("/orders/{id}/returns",post(orders::submit_return)).route("/returns",get(orders::returns))
 .merge(engagement::customer()).merge(account_extra::routes()).merge(membership::customer()).merge(business::customer()).merge(commerce_quote::customer()).merge(sandbox_payment::customer()).merge(commerce_extra::customer()).route_layer(middleware::from_fn_with_state(a.clone(),auth::session_layer));
 let admin=Router::new().route("/admin/products",get(catalog::staff_products).post(catalog::create_product)).route("/admin/products/{id}",put(catalog::update_product).delete(catalog::archive)).route("/admin/orders",get(orders::staff_orders)).route("/admin/orders/{id}",patch(orders::staff_transition)).route("/admin/returns",get(orders::staff_returns)).route("/admin/returns/{id}",patch(orders::update_return))
 .merge(engagement::staff()).merge(content::staff()).merge(promotions::staff()).merge(catalog_refs::staff()).merge(catalog_dimensions::staff()).merge(admin_accounts::staff()).merge(staff_principals::staff()).merge(membership::staff()).merge(business::staff()).merge(commerce_extra::staff()).route_layer(middleware::from_fn_with_state(a.clone(),auth::staff_guard));
 Router::new().route("/healthz",get(||async{Json(json!({"status":"ok"}))})).route("/readyz",get(ready)).nest("/api/v1",public.merge(customer).merge(admin))
 .layer(DefaultBodyLimit::max(256*1024)).layer(middleware::from_fn(headers)).with_state(a)
}
#[tokio::main]async fn main()->Result<(),Box<dyn std::error::Error>>{
 tracing_subscriber::fmt().with_env_filter(tracing_subscriber::EnvFilter::try_from_default_env().unwrap_or_else(|_|"grip_api=info".into())).init();
 let admin=env::var("ADMIN_TOKEN").map_err(|_|"ADMIN_TOKEN is required (32+ random characters)")?;if admin.trim().len()<32{return Err("ADMIN_TOKEN must be at least 32 characters".into())}
 let support=env::var("ADMIN_SUPPORT_TOKEN").ok().filter(|s|!s.is_empty());if support.as_ref().is_some_and(|s|s.len()<32||s==&admin){return Err("ADMIN_SUPPORT_TOKEN must be distinct and strong".into())}
 let pool=PgPoolOptions::new().max_connections(12).acquire_timeout(Duration::from_secs(5)).connect(&env::var("DATABASE_URL")?).await?;sqlx::migrate!().run(&pool).await?;
 let redis=redis::Client::open(env::var("REDIS_URL")?)?.get_connection_manager().await?;
 let a=App{db:pool.clone(),cache:redis,admin_token:admin.into(),admin_actor:env::var("ADMIN_ACTOR").unwrap_or_else(|_|"ops".into()).into(),support_token:support.map(Arc::from),support_actor:env::var("ADMIN_SUPPORT_ACTOR").unwrap_or_else(|_|"support".into()).into(),cookie_secure:env::var("COOKIE_SECURE").map(|v|v!="false").unwrap_or(true),hash_slots:Arc::new(Semaphore::new(4))};
 let addr=env::var("BIND_ADDR").unwrap_or_else(|_|"127.0.0.1:8080".into());let sock=tokio::net::TcpListener::bind(&addr).await?;
 tokio::spawn(async move{let mut interval=tokio::time::interval(Duration::from_secs(30));loop{interval.tick().await;if content::apply_due(&pool).await.is_err(){tracing::warn!("scheduled publication check failed");}}});
 tracing::info!("API listening on {}",addr);axum::serve(sock,routes(a)).with_graceful_shutdown(async{let _=tokio::signal::ctrl_c().await;}).await?;Ok(())
}
