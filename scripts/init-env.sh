#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then echo ".env already exists; not changing it."; exit 0; fi
umask 077
set -C
{
  printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'REDIS_PASSWORD=%s\n' "$(openssl rand -hex 24)"
  printf 'ADMIN_TOKEN=%s\n' "$(openssl rand -hex 32)"
  printf 'ADMIN_SUPPORT_TOKEN=%s\n' "$(openssl rand -hex 32)"
  printf 'ADMIN_ACTOR=local-operator\nWEB_PORT=4173\nPUBLIC_ORIGIN=http://localhost:4173\nCOOKIE_SECURE=false\nGRIP_SANDBOX_TENDER=false\nSTAFF_BOOTSTRAP_DISABLED=false\n'
} > .env
echo "Created private .env. Start: docker compose up --build -d"
