"""One-off, historical operational replay; never feeds the live close or returns tests."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from time import monotonic

from equity_research.forward_closing import closing_run, read, utc
from equity_research.forward_cycle_overlay import load as load_cycle
from equity_research.forward_score_policy import load as load_policy
from equity_research.forward_universe import load as load_universe
from scripts.forward_alpaca import SOURCE
from scripts.forward_closing import collect_primary
from scripts.forward_score_input import load_score_input
from scripts.us_forward_volume_probe import SCORES, UNIVERSE, V1_SCORE_SHA, V1_UNIVERSE_SHA
from scripts.verify_forward_close_proof import verify

CLOCK = utc("2026-12-04T23:00:00Z")
TICKER_EVIDENCE = {"TECH": {"class":"halt", "detail":"merger_permanent_trading_suspension",
    "halt_announcement_date":"2026-12-01", "effective_suspension":"2026-12-03",
    "evidence":"https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2026-890"}}


def wanted(symbol, reasons):
    observed = sorted(set(reasons))
    if symbol in TICKER_EVIDENCE and "ALPACA_TARGET_BAR_MISSING" in observed:
        return dict(TICKER_EVIDENCE[symbol], provider_status=observed)
    if "ALPACA_TARGET_BAR_MISSING" in observed:
        return dict({"class":"bar_yok","detail":"no_exact_session_bar_cause_unconfirmed"}, provider_status=observed)
    return dict({"class":"diğer","detail":"provider_or_short_history_no_unverified_listing_claim"},
                provider_status=observed)


def run(directory, run_id):
    if directory.name != "historical-replay-" + run_id or not re.fullmatch(r"[0-9]+-[0-9]+",run_id):
        raise ValueError("exclusive historical replay artifact directory required")
    directory.mkdir(exist_ok=False)
    score = load_score_input(SCORES)
    data = score.pop("scores")
    if score["manifest_sha256"] != V1_SCORE_SHA or sha256(UNIVERSE.read_bytes()).hexdigest() != V1_UNIVERSE_SHA:
        raise ValueError("frozen V1 hash mismatch")
    actual_start = datetime.now(timezone.utc)
    universe = load_universe(UNIVERSE, V1_SCORE_SHA, data, at=actual_start)
    if len(data)!=666 or len(universe["members"])!=667 or universe["version"]!=1:
        raise ValueError("frozen scope mismatch")
    score_policy = load_policy(Path("data/analyst/us-forward-v1-known-mapping-differences.json"), None,
                              manifest_sha=V1_SCORE_SHA, roster=data, now=actual_start)
    cycle = load_cycle(Path("data/analyst/us-forward-cycle-v1-diagnostics.json"),manifest_sha=V1_SCORE_SHA,
                      roster=data,now=actual_start)
    started = monotonic()
    report = collect_primary(CLOCK, sorted(universe["members"]), total_budget=180)
    elapsed = round(monotonic()-started,3)
    if report["market_source_chain"]["enabled"] != [SOURCE]:
        raise ValueError("historical replay requires only the permissioned Alpaca source")
    info = dict(clock_utc=CLOCK.isoformat(), real_retrieved_at_utc=report["generated_at_utc"],
                score_input_sha256=V1_SCORE_SHA, v1_universe_sha256=V1_UNIVERSE_SHA,
                v1_universe_effective_at=universe["effective_at"], v1_score_generated_at_utc=score["generated_at"],
                point_in_time_scores=False, not_live_or_backtest_evidence=True,
                timestamps_are_replay_clock=True)
    report["generated_at_utc"] = (CLOCK + timedelta(seconds=max(elapsed,.001))).isoformat()
    journal = directory / "historical-replay-journal.jsonl"
    def market(symbols):
        if set(symbols) != set(universe["members"]):
            raise ValueError("writing core selected a different roster")
        return report
    proof=closing_run(journal,CLOCK,market,run_id="historical-replay-"+run_id,scores=data,score_metadata=score,
                     universe=universe,score_policy=score_policy,cycle_overlay=cycle,historical_replay=info)
    proof["historical_replay"] = info
    proof["elapsed_seconds"] = elapsed
    proof["market_source_chain"] = report["market_source_chain"]
    proof["market_source_distribution"] = dict(Counter(proof.get("market_source_by_symbol",{}).values()))
    proof["missing_symbol_classification"] = {
        symbol:wanted(symbol,report["pending_symbols"].get(symbol, ["OBSERVATION_NOT_ADMITTED"]))
        for symbol in proof.get("missing_shadow_symbols",[])}
    (directory/"proof.json").write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
    if not journal.exists() or proof["status"]!="BAŞARILI" or "SPY" not in proof["market_source_by_symbol"]:
        raise SystemExit("historical replay failed acceptance; see proof")
    count=verify(journal,proof,require_market_telemetry=True,historical_replay=True)
    rows,raw=read(journal)
    tally=dict(Counter(r["kind"] for r in rows))
    if (tally.get("score_snapshot")!=666 or tally.get("closing_run")!=1 or tally.get("decision",0)!=0
            or any("observation_close" in row or row["investment_order"] for row in rows
                   if row["kind"]!="closing_run")):
        raise ValueError("unexpected event tally or price/order disclosure")
    try:
        verify(journal,proof,require_market_telemetry=True)
    except ValueError:
        standard_rejects=True
    else:
        raise ValueError("ordinary production verifier accepted replay evidence")
    receipt=dict(info, events=tally, hash_chain_valid=True, verified_events=count,
                 journal_head=proof["journal_head"], journal_sha256=sha256(raw).hexdigest(),
                 ordinary_verifier_rejects=standard_rejects, alpaca_close_published=False,
                 observed=proof["observed_shadow_count"], target=proof["target_shadow_count"],
                 undecided=proof["undecided_count"], elapsed_seconds=elapsed,
                 http_counts=proof["market_provider_http_counts"],
                 min_coverage_passed=True, missing=proof["missing_symbol_classification"])
    (directory/"verification.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(receipt,ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--id",required=True)
    a=p.parse_args()
    run(a.out,a.id)
