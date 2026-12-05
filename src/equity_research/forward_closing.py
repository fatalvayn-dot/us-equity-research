"""Versioned forward journal for US close research, not an order interface."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, DecimalException
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

GENESIS = "0" * 64
NY = ZoneInfo("America/New_York")
FIRST_CLOSE_RUN = datetime(2026, 12, 7, 23, tzinfo=timezone.utc)
HORIZONS = (21, 63, 126)
SCHEMA = "us-forward-journal-v1"
CALENDAR_SOURCE = "https://www.nyse.com/trade/hours-calendars"
HOLIDAYS = frozenset("""2026-12-25 2027-01-01 2027-01-18 2027-02-15 2027-03-26
2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24""".split())
EARLY = frozenset(("2026-12-24", "2027-11-26"))
MARKET_SOURCES = frozenset(("yfinance_daily", "yahoo_chart_daily", "stooq_daily"))
PENDING_PRICE_RULE = "first_regular_close_strictly_after_publication"
DIRECTIONS = ("yukari", "asagi")


def utc(value):
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("an aware timestamp is required")
    return parsed.astimezone(timezone.utc)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(obj):
    return sha256(canonical(obj).encode("utf-8")).hexdigest()


def close_for(day):
    if not date(2026, 12, 4) <= day <= date(2027, 12, 31):
        raise ValueError("reviewed NYSE regular-session calendar does not cover this date")
    if day.weekday() >= 5 or day.isoformat() in HOLIDAYS:
        return None
    return datetime.combine(day, time(13 if day.isoformat() in EARLY else 16), NY).astimezone(timezone.utc)


def number(value, *, positive=False, max_value=None):
    try:
        value = Decimal(str(value))
    except DecimalException as exc:
        raise ValueError("invalid price or score number") from exc
    if (not value.is_finite() or value < 0 or (positive and value == 0)
            or (max_value is not None and value > max_value)):
        raise ValueError("price or score out of bounds")
    return str(value)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("source or text required")
    return value.strip()


def text_list(value, *, nonempty=False):
    if not isinstance(value, list) or (nonempty and not value):
        raise ValueError("list required")
    return [text(item) for item in value]


def read(path):
    path = Path(path)
    if not path.exists():
        return [], b""
    raw = path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        raise ValueError("incomplete forward journal row")
    rows = [json.loads(line) for line in raw.splitlines()]
    head = GENESIS
    for row in rows:
        body = {key: value for key, value in row.items() if key != "hash"}
        if body.get("schema") != SCHEMA or body.get("prev") != head or row.get("hash") != digest(body):
            raise ValueError("forward journal integrity check failed")
        head = row["hash"]
    return rows, raw


def _seal(row, previous):
    body = dict(row, prev=previous, schema=SCHEMA)
    return dict(body, hash=digest(body))


def write_events(path, prior, previous_bytes, events):
    path = Path(path)
    head = prior[-1]["hash"] if prior else GENESIS
    sealed = []
    for event in events:
        row = _seal(event, head)
        head = row["hash"]
        sealed.append(row)
    # The live workflow serializes readers/writers and fast-forward pushes only.
    # Verify nothing changed between reading and appending.
    if (path.read_bytes() if path.exists() else b"") != previous_bytes:
        raise ValueError("forward journal changed during run")
    if sealed:
        with path.open("ab") as handle:
            handle.write("".join(canonical(row) + "\n" for row in sealed).encode("utf-8"))
        read(path)
    return sealed


def normalize_decision(row, published_at, session):
    """Only explicit externally reviewed decisions; no trade is emitted or inferred."""
    if row.get("decision_eligible") is not True or row.get("confidence") not in ("medium", "high"):
        raise ValueError("listed-only or low-confidence record cannot enter decisions")
    if row.get("score_type") not in ("full", "preliminary") or type(row.get("horizon_sessions")) is not int or row["horizon_sessions"] not in HORIZONS:
        raise ValueError("invalid score type or trading-session horizon")
    label = text(row.get("decision_label"))
    category = row.get("decision_category")
    if category not in ("buy", "sell", "watch", "wait"):
        raise ValueError("decision category required")
    if (category == "buy" or label.upper().split()[0] == "AL") and row.get("participation_verified") is not True:
        raise ValueError("current participation verification required")
    price_session = date.fromisoformat(row["price_session"])
    session_day = date.fromisoformat(session)
    previous = session_day - timedelta(days=1)
    while previous >= date(2026, 12, 4) and close_for(previous) is None:
        previous -= timedelta(days=1)
    allowed = {session_day}
    if previous >= date(2026, 12, 4):
        allowed.add(previous)
    if price_session not in allowed:
        raise ValueError("dated price not from current or previous verified market session")
    if row.get("signal_layers") != []:
        raise ValueError("no layer has passed the decision gate at launch")
    return {
        "kind": "decision", "published_at_utc": published_at, "session": session,
        "symbol": text(row.get("symbol")).upper(), "model_version": text(row.get("model_version")),
        "score_type": row["score_type"], "score": number(row.get("score"), max_value=100),
        "decision_label": label, "decision_category": category,
        "record_price": number(row.get("record_price"), positive=True),
        "price_session": row["price_session"], "price_source": text(row.get("price_source")),
        "target_price": number(row.get("target_price"), positive=True),
        "horizon_sessions": row["horizon_sessions"], "reason": text(row.get("reason")),
        "signal_layers": [], "coverage_pct": number(row.get("coverage_pct"), max_value=100),
        "confidence": row["confidence"], "risk_flags": text_list(row.get("risk_flags")),
        "participation_verified": row.get("participation_verified") is True,
        "entry_rule": PENDING_PRICE_RULE, "entry_price_status": "pending", "research_hypothesis": True,
        "investment_order": False,
    }


def closing_run(path, now, get_report, *, decisions=(), run_id):
    now = utc(now)
    day = now.astimezone(NY).date()
    if now < FIRST_CLOSE_RUN:
        return {"status": "ATLANDI", "reason": "ilk_canli_calisma_zamani_gelmedi", "new_shadow_count": 0}
    close = close_for(day)
    if close is None or now <= close:
        return {"status": "ATLANDI", "reason": "normal_seans_kapanisi_yok", "new_shadow_count": 0}
    session = day.isoformat()
    prior, raw_bytes = read(path)
    previous_run = next((row for row in reversed(prior) if row["kind"] == "closing_run" and row["session"] == session), None)
    if previous_run is not None:
        return {"status": "DEGISIKLIK_YOK", "reason": "seans_daha_once_islendi", "session": session,
                "previous_run_id": previous_run["run_id"], "data_sha256": previous_run["data_sha256"],
                "new_shadow_count": 0}
    report = get_report()
    published = utc(report["generated_at_utc"])
    # Use the actual report generation timestamp as publication lower bound; the
    # workflow publishes in this same evening. Refuse cache or historical input.
    if (report.get("mode") != "live_attempt" or published < now or published <= close
            or published.astimezone(NY).date() != day
            or published - now > timedelta(minutes=45)
            or type(report.get("decision_weight")) is not int or report.get("decision_weight") != 0):
        raise ValueError("current-session live, shadow-only report required")
    timestamp = published.isoformat()
    rows = {}
    for item in report.get("forecasts", []):
        if (item.get("asset_group") != "ABD_HISSE" or item.get("as_of") != session
                or item.get("source") not in MARKET_SOURCES or item.get("direction") not in DIRECTIONS
                or item.get("investment_advice") is not False):
            continue
        symbol = text(item.get("symbol"))
        if symbol in rows:
            raise ValueError("duplicate shadow symbol")
        rows[symbol] = {
            "symbol": symbol, "source": item["source"], "direction": item["direction"],
            "method": text(item.get("method")), "observation_close": number(item.get("close"), positive=True),
            "history_sha256": text(item.get("history_sha256")),
        }
    decisions = [normalize_decision(row, timestamp, session) for row in decisions]
    if not rows:
        return {"status": "BAŞARISIZ", "reason": "guncel_abd_seansinda_yeni_yon_tahmini_yok",
                "session": session, "new_shadow_count": 0}
    run_id = text(run_id)
    data_sha = digest({"session": session, "observations": rows,
                       "decisions": [{key: val for key, val in row.items() if key != "published_at_utc"} for row in decisions]})
    event_common = {"run_id": run_id, "data_sha256": data_sha}
    shadows = [dict(row, kind="shadow_prediction", layer="momentum", published_at_utc=timestamp,
                    session=session, horizon_sessions=5, decision_weight=0, entry_rule=PENDING_PRICE_RULE,
                    entry_price_status="pending", investment_order=False, **event_common)
               for _, row in sorted(rows.items())]
    events = shadows + [dict(row, **event_common) for row in decisions] + [
        dict(kind="closing_run", published_at_utc=timestamp, session=session, calendar_source=CALENDAR_SOURCE,
             regular_close_utc=close.isoformat(), new_shadow_count=len(shadows),
             decision_count=len(decisions), **event_common)]
    sealed = write_events(path, prior, raw_bytes, events)
    return {"status": "BAŞARILI", "session": session, "published_at_utc": timestamp,
            "calendar_source": CALENDAR_SOURCE, "regular_close_utc": close.isoformat(),
            "entry_rule": PENDING_PRICE_RULE, "data_sha256": data_sha, "run_id": run_id,
            "new_shadow_count": len(shadows), "shadow_hashes": [row["hash"] for row in sealed[:len(shadows)]],
            "decision_count": len(decisions), "journal_head": sealed[-1]["hash"]}


def append_correction(path, original_hash, replacement, *, recorded_at, reason):
    prior, before = read(path)
    original = next((item for item in prior if item.get("hash") == original_hash
                     and item.get("kind") == "decision"), None)
    if original is None:
        raise ValueError("correction must point to an existing decision")
    correction_at = utc(recorded_at)
    if correction_at <= utc(original["published_at_utc"]):
        raise ValueError("correction must be later than original publication")
    normalized = normalize_decision(replacement, original["published_at_utc"], original["session"])
    if normalized["symbol"] != original["symbol"] or normalized["horizon_sessions"] != original["horizon_sessions"]:
        raise ValueError("a correction cannot change symbol or horizon")
    return write_events(path, prior, before, [dict(kind="decision_correction",
        original_hash=original_hash, recorded_at_utc=correction_at.isoformat(),
        reason=text(reason), replacement=normalized, investment_order=False)])[0]
