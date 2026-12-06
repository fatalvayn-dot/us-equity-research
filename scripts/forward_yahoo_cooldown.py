"""Read the latest live collector's rate-limit deadline from GitHub Actions."""
import argparse
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import re
import subprocess
from zipfile import BadZipFile, ZipFile

from equity_research.forward_closing import utc

# Both workflows share a concurrency group; the latest observed hard
# deadline can come from either read-only volume or actual publication.
LANES = (
    ("us-close-forward-journal.yml", "us-close-forward-proof", "close-proof.json", "live"),
    ("us-forward-volume-probe.yml", "us-forward-volume-probe", "us-forward-volume-probe.json", "provider_probe"),
)
MAX_PROOF_BYTES = 700_000
KEY = "market_yahoo_retry_not_before_utc"


def github_api(endpoint):
    return subprocess.run(["gh", "api", endpoint], check=True, capture_output=True, timeout=8).stdout


def lookup(repo, current_run, *, api=github_api):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[0-9]+", current_run):
        raise ValueError("invalid Actions lookup")
    root = f"repos/{repo}/actions"
    candidates = {}
    for workflow, receipt, member, mode in LANES:
        for event in ("schedule", "workflow_dispatch"):
            runs = json.loads(api(f"{root}/workflows/{workflow}/runs?"
                                  f"branch=main&event={event}&status=completed&per_page=10"))
            for row in runs["workflow_runs"]:
                if str(row["id"]) != current_run and row["head_branch"] == "main" and row["event"] == event:
                    candidates[row["id"]] = (row, receipt, member, mode)
    for row, receipt, member, mode in sorted(candidates.values(),
            key=lambda item: (item[0]["updated_at"], item[0]["id"]), reverse=True):
        artifacts = json.loads(api(f"{root}/runs/{row['id']}/artifacts?per_page=15"))
        for artifact in sorted(artifacts["artifacts"], key=lambda a: a["id"], reverse=True):
            if artifact["name"] != receipt or artifact["expired"]:
                continue
            raw = api(f"{root}/artifacts/{artifact['id']}/zip")
            if not raw or len(raw) > MAX_PROOF_BYTES:
                raise ValueError("invalid closing proof archive size")
            with ZipFile(BytesIO(raw)) as archive:
                entry = archive.getinfo(member)
                if entry.file_size > MAX_PROOF_BYTES:
                    raise ValueError("closing proof exceeds safe read limit")
                proof = json.loads(archive.read(entry))
            if KEY not in proof:
                continue
            if (proof.get("mode") != mode or proof.get("actions_run_id") != str(row["id"])
                    or proof.get("actions_run_attempt") != str(row["run_attempt"])):
                raise ValueError("Yahoo deadline evidence does not match its live run and attempt")
            deadline = proof[KEY]
            return (utc(deadline) if deadline else None), f"{row['id']}-{row['run_attempt']}"
    return None, None


def resolve(repo, run_id, now, *, api=github_api):
    try:
        return lookup(repo, run_id, api=api)
    except (ValueError, TypeError, KeyError, OSError, OverflowError, BadZipFile, subprocess.SubprocessError):
        # If the previous hard deadline cannot be read, use only the independent
        # fallback during this attempt. Never treat a failed lookup as no limit.
        return now + timedelta(minutes=60), "prior_rate_limit_state_unavailable"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    until, from_run = resolve(args.repo, args.run_id, now)
    inherited = until.isoformat() if until and until > now else None
    print(json.dumps({"not_before_utc": inherited, "source_run": from_run}))


if __name__ == "__main__":
    main()
