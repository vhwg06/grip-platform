//! Local fixture/operations provisioner. Never exposed as a public web registration endpoint.
use argon2::{Argon2,PasswordHasher,password_hash::{rand_core::OsRng,SaltString}};
use std::{io::{self,Read,IsTerminal},env};
use sqlx::postgres::PgPoolOptions;
use uuid::Uuid;
#[tokio::main] async fn main()->Result<(),Box<dyn std::error::Error>> {
 let args:Vec<String>=env::args().collect();if args.len()!=3||io::stdin().is_terminal(){return Err("Usage: pass a password via private stdin to grip-provision <email> <display name>; never in argv.".into())}
 let email=args[1].trim().to_ascii_lowercase();let name=args[2].trim();
 if email.len()>254||!email.contains('@')||email.chars().any(char::is_whitespace)||name.is_empty()||name.chars().count()>120{return Err("Invalid identity".into())}
 let mut pass=String::new();io::stdin().take(132).read_to_string(&mut pass)?;let pass=pass.trim_end_matches(['\n','\r']);if !(12..=128).contains(&pass.len()){return Err("Password must be 12–128 bytes".into())}
 let hash=Argon2::default().hash_password(pass.as_bytes(),&SaltString::generate(&mut OsRng)).map_err(|_|"Cannot hash password")?.to_string();
 let pool=PgPoolOptions::new().max_connections(2).connect(&env::var("DATABASE_URL")?).await?;
 sqlx::migrate!().run(&pool).await?;
 let id=Uuid::new_v4();sqlx::query("INSERT INTO accounts(id,email,display_name,password_hash) VALUES($1,$2,$3,$4)").bind(id).bind(email).bind(name).bind(hash).execute(&pool).await?;println!("Provisioned account {id}");Ok(())}
