#!/usr/bin/env bash
# Pull every repo in repos.conf, rebuild the staging tree, re-index changes.
#
#   kb_sync.sh            run forever, every $KB_SYNC_INTERVAL seconds (default 300)
#   kb_sync.sh --once     run a single pass and exit
#
# repos.conf: one repo per line, "NAME CATEGORY GIT_URL [BRANCH]"; '#' starts a comment.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KB_DATA="${KB_DATA:-/data}"
KB_REPOS_CONF="${KB_REPOS_CONF:-/config/repos.conf}"
KB_SYNC_INTERVAL="${KB_SYNC_INTERVAL:-300}"
PYTHON="${PYTHON:-python3}"

log() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }

sync_once() {
  local stage_args=() name category url branch dir
  mkdir -p "$KB_DATA/repos"
  while read -r name category url branch _ || [[ -n "${name:-}" ]]; do
    [[ -z "${name:-}" || "$name" == \#* ]] && continue
    branch="${branch:-main}"
    dir="$KB_DATA/repos/$name"
    if [[ -d "$dir/.git" ]]; then
      if ! git -C "$dir" fetch --quiet --depth 1 origin "$branch" ||
         ! git -C "$dir" reset --quiet --hard FETCH_HEAD; then
        log "WARN $name: fetch failed, indexing the last good checkout"
      fi
    elif ! git clone --quiet --depth 1 --branch "$branch" "$url" "$dir"; then
      log "WARN $name: clone failed, skipping"
      continue
    fi
    log "$name @ $(git -C "$dir" rev-parse --short HEAD)"
    stage_args+=(--repo "$name=$category=$dir")
  done < "$KB_REPOS_CONF"

  if [[ ${#stage_args[@]} -eq 0 ]]; then
    log "ERROR no repo could be checked out; leaving the index untouched"
    return 1
  fi
  "$PYTHON" "$HERE/kb_stage.py" --dest "$KB_DATA/staging" "${stage_args[@]}"
  gnosis-mcp ingest "$KB_DATA/staging" --embed --prune 2>&1 | grep -E 'Done:|Pruned|Embedded|error' || true
}

if [[ "${1:-}" == "--once" ]]; then
  sync_once
  exit $?
fi

while true; do
  sync_once || log "sync pass failed"
  sleep "$KB_SYNC_INTERVAL"
done
