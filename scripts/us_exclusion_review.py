"""Select due, evidenced US exclusions without treating missing data as a new exclusion."""
import argparse
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re

REASONS = frozenset({
    "participation_confirmed_fail", "prohibited_activity_confirmed",
    "severe_distress_confirmed", "bankruptcy_or_composition_confirmed",
})
CIK = re.compile(r"[0-9]{10}")


def next_review(day):
    y, m = divmod(day.year * 12 + day.month - 1 + 6, 12)
    return date(y, m + 1, min(day.day, monthrange(y, m + 1)[1]))


def review_queue(registry, as_of, requested=()):
    """An explicit request allows review, never blanket reactivation."""
    seen = set()
    result = []
    for r in registry["exclusions"]:
        cik = r.get("issuer_id", "")
        checked = date.fromisoformat(r["last_confirmed_on"])
        due = next_review(checked)
        source = r.get("source_url", "")
        if (not CIK.fullmatch(cik) or int(cik) == 0 or cik in seen or checked > as_of
                or not source.startswith("https://") or r["reason"] not in REASONS
                or date.fromisoformat(r["review_due_on"]) != due):
            raise ValueError("invalid or unsupported definite exclusion")
        seen.add(cik)
        explicit = r["symbol"] in requested or cik in requested
        if explicit or due <= as_of:
            result.append({"symbol": r["symbol"], "issuer_id": cik, "due_on": due.isoformat(),
                           "trigger": "explicit_request" if explicit else "six_calendar_months",
                           "eligible_to_score": False})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", type=Path, required=True)
    p.add_argument("--as-of", type=date.fromisoformat, required=True)
    p.add_argument("--requested", action="append", default=[])
    a = p.parse_args()
    print(json.dumps(review_queue(json.loads(a.registry.read_bytes()), a.as_of, a.requested), indent=2))


if __name__ == "__main__":
    main()
