"""Check sealed US-forward records without changing the ledger or reading prices."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from equity_research.forward_closing import (NY, close_for, closing_deadline, closing_session_state,
                                              latest_completed_normal_session, select_closing_session, read, utc)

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
    now = utc(observed_at)
    local = now.astimezone(ISTANBUL)
    if local.date() < FIRST_DAY or local.time() < DEADLINE:
        return {"status": "not_due", "session": None}
    latest = latest_completed_normal_session(now)
    if latest is None:
        return {"status": "no_us_session", "session": None}
    # The 07:00 check is an observation, not the market-window cutoff.
    # If the latest normal session is still open, inspect its preceding expired
    # normal session instead. This lets unchanged morning crons detect misses.
    expired = latest if now >= closing_deadline(latest) else latest_completed_normal_session(close_for(latest))
    session = expired or latest
    session_key = session.isoformat()
    try:
        if durable_record(journal, session):
            return {"status": "recorded", "session": session_key}
    except (OSError, ValueError, TypeError, KeyError):
        if expired is not None:
            return {"status": "invalid_ledger", "session": session_key}
    if expired is None:
        return {"status": "window_open", "session": session_key}
    return {"status": "missing_expected_run", "session": session_key}


def check_live_no_write(proof, prior, observed_at):
    """Permit a verified no-op, not an unrecorded in-window skip."""
    status = proof.get("status")
    observed = utc(observed_at)
    evaluated = utc(proof.get("evaluated_at_utc", observed))
    if evaluated > observed:
        return False
    try:
        rows, _ = read(prior)
        day = select_closing_session(evaluated, rows)
        if status == "DEGISIKLIK_YOK":
            return (day is not None and proof.get("session") == day.isoformat()
                    and durable_record(prior, day))
        if status != "ATLANDI":
            return False
        if day is None:
            return not proof.get("session")
        # Existing partial coverage may be retried; no new observation or an
        # expired completion window must not turn an already durable record red.
        return (proof.get("session") == day.isoformat()
                and proof.get("reason") in {"eksik_semboller_icin_yeni_gozlem_yok",
                                            "seans_tamamlama_penceresi_disinda"}
                and durable_record(prior, day))
    except (OSError, ValueError, TypeError, KeyError):
        return False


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
