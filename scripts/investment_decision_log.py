"""Private append-only investment thesis journal; no trades or autonomous learning.

Use a local path OUTSIDE the public repository for real user holdings or decisions.
A verified result is an observation, not proof of predictive skill.
"""
import argparse
import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

ACTIONS = {"AL", "TUT", "AZALT", "SAT", "BEKLE", "INCELE"}
MARKETS = {"ABD", "BIST", "AVRUPA"}
SYMBOL = re.compile(r"^[A-Z][A-Z0-9.\-]{0,18}$")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _timestamp(value, label):
    if not isinstance(value, str):
        raise ValueError(f"timezone-aware {label} required")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError(f"timezone-aware {label} required")
    return parsed


def verify_log(events):
    previous = "0" * 64
    theses = {}
    outcomes = set()
    if not isinstance(events, list):
        raise ValueError("journal must contain a list")
    for index, row in enumerate(events):
        if not isinstance(row, dict) or row.get("index") != index:
            raise ValueError("journal order invalid")
        if row.get("previous_sha256") != previous:
            raise ValueError("journal history changed")
        body = {k: v for k, v in row.items() if k != "sha256"}
        digest = hashlib.sha256(canonical(body).encode()).hexdigest()
        if digest != row.get("sha256"):
            raise ValueError("journal record tampered")
        event = row.get("event")
        if event not in ("thesis", "outcome"):
            raise ValueError("unknown journal event")
        validate_event(row, legacy_thesis=True)
        decision_id = row["decision_id"]
        as_of = _timestamp(row["as_of"], "event date")
        if event == "thesis":
            if decision_id in theses:
                raise ValueError("duplicate investment decision")
            due_at = _timestamp(row["due_at"], "review date") if "due_at" in row else None
            theses[decision_id] = (as_of, due_at)
        else:
            if decision_id not in theses:
                raise ValueError("outcome cannot precede decision")
            decided_at, due_at = theses[decision_id]
            if as_of <= decided_at:
                raise ValueError("outcome timestamp must follow decision")
            if due_at is not None and as_of < due_at:
                raise ValueError("review horizon has not been reached")
            key = (decision_id, due_at)
            if key in outcomes:
                raise ValueError("outcome already recorded for this decision and horizon")
            outcomes.add(key)
        previous = digest
    return previous


def validate_event(payload, *, legacy_thesis=False):
    if not isinstance(payload, dict) or payload.get("event") not in ("thesis", "outcome"):
        raise ValueError("thesis/outcome event required")
    if not isinstance(payload.get("decision_id"), str) or not re.fullmatch(
        r"[a-zA-Z0-9_.\-]{8,90}", payload["decision_id"]
    ):
        raise ValueError("stable decision identifier required")
    timestamp = _timestamp(payload.get("as_of"), "event date")
    if payload["event"] == "thesis":
        if ("due_at" in payload or not legacy_thesis):
            due_at = _timestamp(payload.get("due_at"), "review date")
            if due_at <= timestamp:
                raise ValueError("review date must follow decision date")
        if (payload.get("action") not in ACTIONS or payload.get("market") not in MARKETS
                or not isinstance(payload.get("symbol"), str)
                or not SYMBOL.fullmatch(payload["symbol"])
                or not isinstance(payload.get("rationale"), str)
                or len(payload["rationale"].strip()) < 20
                or not isinstance(payload.get("invalidation"), str)
                or len(payload["invalidation"].strip()) < 10
                or payload.get("participation_status") not in ("eligible", "ineligible", "unknown")):
            raise ValueError("complete and falsifiable thesis required")
        if (payload["action"] == "AL" and payload["participation_status"] != "eligible"):
            raise ValueError("unverified participation cannot receive buy approval")
    else:
        if (payload.get("result") not in ("correct", "incorrect", "inconclusive")
                or not isinstance(payload.get("evidence_url"), str)
                or not payload["evidence_url"].startswith("https://")
                or not isinstance(payload.get("analysis"), str)
                or len(payload["analysis"].strip()) < 20):
            raise ValueError("source-backed outcome review required")


def append_event(journal_path, event):
    validate_event(event)
    original = Path(journal_path)
    if original.is_symlink():
        raise ValueError("symlink journal not accepted")
    journal = original.resolve()
    if journal.is_file():
        events = json.loads(journal.read_text(encoding="utf-8"))
    else:
        events = []
    previous = verify_log(events)
    if event["event"] == "outcome":
        thesis = next((x for x in events
                       if x["event"] == "thesis" and x["decision_id"] == event["decision_id"]), None)
        if thesis is not None and "due_at" not in thesis:
            raise ValueError("legacy thesis has no predetermined review horizon")
    row = dict(event, index=len(events), previous_sha256=previous)
    row["sha256"] = hashlib.sha256(canonical(row).encode()).hexdigest()
    events.append(row)
    verify_log(events)
    journal.parent.mkdir(parents=True, exist_ok=True)
    temporary = journal.with_suffix(journal.suffix + ".tmp")
    temporary.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, 0o600)
    os.replace(temporary, journal)
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--journal", required=True, help="PRIVATE local path; never public GitHub")
    parser.add_argument("--event", required=True, help="JSON event file, not an account credential")
    args = parser.parse_args()
    if Path(args.journal).resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("real investment decisions must be stored outside public repo")
    event = json.loads(Path(args.event).read_text(encoding="utf-8"))
    row = append_event(args.journal, event)
    print(json.dumps({"index": row["index"], "sha256": row["sha256"]}))


if __name__ == "__main__":
    main()
