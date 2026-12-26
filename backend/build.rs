fn main() {
    // sqlx::migrate! embeds the migration set into both the server and provisioner.
    println!("cargo:rerun-if-changed=migrations");
}
