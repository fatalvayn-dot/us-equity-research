"""Bounded public-data writer for every verified US score plus SPY."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from http.client import HTTPException
import json
import math
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from scripts import market_radar_pilot as pilot
from scripts.forward_score_input import load_score_input, review_component_counts
from equity_research.forward_review_selection import restrict_review_intake, selection_a
from equity_research.forward_cycle_overlay import load as load_cycle_overlay
from equity_research.forward_score_policy import load as load_score_policy
from equity_research.forward_universe import fixture as fixture_universe, load as load_universe
from equity_research.forward_closing import closing_run, utc, NY


def fetch_market_observation(symbol, session, timeout=12):
    provider_symbol = symbol.replace(".", "-")
    endpoint = "https://query1.finance.yahoo.com/v8/finance/chart/"
    url = endpoint + quote(provider_symbol, safe="") + "?range=3mo&interval=1d&includePrePost=false"
    request = Request(url, headers={"User-Agent": pilot.UA, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(1_000_000)
    chart = json.loads(raw)["chart"]
    if chart.get("error") is not None or len(chart["result"]) != 1:
        raise ValueError("no unambiguous daily market series")
    result = chart["result"][0]
    meta = result["meta"]
    kind = "ETF" if symbol == "SPY" else "EQUITY"
    if (meta.get("symbol") != provider_symbol or meta.get("currency") != "USD"
            or meta.get("instrumentType") != kind or meta.get("exchangeTimezoneName") != "America/New_York"
            or meta.get("dataGranularity") != "1d"):
        raise ValueError("listing identity or quote definition does not match")
    timestamps = result["timestamp"]
    adjusted = result["indicators"]["adjclose"][0]["adjclose"]
    closes = result["indicators"]["quote"][0]["close"]
    if len(timestamps) != len(adjusted) or len(timestamps) != len(closes):
        raise ValueError("daily quote and adjusted series are not aligned")
    history = []
    for stamp, raw_close, adjusted_close in zip(timestamps, closes, adjusted):
        if type(stamp) is not int:
            raise ValueError("invalid market timestamp")
        day = datetime.fromtimestamp(stamp, NY).date().isoformat()
        if day > session:
            raise ValueError("future daily quote in current report")
        if type(adjusted_close) not in (int, float) or not math.isfinite(adjusted_close) or adjusted_close <= 0:
            continue
        history.append({"date": day, "close": adjusted_close})
    if not history or history[-1]["date"] != session:
        raise ValueError("current regular-session adjusted close not observed")
    raw_close = closes[-1]
    if type(raw_close) not in (int, float) or not math.isfinite(raw_close) or raw_close <= 0:
        raise ValueError("current observed close unavailable")
    signal = pilot.signal(history)
    return dict(signal, symbol=symbol, source="yahoo_chart_daily",
                asset_group="benchmark" if symbol == "SPY" else "ABD_HISSE",
                close=raw_close, history_sha256=sha256(raw).hexdigest())


def provider_retry_after(value, now):
    """Respect HTTP Retry-After (seconds or dated), with a 30-second minimum."""
    if value:
        try:
            return max(30.0, float(int(value)))
        except (ValueError, TypeError, OverflowError):
            try:
                due = parsedate_to_datetime(value)
                if due.utcoffset() is not None:
                    return max(30.0, (due - now).total_seconds())
            except (ValueError, TypeError, OverflowError):
                pass
    return 30.0


def collect(now, symbols, *, retry_delays=(60, 300, 900), sleep_fn=sleep, clock=None,
            fetch=None, max_workers=12, pace_seconds=0.20):
    """Only missing symbols are retried; use one bounded public-provider lane."""
    clock = clock or (lambda: datetime.now(timezone.utc))
    fetch = fetch or fetch_market_observation
    session = now.astimezone(NY).date().isoformat()
    pending = {symbol: [] for symbol in symbols}
    forecasts = {}
    gate = Lock()
    next_slot, cooldown, halted = 0.0, 0.0, None
    cutoff = monotonic() + 31 * 60

    def single(symbol):
        nonlocal next_slot, cooldown, halted
        with gate:
            if halted:
                return symbol, None, halted
            earliest = max(next_slot, cooldown)
            if earliest >= cutoff or monotonic() >= cutoff:
                return symbol, None, "run_budget_pending"
            wait = earliest - monotonic()
            if wait > 0:
                sleep_fn(wait)
            next_slot = monotonic() + pace_seconds
        try:
            return symbol, fetch(symbol, session), None
        except HTTPError as exc:
            if exc.code == 429:
                retry_hint = exc.headers.get("Retry-After") if exc.headers else None
                with gate:
                    cooldown = max(cooldown, monotonic() + provider_retry_after(retry_hint, clock()))
            elif exc.code in (401, 403):
                with gate:
                    halted = f"provider_halted_http_{exc.code}"
            return symbol, None, f"http_{exc.code}"
        except TimeoutError:
            return symbol, None, "timeout"
        except (OSError, KeyError, TypeError, ValueError, IndexError, HTTPException):
            return symbol, None, "source_or_current_observation_unavailable"

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for delay in (0, *retry_delays):
            if delay:
                if monotonic() + delay >= cutoff:
                    break
                sleep_fn(delay)
            remaining = tuple(sorted(pending, key=lambda s: (s != "SPY", s)))
            for symbol, result, failure in pool.map(single, remaining):
                if result is not None:
                    forecasts[symbol] = result
                    pending.pop(symbol, None)
                else:
                    pending[symbol].append(failure)
            if not pending or halted:
                break
    return {"generated_at_utc": clock().isoformat(), "mode": "live_attempt", "decision_weight": 0,
            "forecasts": list(forecasts.values()), "pending_symbols": pending}


def execute(journal, now, run_id, *, decisions=(), market=None, scores=(), manual_reviews=(), dry_run=False, score_metadata=None, universe=None, score_policy=None, cycle_overlay=None):
    now = utc(now)
    last = {}
    def report(symbols):
        if dry_run and market is None:
            raise ValueError("offline dry run requires an explicit synthetic market source")
        last.update(collect(now, symbols) if market is None else market(now))
        return last
    try:
        result = closing_run(journal, now, report, decisions=decisions, run_id=run_id, scores=scores,
                             manual_reviews=manual_reviews, dry_run=dry_run, score_metadata=score_metadata, universe=universe, score_policy=score_policy, cycle_overlay=cycle_overlay)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"status": "BAŞARISIZ", "reason": str(exc),
                  "session": now.astimezone(NY).date().isoformat(), "new_shadow_count": 0,
                  "score_snapshot_count": 0, "shadow_hashes": [], "snapshot_hashes": [],
                  "score_snapshot_hashes": [], "decision_count": 0, "undecided_count": 0,
                  "observed_shadow_count": 0, "target_shadow_count": 0, "shadow_coverage_pct": 0.0}
    if last.get("pending_symbols"):
        result["pending_symbols"] = last["pending_symbols"]
    return result


def available_reviewed_document(path, session, schema, entries):
    if not path or not path.is_file():
        return [], "no_approved_current_session_decisions"
    try:
        evidence = json.loads(path.read_text(encoding="utf-8"))
        if (evidence["schema"] != schema or evidence["session"] != session or evidence["reviewed"] is not True
                or not isinstance(evidence[entries], list)):
            raise ValueError("current-session reviewed evidence is required")
        return evidence[entries], "reviewed_input"
    except (ValueError, KeyError, TypeError, OSError):
        return [], "reviewed_input_invalid_or_stale"


def main():
    parser = argparse.ArgumentParser(description="Append public research-only regular US close events")
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--score-input", type=Path, help="Already validated scored US roster; default is checksummed v3 evidence")
    parser.add_argument("--universe-history", type=Path,
                        default=Path("data/analyst/us-forward-universe-history.json"))
    parser.add_argument("--score-policy", type=Path, help="Verified V1 known-differences sidecar (live only)")
    parser.add_argument("--cycle-overlay", type=Path, help="Optional research-only V1 paired score evidence")
    parser.add_argument("--score-release", type=Path, help="Verified later V2 freeze and prior acceptance proof (live only)")
    parser.add_argument("--exclusion-registry", type=Path, help="Restrict live reviewed decisions to score-ranked A")
    parser.add_argument("--decisions", type=Path, help="Optional current reviewed decision evidence; never synthesized")
    parser.add_argument("--manual-reviews", type=Path, help="Optional actual completed and approved top-20 review records")
    parser.add_argument("--decision-output", type=Path, help="Write reviewed decision file only if validated approved inputs yield records")
    parser.add_argument("--dry-run-report", type=Path, help="Explicit, offline synthetic market data only")
    parser.add_argument("--dry-run-clock", help="Synthetic timezone-aware observation clock")
    args = parser.parse_args()
    dry = bool(args.dry_run_report)
    if dry != bool(args.dry_run_clock) or (dry and not args.score_input):
        parser.error("dry run requires fixture, clock, and explicitly supplied fixture score input")
    if dry and (args.decisions or args.manual_reviews or args.decision_output or args.score_policy or args.score_release or args.cycle_overlay or args.exclusion_registry or args.journal.exists()
                or not args.journal.name.startswith("dry-run-") or not args.out.name.startswith("dry-run-")):
        parser.error("dry run requires an isolated new dry-run journal/proof and cannot consume or emit decisions")
    now = utc(args.dry_run_clock) if dry else datetime.now(timezone.utc)
    session = now.astimezone(NY).date().isoformat()
    decisions, feed = available_reviewed_document(args.decisions, session, "us-forward-reviewed-decisions-v1", "decisions")
    manual, review_feed = available_reviewed_document(args.manual_reviews, session, "us-forward-reviewed-top20-v1", "reviews")
    market = None
    rejected_by_a = 0
    review_version_status = "A-v2"
    if dry:
        fixture = json.loads(args.dry_run_report.read_bytes())
        if fixture.get("mode") not in ("synthetic_dry_run_fixture", "dry_run"):
            parser.error("not a synthetic closing fixture")
        market = lambda _: dict(fixture, mode="dry_run")
    try:
        score_input = load_score_input(args.score_input)
        scores = score_input.pop("scores")
        if args.exclusion_registry:
            exclusions = json.loads(args.exclusion_registry.read_bytes())["exclusions"]
            try:
                ranked = selection_a(scores, exclusions, component_counts=review_component_counts(args.score_input, scores))
                decisions, manual, rejected_by_a = restrict_review_intake(decisions, manual, ranked)
            except (ValueError, KeyError, TypeError, OSError, ArithmeticError):
                # No unaudited decision ordering; price observations and all-universe
                # snapshots must still be collected even without ranking evidence.
                rejected_by_a = len(decisions) + len(manual)
                decisions, manual, review_version_status = [], [], "A-v2_component_evidence_unavailable"
        universe = (fixture_universe(scores, at=now) if dry else
                    load_universe(args.universe_history, score_input.get("manifest_sha256"), scores, at=now))
        policy = (load_score_policy(args.score_policy, args.score_release, manifest_sha=score_input.get("manifest_sha256"),
                                    roster=scores, now=now) if args.score_policy else None)
        cycle = load_cycle_overlay(args.cycle_overlay,manifest_sha=score_input.get("manifest_sha256"),
                                   roster=scores,now=now) if args.cycle_overlay else {}
        result = execute(args.journal, now, args.run_id, scores=scores, decisions=decisions,
                         manual_reviews=manual, market=market, dry_run=dry, score_metadata=score_input, universe=universe, score_policy=policy, cycle_overlay=cycle)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"status": "BAŞARISIZ", "reason": str(exc), "session": session, "new_shadow_count": 0,
                  "score_snapshot_count": 0, "shadow_hashes": [], "snapshot_hashes": [],
                  "score_snapshot_hashes": [], "decision_count": 0, "undecided_count": 0}
    if args.exclusion_registry:
        result["decision_review_list"] = "A"
        result["decision_review_selection_status"] = review_version_status
        result["decision_candidates_not_admitted_to_A"] = rejected_by_a
    result["mode"] = "dry_run" if dry else "live"
    result["decision_feed_status"] = feed
    result["manual_review_feed_status"] = review_feed
    result.setdefault("decision_input_missing", not (decisions or manual))
    approved = result.pop("approved_review_decisions", [])
    if args.decision_output and approved and result["status"] in ("BAŞARILI", "KISMİ"):
        document = dict(schema="us-forward-reviewed-decisions-v1", session=session, reviewed=True, decisions=approved)
        args.decision_output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["reviewed_decision_file_count"] = len(approved)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("status", "mode", "new_shadow_count", "score_snapshot_count",
                                                 "decision_count", "undecided_count", "observed_shadow_count",
                                                 "target_shadow_count", "shadow_coverage_pct")}, ensure_ascii=False))
    return 2 if result["status"] == "BAŞARISIZ" else 0


if __name__ == "__main__":
    raise SystemExit(main())
