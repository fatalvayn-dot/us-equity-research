#!/usr/bin/env bash
# The caller serializes all closing issue writers by session.
set -euo pipefail
session="${ISSUE_SESSION:?}"
status="${ISSUE_STATUS:?}"
[[ "$session" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]
case "$status" in
  missing_expected_run|invalid_ledger|failed|partial) ;;
  *) exit 2 ;;
esac
title="ABD kapanış koşusu: $session"
old_missing="ABD kapanış koşusu beklenirken atlandı: $session"
old_failure="ABD kapanış BAŞARISIZ: $session"
old_partial="ABD kapanış KISMİ: $session"
# Include closed issues and avoid the asynchronous GitHub search index.
existing="$(gh api --paginate --slurp "repos/$GITHUB_REPOSITORY/issues?state=all&per_page=100")"
jq -e 'type == "array" and all(.[]; type == "array")' <<< "$existing" >/dev/null
if jq -e --arg title "$title" --arg m "$old_missing" --arg f "$old_failure" --arg p "$old_partial" \
  'any(.[][]; (.pull_request | not) and (.title == $title or .title == $m or .title == $f or .title == $p))' <<< "$existing" >/dev/null; then
  exit 0
fi
case "$status" in
  missing_expected_run) message='07:00 TSİ kesiminden sonra beklenen seansın doğrulanmış kalıcı kapanış kaydı yok.' ;;
  invalid_ledger) message='07:00 TSİ kesiminden sonra seansın kalıcı defteri doğrulanamadı.' ;;
  failed) message='Canlı kapanış koşusu doğrulanmış kalıcı kanıt üretemedi.' ;;
  partial) message='Doğrulanmış kapanış kaydı kalıcı yazıldı; sağlayıcı gözlem kapsamı KISMİ.' ;;
esac
printf -v body '%s\n\n%s\n\nDenetim: https://github.com/%s/actions/runs/%s\n\nCanlı koşu: https://github.com/%s/actions/workflows/us-close-forward-journal.yml (main, dry_run kapalı).' \
  "$message" 'Elle tetikleme son tarihi: seansın ertesi günü 08:00 TSİ' "$GITHUB_REPOSITORY" "$GITHUB_RUN_ID" "$GITHUB_REPOSITORY"
gh issue create --repo "$GITHUB_REPOSITORY" --title "$title" --body "$body"
