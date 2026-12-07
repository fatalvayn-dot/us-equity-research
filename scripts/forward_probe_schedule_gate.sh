#!/usr/bin/env bash
# Scheduled probes may skip only when the same phase and session have a passing artifact.
set -euo pipefail
workflow="$1"; artifact="$2"; report="$3"; mode="$4"; since="$5"; target_count="$6"
session="$(python -c 'from datetime import datetime, timezone; from scripts.us_market_data_probe import completed_session; print(completed_session(datetime.now(timezone.utc))[0])')"
runs="$(gh api --method GET "repos/$GITHUB_REPOSITORY/actions/workflows/$workflow/runs" \
  -f branch=main -f status=success -f "created=>=$since" -F per_page=30 \
  --jq '.workflow_runs[] | select(.event == "schedule" or .event == "workflow_dispatch") | .id')"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
for run in $runs; do
  [[ "$run" != "$GITHUB_RUN_ID" ]] || continue
  mkdir "$tmp/$run"
  if gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$artifact" --dir "$tmp/$run" >/dev/null 2>&1 &&
    jq -e --arg mode "$mode" --arg session "$session" --argjson target "$target_count" '
      .mode == $mode and .status == "pass" and .expected_session == $session and
      .requested_count == $target and (.successful_count * 100 >= $target * 90) and
      (.market_source_by_symbol.SPY == "alpaca_sip_daily") and .journal_writes == 0
    ' "$tmp/$run/$report" >/dev/null; then
    echo "$run"
    exit 0
  fi
done
exit 1
