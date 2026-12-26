#!/bin/bash
set -euo pipefail
full=false;reused=false;prior=''
case "$GITHUB_REF" in refs/heads/main|refs/heads/repair/*-integration) full=true;; esac
if [ "$GITHUB_EVENT_NAME" = pull_request ];then full=true;fi
# A push of the same immutable SHA may reuse an earlier successful full gate.
# A failed/absent metadata lookup always leaves full verification enabled.
if [ "$full" = true ] && [ "$GITHUB_EVENT_NAME" = push ]; then
 runs=$(gh api "/repos/$GITHUB_REPOSITORY/actions/workflows/ci.yml/runs?head_sha=$GITHUB_SHA&status=success&per_page=30" 2>/dev/null || true)
 if [ -n "$runs" ]; then
  ids=$(jq -r --arg sha "$GITHUB_SHA" --arg current "$GITHUB_RUN_ID" '.workflow_runs[]? | select(.head_sha==$sha and .conclusion=="success" and ((.id|tostring)!=$current)) | .id' <<<"$runs" 2>/dev/null || true)
  for id in $ids;do
   jobs=$(gh api "/repos/$GITHUB_REPOSITORY/actions/runs/$id/jobs?per_page=100" 2>/dev/null || true)
   if [ -n "$jobs" ] && jq -e 'any(.jobs[]?; .name=="Frontend verification" and .conclusion=="success") and any(.jobs[]?; .name=="Full API regression" and .conclusion=="success")' <<<"$jobs" >/dev/null 2>&1;then
    reused=true;prior="$id";break
   fi
  done
 fi
fi
printf 'full=%s\nreused=%s\n' "$full" "$reused" >> "$GITHUB_OUTPUT"
if [ "$reused" = true ];then
 printf 'prior_run=%s\n' "$prior" >> "$GITHUB_OUTPUT"
 printf 'Verified prior full developer gate for exact SHA %s: run %s\n' "$GITHUB_SHA" "$prior"
else
 printf 'Developer verification scope for %s: full=%s (no prior gate reuse)\n' "$GITHUB_REF" "$full"
fi
