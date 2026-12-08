"""Check sealed US-forward records without changing the ledger or reading prices."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from equity_research.forward_closing import NY, close_for, closing_session_state, read, utc

ISTANBUL = ZoneInfo("Europe/Istanbul")
FIRST_DAY = date(2026, 12, 8)
DEADLINE = time(7)


def exempt_session(session):
    close = close_for(session)
    return close is None or close.astimezone(NY).time() != time(16)


def durable_record(journal, session):
    rows, _ = read(journal)
    state = closing_session_state(rows, session.isoformat())
    if state is None:
        return False
    first, _, targets, snapshots, shadows = state
    return (first.get("event_type") == "closing_run"
            and first.get("status") in {"BAŞARILI", "KISMİ"}
            and bool(targets and snapshots and shadows))


def inspect(journal, observed_at):
    local = utc(observed_at).astimezone(ISTANBUL)
    if local.date() < FIRST_DAY or local.time() < DEADLINE:
        return {"status": "not_due", "session": None}
    session = local.date() - timedelta(days=1)
    session_key = session.isoformat()
    try:
        if exempt_session(session):
            return {"status": "no_us_session", "session": session_key}
        if durable_record(journal, session):
            return {"status": "recorded", "session": session_key}
    except (OSError, ValueError, TypeError, KeyError):
        return {"status": "invalid_ledger", "session": session_key}
    return {"status": "missing_expected_run", "session": session_key}


def check_live_no_write(proof, prior, observed_at):
    """Only allow a live no-write if exempt or the same session is already durable."""
    status = proof.get("status")
    local_day = utc(observed_at).astimezone(NY).date()
    session = date.fromisoformat(proof["session"]) if proof.get("session") else local_day
    if session != local_day:
        return False
    if status == "ATLANDI":
        return exempt_session(session)
    return (status == "DEGISIKLIK_YOK" and bool(proof.get("session"))
            and durable_record(prior, session))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--live-no-write-proof", type=Path)
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    if args.live_no_write_proof:
        proof = json.loads(args.live_no_write_proof.read_text())
        if not check_live_no_write(proof, args.journal, now):
            raise SystemExit("BAŞARISIZ: normal ABD seansında canlı atlama veya doğrulanmamış kalıcı kayıt.")
        return
    print(json.dumps(inspect(args.journal, now), ensure_ascii=False))


if __name__ == "__main__":
    main()
