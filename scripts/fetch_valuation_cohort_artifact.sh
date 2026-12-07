#!/usr/bin/env bash
# Download only the exact Actions artifact (run, SHA-256, type and expiry).
set -euo pipefail
id="$1"; run="$2"; name="$3"; expected="$4"; out="$5"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
meta="$(gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id")"
if ! jq -e --argjson id "$id" --argjson run "$run" --arg name "$name" --arg digest "sha256:$expected" '
  .id==$id and .workflow_run.id==$run and .workflow_run.head_branch=="main" and
  .name==$name and .digest==$digest and .expired==false
' <<< "$meta" >/dev/null; then
  echo "::error::GitHub kanıt paketi kimliği veya SHA-256 uyuşmuyor (artifact $id, run $run)."
  exit 1
fi
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "$tmp"
printf '%s  %s\n' "$expected" "$tmp" | sha256sum -c
python - "$tmp" "$out" <<'PY'
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile
archive_path, output = sys.argv[1:]
with ZipFile(archive_path) as archive:
    names = archive.namelist()
    if len(names) != len(set(names)) or any(
            PurePosixPath(n).is_absolute() or ".." in PurePosixPath(n).parts or "\\" in n
            for n in names):
        raise ValueError("GitHub artifact dosya yolları geçersiz")
    Path(output).mkdir(parents=True, exist_ok=False)
    archive.extractall(output)
PY
