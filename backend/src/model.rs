use chrono::{DateTime,Utc};
use serde::{Serialize,Deserialize};
use sqlx::{FromRow,types::Json};
use uuid::Uuid;
#[derive(Clone,Debug,Serialize,Deserialize)]
pub struct Variant { pub id:String,pub label:String,pub stock:i32,#[serde(default)] pub sku:Option<String>,#[serde(default)] pub finish:String,#[serde(default)] pub size:String,#[serde(default)] pub pack:String,#[serde(default)] pub pack_details:Option<serde_json::Value>,#[serde(default)] pub price_vnd:Option<i64> }
#[derive(Clone,Debug,Serialize,Deserialize,FromRow)]
pub struct Product {pub revision:i64,pub default_variant_id:Option<String>,pub id:String,pub slug:String,pub name:String,pub category:String,pub description:String,#[serde(default)] pub warranty_summary:Option<String>,pub price_vnd:i64,pub stock:i32,pub status:String,pub image:Option<String>,pub variants:Json<Vec<Variant>>}
// Distinguish an omitted optional field (preserve) from an explicit null (clear).
fn nullable_text<'de,D:serde::Deserializer<'de>>(d:D)->Result<Option<Option<String>>,D::Error>{Option::<String>::deserialize(d).map(Some)}
#[derive(Deserialize)]
pub struct ProductInput {#[serde(default)]pub preserve_variants:bool,pub revision:Option<i64>,pub default_variant_id:Option<String>,pub id:String, pub slug:Option<String>,pub name:String,pub category:String,#[serde(default)] pub description:String,#[serde(default,deserialize_with="nullable_text")] pub warranty_summary:Option<Option<String>>,pub price_vnd:i64,pub stock:i32,pub status:String,pub image:Option<String>,#[serde(default)]pub variants:Vec<Variant>}
#[derive(Debug,Clone,Serialize,Deserialize,FromRow)]
pub struct Profile {pub id:Uuid,pub email:String,pub display_name:String}
#[derive(Clone,Serialize,Deserialize)]
pub struct Line {pub line_id:Uuid,pub variant_id:String,pub sku:String,pub variant_label:String,pub finish:String,pub size:String,pub pack:String,#[serde(default,skip_serializing_if="Option::is_none")] pub pack_details:Option<serde_json::Value>,pub product_id:String,pub name:String,pub quantity:i32,pub unit_price_vnd:i64}
#[derive(FromRow,Serialize)]
pub struct Order {pub can_cancel:bool,pub can_return:bool,pub checkout_snapshot:serde_json::Value,pub id:Uuid,pub code:String,pub status:String,pub total_vnd:i64,pub items:Json<Vec<Line>>,pub customer_name:String,pub phone:String,pub customer_email:Option<String>,pub delivery_address:String,pub payment_method:String,pub note:String,pub created_at:DateTime<Utc>}
#[derive(Serialize,FromRow)] pub struct Return {pub line_id:Option<Uuid>,pub id:Uuid,pub order_id:Uuid,pub reason:String,pub product_id:Option<String>,pub quantity:Option<i32>,pub status:String,pub created_at:DateTime<Utc>}
