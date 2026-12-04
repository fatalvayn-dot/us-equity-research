"""Prepare bounded, restartable evidence batches for a US research milestone."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from equity_research.mvp import validate_candidates

MILESTONES = (200, 500, 1000, 2000)
STATES = {"full", "preliminary", "archived_financial_evidence", "needs_financial_evidence"}


def build_plan(roster, *, batch_size=25, completed=()):
    target = roster["milestone"]
    if type(target) is not int or target not in MILESTONES:
        raise ValueError("unknown US milestone")
    if type(batch_size) is not int or not 1 <= batch_size <= 100:
        raise ValueError("batch_size must be between 1 and 100")
    rows = roster["research"]
    excluded = roster["excluded"] + roster["held_out"]
    validate_candidates({"companies": rows + excluded})
    if (len(rows) != target or roster["research_only"] is not True
            or roster["participation_verified_count"] != 0
            or roster["investment_approved_count"] != 0):
        raise ValueError("milestone count or research-only guard failed")
    states = Counter(r["evidence_state"] for r in rows)
    if set(states) - STATES or dict(states) != roster["evidence_counts"]:
        raise ValueError("unexpected evidence state/count")
    if dict(Counter(r["origin"] for r in rows)) != roster["origin_counts"]:
        raise ValueError("unexpected origin count")
    todo = sorted(({"symbol": r["symbol"], "issuer_id": r["issuer_id"]} for r in rows
                   if r["evidence_state"] == "needs_financial_evidence"),
                  key=lambda r: (r["symbol"], r["issuer_id"]))
    expected = {(r["symbol"], r["issuer_id"]) for r in todo}
    completed_keys = [(r["symbol"], r["issuer_id"]) for r in completed]
    if len(set(completed_keys)) != len(completed_keys) or not set(completed_keys) <= expected:
        raise ValueError("completed records must match exact queued identities")
    # Partition the full queue before skipping completed entries. IDs and ordering
    # of all batches stay fixed across resumes, even if a whole batch is done.
    done = set(completed_keys)
    batches = [dict(batch_id=f"us{target}-{i//batch_size + 1:03}",
                    companies=[r for r in todo[i:i+batch_size]
                               if (r["symbol"], r["issuer_id"]) not in done])
               for i in range(0, len(todo), batch_size)]
    return dict(milestone=target, research_candidates=len(rows),
                evidence_counts=dict(states), queued=len(todo)-len(done),
                batches=[b for b in batches if b["companies"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roster", type=Path)
    parser.add_argument("--completed", type=Path, help="Prior verified checkpoint companies")
    parser.add_argument("--batch-size", type=int, default=25)
    args = parser.parse_args()
    raw = args.roster.read_bytes()
    completed = json.loads(args.completed.read_bytes())["companies"] if args.completed else []
    plan = build_plan(json.loads(raw), batch_size=args.batch_size, completed=completed)
    plan["roster_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
