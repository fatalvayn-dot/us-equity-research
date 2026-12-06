"""Run one real, read-only 667-symbol US close market-volume probe."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic

from equity_research.forward_closing import CALENDAR_SOURCE, MIN_CLOSING_COVERAGE, utc
from equity_research.forward_universe import load as load_universe
from scripts.forward_closing import (
    LIVE_MAX_WORKERS, LIVE_PACE_SECONDS, LIVE_RETRY_DELAYS, LIVE_TOTAL_BUDGET_SECONDS,
    collect, market_source_chain,
)
from scripts.forward_score_input import load_score_input
from scripts.us_market_data_probe import completed_session

SCHEMA = "us-forward-volume-probe-v1"
SCORES = Path("data/analyst/us-forward-scored-input.json")
UNIVERSE = Path("data/analyst/us-forward-universe-history.json")
V1_SCORE_SHA = "975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be"
V1_UNIVERSE_SHA = "84cb7a7078655db6c35282c9d87655597a40fc91849ffd8eec78e3c46451a978"
TARGET = 667
AUTH_ENV = "US_FORWARD_VOLUME_AUTHORIZED"
BLOCKED = "BLOCKED_PROVIDER_AUTHORIZATION"


def volume_probe(*, score_path=SCORES, universe_path=UNIVERSE, now=None,
                 collect_market=collect, timer=monotonic):
    now = utc(now if now is not None else datetime.now(timezone.utc))
    expected, market_open = completed_session(now)
    scores = load_score_input(score_path)
    history_sha = sha256(Path(universe_path).read_bytes()).hexdigest()
    if scores["manifest_sha256"] != V1_SCORE_SHA or history_sha != V1_UNIVERSE_SHA:
        raise ValueError("volume probe requires byte-exact frozen V1 score and universe inputs")
    universe = load_universe(universe_path, scores["manifest_sha256"], scores["scores"], at=now)
    symbols = set(universe["members"])
    if len(symbols) != TARGET or "SPY" not in symbols or universe["version"] != 1:
        raise ValueError("volume probe requires all 667 V1 targets including SPY")
    symbols = sorted(symbols, key=lambda s: (s != "SPY", s))
    start = timer()
    # Same function and exact run policy defaults as the live close; the only
    # observational override selects a previously completed NY session.
    result = collect_market(now, symbols, session=expected.isoformat())
    elapsed = round(timer() - start, 3)
    chain = market_source_chain()
    observed = {}
    for row in result["forecasts"]:
        symbol, source = row["symbol"], row["source"]
        if (symbol not in universe["members"] or symbol in observed
                or row["as_of"] != expected.isoformat() or source not in chain["enabled"]):
            raise ValueError("market receipt mismatches target session, source or symbol")
        observed[symbol] = source
    counts = Counter(observed.values())
    covered = len(observed)
    acceptable = "SPY" in observed and 100 * covered >= MIN_CLOSING_COVERAGE * TARGET
    pending = result["pending_symbols"]
    if set(observed) & set(pending) or set(observed) | set(pending) != set(symbols):
        raise ValueError("market receipt omits or overlaps target symbols")
    return {
        "schema": SCHEMA, "status": "pass" if acceptable else "fail",
        "checked_at_utc": now.isoformat(), "generated_at_utc": result["generated_at_utc"],
        "calendar_source": CALENDAR_SOURCE, "expected_session": expected.isoformat(), "market_open": market_open,
        "universe_version": universe["version"], "score_input_sha256": scores["manifest_sha256"],
        "universe_sha256": history_sha, "requested_count": TARGET, "successful_count": covered,
        "coverage_pct": round(100 * covered / TARGET, 2), "minimum_coverage_pct": MIN_CLOSING_COVERAGE,
        "spy_ok": "SPY" in observed, "elapsed_seconds": elapsed,
        "market_source_chain": chain, "market_source_by_symbol": dict(sorted(observed.items())),
        "source_distribution": dict(sorted(counts.items())),
        "market_provider_http_counts": result["market_provider_http_counts"],
        "market_yahoo_retry_not_before_utc": result.get("market_yahoo_retry_not_before_utc"),
        "pending_symbols": dict(sorted(pending.items())),
        "market_policy": {"max_workers": LIVE_MAX_WORKERS, "pace_seconds": LIVE_PACE_SECONDS,
                          "total_budget_seconds": LIVE_TOTAL_BUDGET_SECONDS,
                          "retry_delays_seconds": list(LIVE_RETRY_DELAYS)},
        "read_only": True, "journal_writes": 0, "decisions": 0, "orders": 0,
    }


def blocked_receipt(now=None):
    now = utc(now if now is not None else datetime.now(timezone.utc))
    expected, market_open = completed_session(now)
    return {
        "schema": SCHEMA, "status": BLOCKED, "expected_session": expected.isoformat(),
        "checked_at_utc": now.isoformat(), "calendar_source": CALENDAR_SOURCE, "market_open": market_open,
        "requested_count": TARGET, "successful_count": None, "coverage_pct": None, "spy_ok": None,
        "market_requests_attempted": False, "source_distribution": None, "market_source_by_symbol": None,
        "market_provider_http_counts": None, "elapsed_seconds": None, "market_source_chain": market_source_chain(),
        "reason": "New bulk Yahoo volume probe requires positively verified provider authorization.",
        "provider_terms": "https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html",
        "read_only": True, "journal_writes": 0, "decisions": 0, "orders": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New independent JSON evidence path")
    args = parser.parse_args()
    # Exclusive creation is before network use: never overwrite existing files,
    # nor append to a previous proof or any journal (even if passed by mistake).
    try:
        with args.out.open("x", encoding="utf-8") as out:
            try:
                # Authorized is a reviewed repository/environment operator
                # assertion of actual provider permission, not user consent or
                # a manual workflow input. Default: no market request at all.
                if os.environ.get(AUTH_ENV) == "true":
                    result = volume_probe()
                else:
                    result = blocked_receipt()
            except (OSError, KeyError, TypeError, ValueError) as error:
                result = {"schema": SCHEMA, "status": "error", "reason": str(error),
                          "research_only": True, "journal_writes": 0}
            json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")
    except OSError as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps({key: result[key] for key in ("status", "expected_session", "requested_count",
                     "successful_count", "coverage_pct", "elapsed_seconds", "source_distribution", "reason")
                     if key in result}, ensure_ascii=False))
    return {"pass":0, "fail":2, "error":1, BLOCKED:3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
