"""Salt-okunur Alpaca araştırma sondaları: fiyatlar ve anahtarlar çıktı değildir."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_review_selection import selection_a
from equity_research.forward_universe import load as load_universe
from scripts import forward_alpaca as alpaca
from scripts.forward_score_input import load_score_input, review_component_counts
from scripts.us_market_data_probe import completed_session, sample_symbols
from scripts.us_forward_volume_probe import SCORES, UNIVERSE, V1_SCORE_SHA, V1_UNIVERSE_SHA, TARGET

CORE = {"WEC", "PEG", "RDDT"}
EXCLUSION = Path("docs/evidence/us-definite-exclusions.json")


def probe(mode):
    now = datetime.now(timezone.utc)
    day, _ = completed_session(now)
    target = day.isoformat()
    scored = load_score_input(SCORES)
    universe_hash = sha256(UNIVERSE.read_bytes()).hexdigest()
    if scored["manifest_sha256"] != V1_SCORE_SHA or universe_hash != V1_UNIVERSE_SHA:
        raise ValueError("requires exact frozen V1")
    universe = load_universe(UNIVERSE, scored["manifest_sha256"], scored["scores"], at=now)
    roster = set(universe["members"])
    if len(roster) != TARGET or "SPY" not in roster or universe["version"] != 1:
        raise ValueError("invalid frozen roster")
    holds = {}
    if mode == "sample":
        roster = set(sample_symbols(scored["scores"]))
    if mode in ("volume","sample"):
        result = alpaca.collect(now, roster, session=target)
        sources = {row["symbol"]: alpaca.SOURCE for row in result["forecasts"]}
        success = ("SPY" in sources and 100*len(sources)>=90*len(roster))
        detail = result["pending_symbols"]
        counts = result["market_provider_http_counts"][alpaca.SOURCE]
        duration = result["elapsed_seconds"]
    else:
        rows = scored["scores"]
        selected = selection_a(rows, json.loads(EXCLUSION.read_bytes())["exclusions"],
                               component_counts=review_component_counts(SCORES, rows))
        a = {row["symbol"] for row in selected}
        if len(a) != 20:
            raise ValueError("A list was not reconstructed")
        excluded = {r["issuer_id"] for r in json.loads(EXCLUSION.read_bytes())["exclusions"]}
        candidates = {r["symbol"] for r in rows if r["issuer_id"] not in excluded
                      and r.get("ranking_eligible") is True and r.get("confidence") != "very_low"
                      and r.get("score_type") != "full"
                      and not any(f.startswith("definite_exclusion:") for f in r.get("risk_flags",[]))}
        holds = dict(rank_a=sorted(a), core_candidates=sorted(CORE), full_candidate_count=len(candidates))
        roster = a | CORE | candidates | {"SPY"}
        bars, errors, counts, duration = alpaca.collect_bars(roster, target, days=420)
        detail = alpaca.history_status(bars, errors, target)
        sources = {symbol:alpaca.SOURCE for symbol,row in detail.items() if row["result"]=="verified"}
        success = "SPY" in sources
    if mode == "history":
        holds.update(rank_a_verified=len(a & sources.keys()),
                     full_candidates_verified=len(candidates & sources.keys()),
                     core_status={symbol:detail[symbol] for symbol in sorted(CORE)})
    return dict(mode=mode, status="pass" if success else "fail", expected_session=target,
                checked_at_utc=now.isoformat(), requested_count=len(roster), successful_count=len(sources),
                coverage_pct=round(100*len(sources)/len(roster),2), elapsed_seconds=duration,
                market_provider_http_counts={alpaca.SOURCE:counts},
                http_responses_observed=sum(counts.values()),
                market_source_by_symbol=dict(sorted(sources.items())),
                source_distribution=dict(Counter(sources.values())), adjustment="all", feed="sip",
                symbol_status=detail, score_input_sha256=V1_SCORE_SHA, universe_sha256=universe_hash,
                journal_writes=0, orders=0, **holds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["volume","history","sample"])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with args.out.open("x") as out:
        report = probe(args.mode)
        json.dump(report,out,indent=2,sort_keys=True)
        out.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("market_source_by_symbol","symbol_status")}))
    raise SystemExit(0 if report["status"]=="pass" else 2)
