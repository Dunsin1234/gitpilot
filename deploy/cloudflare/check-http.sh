#!/usr/bin/env bash
set -euo pipefail
base=${1:?Supply the demo origin without a trailing slash}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# During rollout a healthy edge may briefly serve the previous index.
for attempt in {1..12}; do
  if [[ "$(curl -sS --max-time 8 "$base/healthz" -o "$tmp/health" -w '%{http_code}')" == 200 ]] &&
     grep -qx ok "$tmp/health" &&
     [[ "$(curl -sS --max-time 8 "$base/" -o "$tmp/index.html" -w '%{http_code}')" == 200 ]] &&
     [[ -s "$tmp/index.html" ]] &&
     [[ -z "${2:-}" || "$(sha256sum "$tmp/index.html" | cut -d ' ' -f1)" == "$2" ]]; then
    break
  fi
  if [[ $attempt == 12 ]]; then
    echo 'Health or release fingerprint check failed' >&2
    exit 1
  fi
  sleep 5
done

for path in /api /api/ /api/v1/auth/me /backend/ready; do
  status=$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "$base$path")
  if [[ $status != 404 ]]; then
    echo "Expected 404 for $path, received $status" >&2
    exit 1
  fi
done
