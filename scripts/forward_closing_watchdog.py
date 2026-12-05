"""Inspect the prior US session at 06:00 Istanbul; do not change its ledger."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from equity_research.forward_closing import close_for, read, utc

ISTANBUL = ZoneInfo("Europe/Istanbul")
FIRST_DAY = date(2026, 12, 8)


def inspect(journal, observed_at):
    local = utc(observed_at).astimezone(ISTANBUL)
    if local.date() < FIRST_DAY or local.time() < time(6):
        return {"status": "not_due", "session": None}
    session = local.date() - timedelta(days=1)
    if close_for(session) is None:
        return {"status": "no_us_session", "session": session.isoformat()}
    try:
        rows, _ = read(journal)
    except (OSError, ValueError, TypeError, KeyError):
        return {"status": "invalid_ledger", "session": session.isoformat()}
    session_key = session.isoformat()
    if any(row.get("kind") == "closing_run" and row.get("session") == session_key for row in rows):
        return {"status": "recorded", "session": session_key}
    return {"status": "missing_expected_run", "session": session_key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.journal, datetime.now(timezone.utc)), ensure_ascii=False))


if __name__ == "__main__":
    main()
