"""Versioned forward journal for US close research, not an order interface."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, DecimalException
from hashlib import sha256
import json
import re
from pathlib import Path
from zoneinfo import ZoneInfo

from equity_research import cyclical_normalization
from equity_research.cyclical_risk import FLAG as CYCLE_FLAG
from equity_research.forward_cycle_overlay import verify_binding as verify_cycle_binding
from equity_research.forward_score_policy import KNOWN_FLAG, VERSION as SCORE_VERSION, metadata as policy_metadata

from equity_research.forward_universe import ENTRY_KEY, EVIDENCE_DATE_KEY, VERSION_KEY, event_metadata

GENESIS = "0" * 64
NY = ZoneInfo("America/New_York")
ISTANBUL = ZoneInfo("Europe/Istanbul")
FIRST_CLOSE_RUN = datetime(2026, 12, 7, 23, tzinfo=timezone.utc)
HORIZONS = (21, 63, 126)
STALE_SCORE_WARNING = "ESKİ PUAN GİRDİSİ"
MIN_CLOSING_COVERAGE = 90
SCHEMA = "us-forward-journal-v1"
CALENDAR_SOURCE = "https://www.nyse.com/trade/hours-calendars"
HOLIDAYS = frozenset("""2026-12-25 2027-01-01 2027-01-18 2027-02-15 2027-03-26
2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24""".split())
EARLY = frozenset(("2026-12-24", "2027-11-26"))
MARKET_SOURCES = frozenset(("yfinance_daily", "yahoo_chart_daily", "stooq_daily", "alpaca_sip_daily"))
OBSERVATION_BASIS = {"yahoo_chart_daily": "yahoo_raw_regular_close",
                     "stooq_daily": "stooq_latest_daily_adjusted_series_not_raw",
                     "alpaca_sip_daily": "alpaca_sip_adjustment_all_not_published"}

PENDING_PRICE_RULE = "first_regular_close_strictly_after_publication"
DIRECTIONS = ("yukari", "asagi", "kararsiz")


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
    if not date(2026, 12, 1) <= day <= date(2027, 12, 31):
        raise ValueError("reviewed NYSE regular-session calendar does not cover this date")
    if day.weekday() >= 5 or day.isoformat() in HOLIDAYS:
        return None
    return datetime.combine(day, time(13 if day.isoformat() in EARLY else 16), NY).astimezone(timezone.utc)


def month_cohort_date(day: date) -> date:
    first = day.replace(day=1)
    while close_for(first) is None:
        first += timedelta(days=1)
    return first


def iso_day(value, label):
    value = text(value)
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(label + " must be an ISO calendar date")
    return parsed


def coverage_pct(observed, target):
    if not target:
        return 0.0
    return float((Decimal(observed) * 100 / Decimal(target)).quantize(Decimal("0.01")))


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
    while previous >= date(2026, 12, 1) and close_for(previous) is None:
        previous -= timedelta(days=1)
    allowed = {session_day}
    if previous >= date(2026, 12, 1):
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


def normalized_score(row):
    """Validate an already sourced financial score without re-ranking it."""
    symbol = text(row.get("symbol")).upper()
    issuer = text(row.get("issuer_id"))
    confidence = row.get("confidence")
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}", symbol) or symbol == "SPY" or not re.fullmatch(r"[0-9]{10}", issuer):
        raise ValueError("unverified US listing identity in score input")
    if row.get("score_type") not in ("full", "preliminary") or confidence not in ("very_low", "low", "medium", "high"):
        raise ValueError("score input must be a scored company")
    ranking = row.get("ranking_eligible")
    decision = row.get("decision_eligible")
    if type(ranking) is not bool or type(decision) is not bool:
        raise ValueError("explicit score eligibility gates required")
    if confidence == "very_low" and (ranking or decision or row["score_type"] != "preliminary"):
        raise ValueError("very-low-confidence score is list-only")
    normalized = {
        "symbol": symbol, "issuer_id": issuer, "model_version": text(row.get("model_version")),
        "score_type": row["score_type"], "score": number(row.get("score"), max_value=100),
        "coverage_pct": number(row.get("coverage_pct"), max_value=100),
        "confidence": confidence, "ranking_eligible": ranking, "decision_eligible": decision,
        "risk_flags": text_list(row.get("risk_flags")), "score_source": text(row.get("score_source")),
        "puan_hesap_tarihi": iso_day(row.get("puan_hesap_tarihi"), "score calculation date").isoformat(),
    }
    variants = cyclical_normalization.validate_variants(row.get("score_variants"), normalized["score"])
    if variants is not None:
        normalized["score_variants"] = variants
    return normalized


def _decision_rows(rows, score_map, timestamp, session, cohort):
    prepared = []
    seen = set()
    for row in rows:
        normalized = normalize_decision(row, timestamp, session)
        source = score_map.get(normalized["symbol"])
        if (source is None or not source["decision_eligible"]
                or any(normalized[field] != source[field] for field in
                       ("model_version", "score_type", "score", "coverage_pct", "confidence"))):
            raise ValueError("reviewed decision is not tied to an eligible scored issuer")
        if cyclical_normalization.requires_review(source, normalized, decision_date=session):
            raise ValueError("normalized cyclical valuation is required for positive reviewed labels")
        key = normalized["symbol"], normalized["horizon_sessions"]
        if key in seen:
            raise ValueError("duplicate reviewed decision and horizon")
        seen.add(key)
        prepared.append(dict(normalized, issuer_id=source["issuer_id"], kohort_tarihi=cohort,
                             kohort_uygun=session == cohort and source[ENTRY_KEY] <= cohort
                             and not (source.get(KNOWN_FLAG) or source.get("kohort_geçiş_kaydı")),
                             puan_hesap_tarihi=source["puan_hesap_tarihi"],
                             **{key: source[key] for key in (VERSION_KEY, ENTRY_KEY, EVIDENCE_DATE_KEY)},
                             stale_score=source["stale_score"], score_warnings=source["score_warnings"],
                             **{k: source[k] for k in (SCORE_VERSION, KNOWN_FLAG, "kohort_geçiş_kaydı",
                                    "puan_girişi_kanıt_sha256") if k in source}))
    return prepared


def _empty(status, reason, **extra):
    return dict(dict(status=status, reason=reason, new_shadow_count=0, shadow_hashes=[],
                     score_snapshot_count=0, snapshot_hashes=[], score_snapshot_hashes=[],
                     undecided_count=0, decision_count=0, observed_shadow_count=0,
                     target_shadow_count=0, shadow_coverage_pct=0.0), **extra)


def closing_deadline(day):
    """Stop one hour before the next NYSE trading-day open, including shortened days."""
    next_day = day + timedelta(days=1)
    while close_for(next_day) is None:
        next_day += timedelta(days=1)
    return utc(datetime.combine(next_day, time(9, 30), NY)) - timedelta(hours=1)


def latest_completed_normal_session(now):
    """Resolve the most recent completed, non-exempt session without calendar guessing."""
    now = utc(now)
    day = now.astimezone(NY).date()
    first = FIRST_CLOSE_RUN.astimezone(NY).date()
    while day >= first:
        close = close_for(day)
        if close is not None and close.astimezone(NY).time() == time(16) and close < now:
            return day
        day -= timedelta(days=1)
    return None


def select_closing_session(now, rows=()):
    """Select the sole open normal-session window, or a recorded session for a no-op.

    Windows cannot overlap: each ends before the next trading day's open.
    Expired missing sessions are never selected or backfilled.
    """
    now = utc(now)
    if now < FIRST_CLOSE_RUN:
        return None
    day = latest_completed_normal_session(now)
    if day is None:
        return None
    if now < closing_deadline(day):
        return day
    # An expired, already recorded session may be acknowledged but never written.
    if any(row.get("kind") == "closing_run" and row.get("session") == day.isoformat()
           for row in rows):
        return day
    return None


def session_has_complete_record(rows, day):
    if day is None:
        return False
    state = closing_session_state(rows, day.isoformat())
    return bool(state and len(state[2]) == len(state[4]))


def _report_publication(report, now, close, day, *, dry_run=False):
    published = utc(report["generated_at_utc"])
    if (report.get("mode") != ("dry_run" if dry_run else "live_attempt") or published < now or published <= close
            or (dry_run and published.astimezone(NY).date() != day)
            or published - now > timedelta(minutes=45)
            or (not dry_run and published >= closing_deadline(day))
            or type(report.get("decision_weight")) is not int or report.get("decision_weight") != 0):
        raise ValueError("current-session live, shadow-only report required")
    return published


def _shadow_rows(report, targets, session, memberships, *, dry_run):
    rows = {}
    for item in report.get("forecasts", []):
        symbol = text(item.get("symbol")).upper()
        if (symbol not in targets or item.get("as_of") != session
                or item.get("source") not in MARKET_SOURCES or item.get("direction") not in DIRECTIONS
                or item.get("investment_advice") is not False
                or item.get("asset_group") != ("benchmark" if symbol == "SPY" else "ABD_HISSE")):
            continue
        if symbol in rows:
            raise ValueError("duplicate shadow symbol")
        history_digest = text(item.get("history_sha256"))
        if not re.fullmatch(r"[0-9a-f]{64}", history_digest):
            raise ValueError("unverified historical input digest")
        validated_close = number(item.get("close"), positive=True)
        # Public receipts preserve source and digest, never Alpaca market prices.
        price = {} if item["source"] == "alpaca_sip_daily" else {"observation_close":validated_close}
        rows[symbol] = {
            "symbol": symbol, "source": item["source"], "direction": item["direction"],
            "abstained": item["direction"] == "kararsiz", "benchmark": symbol == "SPY",
            "method": text(item.get("method")), **price,
            "history_sha256": history_digest,
            **({"observation_close_basis": OBSERVATION_BASIS[item["source"]]}
               if not dry_run and "market_provider_http_counts" in report and item["source"] in OBSERVATION_BASIS else {}),
            **memberships[symbol],
        }
    return rows


def closing_session_state(rows, session):
    """Resolve frozen targets and prior observations solely from the sealed ledger."""
    scoped = [row for row in rows if row.get("session") == session]
    markers = [r for r in scoped if r.get("kind") in {"closing_run", "closing_completion"}]
    if not markers:
        return None
    first, latest = markers[0], markers[-1]
    if first["kind"] != "closing_run" or any(r["kind"] != "closing_completion" for r in markers[1:]):
        raise ValueError("ambiguous closing session markers")
    snapshots = [r for r in scoped if r.get("kind") == "score_snapshot"]
    targets = sorted({r["symbol"] for r in snapshots} | {"SPY"})
    shadows = {r["symbol"]: r for r in scoped if r.get("kind") == "shadow_prediction"}
    if (len(shadows) != sum(r.get("kind") == "shadow_prediction" for r in scoped)
            or len(snapshots) != len(targets) - 1
            or any(r.get("run_id") != first["run_id"] for r in snapshots)
            or targets != first.get("shadow_universe_symbols", targets)
            or not shadows.keys() <= set(targets)
            or len(targets) != first.get("target_shadow_count")
            or len(shadows) != latest.get("observed_shadow_count")):
        raise ValueError("frozen closing session membership or coverage is inconsistent")
    return first, latest, targets, snapshots, shadows


def _attempt_telemetry(report, observed, attempt):
    if "market_provider_http_counts" not in report:
        return {}
    def sources(rows):
        return {symbol: row["source"] for symbol, row in sorted(rows.items())}
    def bases(rows):
        return {symbol: row["observation_close_basis"] for symbol, row in sorted(rows.items())
                if "observation_close_basis" in row}
    return {"market_provider_http_counts": report["market_provider_http_counts"],
            "market_yahoo_retry_not_before_utc": report.get("market_yahoo_retry_not_before_utc"),
            "market_source_by_symbol": sources(observed), "market_price_basis_by_symbol": bases(observed),
            "attempt_market_source_by_symbol": sources(attempt), "attempt_market_price_basis_by_symbol": bases(attempt)}


def _finish_closing_session(path, prior, raw_bytes, state, now, day, close, get_report, run_id, universe, scores):
    first, latest, targets, snapshots, prior_shadows = state
    session = day.isoformat()
    pending = [symbol for symbol in targets if symbol not in prior_shadows]
    if not pending:
        return _empty("DEGISIKLIK_YOK", "seans_daha_once_islendi", session=session,
                      previous_run_id=latest["run_id"], data_sha256=latest["data_sha256"],
                      session_complete=True, session_completed_run_id=latest["run_id"],
                      observed_shadow_count=len(prior_shadows), target_shadow_count=len(targets),
                      shadow_coverage_pct=100.0, missing_shadow_count=0, missing_shadow_symbols=[],
                      shadow_universe_symbols=targets)
    if now >= closing_deadline(day):
        return _empty("ATLANDI", "seans_tamamlama_penceresi_disinda", session=session)
    if (not universe or universe["synthetic"] or utc(universe["effective_at"]) > now
            or universe["version"] != first.get(VERSION_KEY)
            or universe["manifest_sha256"] != first.get("evren_manifest_sha256")
            or set(universe["members"]) != set(targets)):
        raise ValueError("completion requires the original frozen session manifest")
    ids = [(row["symbol"], row["issuer_id"]) for row in snapshots]
    supplied = [(row["symbol"], row["issuer_id"]) for row in map(normalized_score, scores)]
    if (sorted(supplied) != sorted(ids)
            or any(universe["members"][symbol]["issuer_id"] != cik for symbol, cik in ids)):
        raise ValueError("completion requires the original frozen session roster")
    memberships = {symbol: event_metadata(universe, symbol) for symbol in targets}
    bound = (*snapshots, *prior_shadows.values())
    if any(any(row.get(key) != value for key, value in memberships[row["symbol"]].items()) for row in bound):
        raise ValueError("completion requires the original frozen session memberships")
    run_id = text(run_id)
    if any(r.get("run_id") == run_id for r in prior):
        raise ValueError("completion run ID already exists")
    report = get_report(tuple(pending))
    published = _report_publication(report, now, close, day)
    if published <= utc(latest["published_at_utc"]):
        raise ValueError("completion publication must follow the prior closing marker")
    fresh = _shadow_rows(report, pending, session, memberships, dry_run=False)
    observed = dict(prior_shadows, **fresh)
    missing = [symbol for symbol in pending if symbol not in fresh]
    counts = dict(observed_shadow_count=len(observed), target_shadow_count=len(targets),
                  shadow_coverage_pct=coverage_pct(len(observed), len(targets)), missing_shadow_count=len(missing),
                  session_complete=not missing, missing_shadow_symbols=missing, shadow_universe_symbols=targets,
                  new_shadow_count=len(fresh), score_snapshot_count=0, decision_count=0,
                  prior_observed_shadow_count=len(prior_shadows), initial_run_id=first["run_id"],
                  initial_closing_hash=first["hash"], previous_closing_hash=latest["hash"],
                  completion_run_id=run_id, session_completed_run_id=None if missing else run_id,
                  undecided_count=sum(r["abstained"] for r in observed.values()),
                  new_undecided_count=sum(r["abstained"] for r in fresh.values()))
    telemetry = _attempt_telemetry(report, observed, fresh)
    if not fresh:
        return _empty("ATLANDI", "eksik_semboller_icin_yeni_gozlem_yok", session=session,
                      event_type="closing_completion", **counts, **telemetry)
    status = "KISMİ" if len(observed) * 100 < MIN_CLOSING_COVERAGE * len(targets) else "BAŞARILI"
    data_sha = digest({"session": session, "observations": fresh, "initial_closing_hash": first["hash"],
                       "previous_closing_hash": latest["hash"], "frozen_target_symbols": targets})
    common = dict(session=session, published_at_utc=published.isoformat(), run_id=run_id, data_sha256=data_sha)
    shadows = [dict(row, kind="shadow_prediction", layer="momentum", horizon_sessions=5, decision_weight=0,
                    entry_rule=PENDING_PRICE_RULE, entry_price_status="pending", investment_order=False,
                    **common) for _, row in sorted(fresh.items())]
    marker = dict(kind="closing_completion", status=status, calendar_source=CALENDAR_SOURCE,
                  regular_close_utc=close.isoformat(), **{VERSION_KEY: first[VERSION_KEY],
                  "evren_manifest_sha256": first["evren_manifest_sha256"]},
                  **counts, **telemetry, **common)
    sealed = write_events(path, prior, raw_bytes, shadows + [marker])
    return {**{key: value for key, value in marker.items() if key != "kind"}, "mode": "live",
            "event_type": "closing_completion", "entry_rule": PENDING_PRICE_RULE,
            "shadow_hashes": [row["hash"] for row in sealed[:-1]], "snapshot_hashes": [],
            "score_snapshot_hashes": [], "journal_head": sealed[-1]["hash"]}


def closing_run(path, now, get_report, *, decisions=(), run_id, scores=(), manual_reviews=(), dry_run=False, score_metadata=None, universe=None, score_policy=None, cycle_overlay=None):
    now = utc(now)
    if now < FIRST_CLOSE_RUN and not dry_run:
        return _empty("ATLANDI", "ilk_canli_calisma_zamani_gelmedi")
    prior, raw_bytes = read(path)
    day = now.astimezone(NY).date() if dry_run else select_closing_session(now, prior)
    if day is None:
        return _empty("ATLANDI", "bekleyen_seans_yok")
    close = close_for(day)
    if close is None or now <= close:
        return _empty("ATLANDI", "normal_seans_kapanisi_yok")
    session = day.isoformat()
    previous_run = next((row for row in reversed(prior) if row["kind"] == "closing_run" and row["session"] == session), None)
    if previous_run is not None:
        if dry_run:
            return _empty("DEGISIKLIK_YOK", "seans_daha_once_islendi", session=session,
                          previous_run_id=previous_run["run_id"], data_sha256=previous_run["data_sha256"])
        return _finish_closing_session(path, prior, raw_bytes, closing_session_state(prior, session), now, day,
                                       close, get_report, run_id, universe, scores)
    if not dry_run and now >= closing_deadline(day):
        return _empty("ATLANDI", "seans_tamamlama_penceresi_disinda", session=session)
    roster = {}
    identities = set()
    for item in scores:
        item = normalized_score(item)
        if item["symbol"] in roster or item["issuer_id"] in identities:
            raise ValueError("duplicate verified score issuer or symbol")
        roster[item["symbol"]] = item
        identities.add(item["issuer_id"])
    if not roster:
        return _empty("BAŞARISIZ", "dogrulanmis_puan_anlik_kaydi_yok", session=session)
    targets = sorted(set(roster) | {"SPY"})
    if (not universe or bool(universe["synthetic"]) != bool(dry_run)
            or utc(universe["effective_at"]) > now or set(universe["members"]) != set(targets)
            or any(universe["members"][sym]["issuer_id"] != row["issuer_id"] for sym, row in roster.items())):
        raise ValueError("current exact versioned universe is required for every closing write")
    universe_proof = {VERSION_KEY: universe["version"], "evren_manifest_sha256": universe["manifest_sha256"],
                      "evren_değişikliği": None if any(row["kind"] == "closing_run" and
                         row.get(VERSION_KEY) == universe["version"] for row in prior) else universe["last_change"]}
    memberships = {symbol: event_metadata(universe, symbol) for symbol in targets}
    report = get_report(tuple(targets))
    published = _report_publication(report, now, close, day, dry_run=dry_run)
    timestamp = published.isoformat()
    cohort = month_cohort_date(day).isoformat()
    input_meta = dict(score_metadata or {})
    input_generated = input_meta.get("generated_at")
    input_reference = input_generated or input_meta.get("reference_at")
    input_age = None if input_reference is None else published - utc(input_reference)
    if input_age is not None and input_age < timedelta():
        raise ValueError("score input provenance is after publication")
    input_stale = input_age is not None and input_age > timedelta(days=7)
    for symbol, row in roster.items():
        row.update(memberships[symbol])
        row.update(policy_metadata(score_policy, row["issuer_id"], day))
        if row.get("score_variants"):
            verify_cycle_binding(row["score_variants"], row["issuer_id"], day)
        research = (cycle_overlay or {}).get(row["issuer_id"])
        if research:
            row["döngüsel_v1_araştırma_varyantı"] = research
            if CYCLE_FLAG not in row["risk_flags"]:
                row["risk_flags"].append(CYCLE_FLAG)
        if CYCLE_FLAG in row["risk_flags"] and not row.get("score_variants"):
            row["score_variants"] = cyclical_normalization.missing_variant(
                row["score"], "current_manifest_has_no_verified_normalized_valuation")
        score_day = iso_day(row["puan_hesap_tarihi"], "score calculation date")
        if score_day > day:
            raise ValueError("score calculation date is after publication")
        row["stale_score"] = input_stale or (day - score_day).days > 7
        row["score_warnings"] = [STALE_SCORE_WARNING] if row["stale_score"] else []
    stale_count = sum(row["stale_score"] for row in roster.values())
    proof_metadata = {
        "kohort_tarihi": cohort, "kohort_uygun": session == cohort, "observed_shadow_count": 0, "target_shadow_count": len(targets),
        "shadow_coverage_pct": 0.0, "score_input_mode": input_meta.get("mode"),
        "score_input_generated_at": input_generated, "score_input_reference_at": input_reference,
        "score_input_model_version": input_meta.get("model_version"), "score_input_stale": input_stale,
        "stale_score_count": stale_count, "warnings": [STALE_SCORE_WARNING] if stale_count else [],
        **universe_proof,
    }
    if score_policy:
        affected = sorted(symbol for symbol, row in roster.items() if row.get(KNOWN_FLAG))
        proof_metadata.update({SCORE_VERSION: score_policy[SCORE_VERSION],
                               "puan_girişi_kanıt_sha256": score_policy["sha256"],
                               "puan_girişi_yan_dosya_rev": score_policy["revision"],
                               "v1_bilinen_eşleme_farkı_sayı": len(affected),
                               "v1_bilinen_eşleme_farkı_semboller": affected,
                               "kohort_geçiş_kaydı": score_policy[SCORE_VERSION] == "v1" or day < date(2027, 1, 4)})
        proof_metadata["kohort_uygun"] &= not proof_metadata["kohort_geçiş_kaydı"]
    if cycle_overlay:
        proof_metadata["döngüsel_v1_araştırma_varyantı_sayı"] = len(cycle_overlay)
    rows = _shadow_rows(report, targets, session, memberships, dry_run=dry_run)
    if not dry_run and "market_provider_http_counts" in report:
        proof_metadata["market_provider_http_counts"] = report["market_provider_http_counts"]
        proof_metadata["market_yahoo_retry_not_before_utc"] = report.get("market_yahoo_retry_not_before_utc")
        proof_metadata["market_source_by_symbol"] = {symbol: row["source"] for symbol, row in sorted(rows.items())}
        proof_metadata["market_price_basis_by_symbol"] = {
            symbol: row["observation_close_basis"] for symbol, row in sorted(rows.items())
            if "observation_close_basis" in row}
    decision_input_missing = not (decisions or manual_reviews)
    if not rows:
        return _empty("BAŞARISIZ", "guncel_abd_seansinda_yeni_gozlem_yok", session=session,
                      shadow_universe_symbols=targets, missing_shadow_symbols=targets,
                      decision_input_missing=decision_input_missing, **proof_metadata)
    if len(manual_reviews) > 20:
        raise ValueError("review input exceeds the top-20 review limit")
    approved = []
    for review in manual_reviews:
        if review.get("approved") is True and review.get("review_complete") is True:
            text(review.get("review_source"))
            approved.extend(review.get("decisions", []))
    decisions = _decision_rows([*decisions, *approved], roster, timestamp, session, cohort)
    run_id = text(run_id)
    data_sha = digest({"session": session, "observations": rows, "scores": roster,
                       "universe": universe_proof,
                       "decisions": [{k: v for k, v in row.items() if k != "published_at_utc"} for row in decisions]})
    event_common = {"run_id": run_id, "data_sha256": data_sha}
    pending_entry = dict(published_at_utc=timestamp, session=session, entry_rule=PENDING_PRICE_RULE,
                         entry_price_status="pending", investment_order=False, **event_common)
    shadows = [dict(row, kind="shadow_prediction", layer="momentum", horizon_sessions=5,
                    decision_weight=0, **pending_entry) for _, row in sorted(rows.items())]
    snapshots = [dict(row, kind="score_snapshot", horizons_sessions=list(HORIZONS), decision_label=None,
                      target_price=None, research_hypothesis=True, kohort_tarihi=cohort,
                      kohort_uygun=session == cohort and row[ENTRY_KEY] <= cohort
                      and not (row.get(KNOWN_FLAG) or row.get("kohort_geçiş_kaydı")), **pending_entry)
                 for _, row in sorted(roster.items())]
    missing = sorted(set(targets) - rows.keys())
    undecided_count = sum(row["abstained"] for row in rows.values())
    observed = len(shadows)
    target = len(targets)
    ratio = coverage_pct(observed, target)
    status = "KISMİ" if observed * 100 < MIN_CLOSING_COVERAGE * target else "BAŞARILI"
    proof_metadata.update(observed_shadow_count=observed, target_shadow_count=target, shadow_coverage_pct=ratio)
    if not dry_run:
        proof_metadata.update(event_type="closing_run", shadow_universe_symbols=targets,
                              missing_shadow_count=len(missing), session_complete=not missing,
                              session_completed_run_id=None if missing else run_id)
    events = shadows + snapshots + [dict(row, **event_common) for row in decisions] + [
        dict(kind="closing_run", published_at_utc=timestamp, session=session, calendar_source=CALENDAR_SOURCE,
             regular_close_utc=close.isoformat(), new_shadow_count=len(shadows), score_snapshot_count=len(snapshots),
             undecided_count=undecided_count, shadow_universe_size=len(targets),
             decision_count=len(decisions), status=status, **proof_metadata, **event_common)]
    sealed = write_events(path, prior, raw_bytes, events)
    snapshot_hashes = [row["hash"] for row in sealed[len(shadows):len(shadows)+len(snapshots)]]
    return {"status": status, "session": session, "published_at_utc": timestamp,
            "calendar_source": CALENDAR_SOURCE, "regular_close_utc": close.isoformat(),
            "entry_rule": PENDING_PRICE_RULE, "data_sha256": data_sha, "run_id": run_id,
            "new_shadow_count": len(shadows), "shadow_hashes": [row["hash"] for row in sealed[:len(shadows)]],
            "score_snapshot_count": len(snapshots), "snapshot_hashes": snapshot_hashes,
            "score_snapshot_hashes": snapshot_hashes, "shadow_universe_symbols": targets,
            "missing_shadow_symbols": missing, "undecided_count": undecided_count,
            "decision_input_missing": decision_input_missing,
            "approved_review_decisions": approved,
            "decision_count": len(decisions), "journal_head": sealed[-1]["hash"],
            "mode": "dry_run" if dry_run else "live", **proof_metadata}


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
    for attr in ("issuer_id", "kohort_tarihi", "kohort_uygun", "puan_hesap_tarihi", "stale_score", "score_warnings",
                 VERSION_KEY, ENTRY_KEY, EVIDENCE_DATE_KEY):
        if attr in original:
            normalized[attr] = original[attr]
    if normalized["symbol"] != original["symbol"] or normalized["horizon_sessions"] != original["horizon_sessions"]:
        raise ValueError("a correction cannot change symbol or horizon")
    return write_events(path, prior, before, [dict(kind="decision_correction",
        original_hash=original_hash, recorded_at_utc=correction_at.isoformat(),
        reason=text(reason), replacement=normalized, investment_order=False)])[0]
