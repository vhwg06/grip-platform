FROM rust:1-bookworm AS build
WORKDIR /src
COPY backend/Cargo.toml backend/Cargo.lock ./
COPY backend/build.rs build.rs
COPY backend/src src
COPY backend/migrations migrations
RUN cargo build --release --locked --bins && install -m755 target/release/grip-api /grip-api && install -m755 target/release/grip-provision /grip-provision
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/* && useradd --system --uid 10001 --no-create-home grip
COPY --from=build /grip-api /grip-provision /usr/local/bin/
USER grip
ENV BIND_ADDR=0.0.0.0:8080
EXPOSE 8080
ENTRYPOINT ["grip-api"]
