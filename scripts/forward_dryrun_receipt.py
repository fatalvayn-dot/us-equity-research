"""Record and recheck remote dry-lane proof; never open or write the live tree."""
import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

from scripts.verify_forward_close_proof import verify

ISTANBUL = ZoneInfo("Europe/Istanbul")
WINDOW = {date(2026, 12, 6), date(2026, 12, 7)}
HEX = re.compile(r"[0-9a-f]{40}")
ID = re.compile(r"[0-9]+-[0-9]+")


def create(run_dir, *, observed_at, dry_commit, live_before, live_after):
    if (not HEX.fullmatch(dry_commit) or live_before != live_after or
            (live_before and not HEX.fullmatch(live_before)) or observed_at.utcoffset() is None):
        raise ValueError("invalid remote ref proof or live ref changed")
    proof_path = run_dir / "proof.json"
    journal_path = run_dir / "journal.jsonl"
    proof = json.loads(proof_path.read_bytes())
    if not ID.fullmatch(run_dir.name) or proof.get("run_id") != run_dir.name:
        raise ValueError("wrong proof directory or run ID")
    verified_events = verify(journal_path, proof, dry_run=True)
    return dict(proof, proof_sha256=sha256(proof_path.read_bytes()).hexdigest(),
                journal_sha256=sha256(journal_path.read_bytes()).hexdigest(),
                workflow_permission_verified=True, persistence_verified=True,
                hash_chain_verified=True, live_ref_unchanged=True,
                dry_run_commit=dry_commit, validated_at_utc=observed_at.astimezone(timezone.utc).isoformat(),
                live_ref_before=live_before or None, live_ref_after=live_after or None,
                verified_events=verified_events)


def find_valid(root):
    for receipt in sorted((root / "runs").glob("*/verification.json"), reverse=True):
        try:
            recorded = json.loads(receipt.read_bytes())
            now = datetime.fromisoformat(recorded["validated_at_utc"])
            if now.utcoffset() is None or now.astimezone(ISTANBUL).date() not in WINDOW:
                continue
            replay = create(receipt.parent, observed_at=now, dry_commit=recorded["dry_run_commit"],
                            live_before=recorded["live_ref_before"] or "", live_after=recorded["live_ref_after"] or "")
            if recorded == replay:
                return recorded
        except (OSError, ValueError, TypeError, KeyError):
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    record = sub.add_parser("write"); record.add_argument("--run-dir", type=Path, required=True)
    record.add_argument("--dry-commit", required=True)
    record.add_argument("--live-before", required=True); record.add_argument("--live-after", required=True)
    scan = sub.add_parser("find"); scan.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "find":
        receipt = find_valid(args.state)
        if receipt is None:
            return 1
        print(json.dumps(receipt, ensure_ascii=False))
        return 0
    receipt = create(args.run_dir, observed_at=datetime.now(timezone.utc), dry_commit=args.dry_commit,
                     live_before=args.live_before, live_after=args.live_after)
    with (args.run_dir / "verification.json").open("x", encoding="utf-8") as out:
        json.dump(receipt, out, ensure_ascii=False, indent=2)
        out.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
