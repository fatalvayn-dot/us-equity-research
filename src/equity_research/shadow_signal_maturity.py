"""Time-safe, research-only entry and result guard for shadow forecasts."""
from datetime import date, datetime
from decimal import Decimal
import re

SHA256 = re.compile(r"[a-f0-9]{64}")


def _timestamp(value):
    at = datetime.fromisoformat(value)
    if at.utcoffset() is None:
        raise ValueError("timezone required")
    return at


def evaluate_adjusted_shadow(observed_at, frozen_sessions, bars, horizon=5):
    """Use the first still-executable close, never the prior signal close.

    frozen_sessions must be a complete exchange calendar spanning the forecast,
    already reviewed for holiday/early-close timestamps. The caller must verify
    provider adjustment and dataset hash (the format check is not verification).
    """
    at = _timestamp(observed_at)
    if type(horizon) is not int or horizon <= 0:
        raise ValueError("positive session horizon required")
    sessions = [(date.fromisoformat(s["date"]), _timestamp(s["close_at"])) for s in frozen_sessions]
    if not sessions or sessions != sorted(sessions) or len({s[0] for s in sessions}) != len(sessions):
        raise ValueError("unique sessions in exchange order required")
    if any(a[1] >= b[1] for a, b in zip(sessions, sessions[1:])):
        raise ValueError("exchange timestamps must increase")
    # Insist the calendar begins before publication, so the true first close is not skipped.
    if sessions[0][1] > at:
        return {"status": "calendar_before_publication_missing"}
    entry = next((i for i, (_, t) in enumerate(sessions) if t > at), None)
    if entry is None or entry + horizon >= len(sessions):
        return {"status": "future_sessions_pending"}
    by_day = {date.fromisoformat(b["date"]): b for b in bars}
    if len(by_day) != len(bars):
        raise ValueError("duplicate adjusted price sessions")
    selected = [sessions[entry][0], sessions[entry + horizon][0]]
    if any(s not in by_day for s in selected):
        return {"status": "adjusted_price_evidence_pending", "sessions": [s.isoformat() for s in selected]}
    endpoints = [by_day[s] for s in selected]
    if any(x.get("adjustment") != "splits_and_dividends"
           or not x.get("source_url", "").startswith("https://")
           or not SHA256.fullmatch(x.get("source_sha256", "")) for x in endpoints):
        return {"status": "adjusted_price_evidence_pending", "sessions": [s.isoformat() for s in selected]}
    if len({(r["source_url"], r["source_sha256"], r.get("currency")) for r in endpoints}) != 1 or not endpoints[0].get("currency"):
        return {"status": "incompatible_adjusted_price_vintages"}
    prices = [Decimal(str(x["close"])) for x in endpoints]
    if any(not p.is_finite() or p <= 0 for p in prices):
        return {"status": "invalid_adjusted_prices"}
    ret = prices[1] / prices[0] - 1
    return {"status": "evaluated_shadow_only", "entry": endpoints[0], "exit": endpoints[1],
            "entry_close_at": sessions[entry][1].isoformat(),
            "exit_close_at": sessions[entry + horizon][1].isoformat(), "return": str(ret),
            "actual": "yukari" if ret > 0 else "asagi" if ret < 0 else "duz",
            "decision_weight": 0}
