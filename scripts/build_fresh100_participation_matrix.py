"""Create an issuer-matched tri-state matrix without inferring suitability."""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

from equity_research.advice_ledger import read, verify_chain


LEDGER_URL = "https://github.com/fatalvayn-dot/us-equity-research/blob/main/docs/evidence/fresh100/research-ledger-run9-2026-12-03.jsonl"
OBSERVATION_URL = "https://www.sp-funds.com/SPUS/"
OBSERVATION_REPORT = "https://github.com/fatalvayn-dot/us-equity-research/blob/main/docs/reviews/AAPL_SHARIA_PUBLIC_EVIDENCE_2026_11_22.md"


def build(ledger_path, output_path, *, generated_at):
    stamp = datetime.fromisoformat(generated_at)
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("generated_at must include timezone")
    rows = read(ledger_path)
    head = verify_chain(rows)
    if len(rows) != 100 or len({r.get("symbol") for r in rows}) != 100 or len({r.get("issuer_id") for r in rows}) != 100:
        raise ValueError("Fresh100 source ledger must contain 100 unique symbols and issuer IDs")
    if any(r.get("kind") != "research_snapshot" for r in rows):
        raise ValueError("only research snapshot rows may be screened")
    if any(not isinstance(r.get("source"), dict) or r["source"].get("run_id") != 47063947786 or
           r["source"].get("artifact_id") != 15700838071 or
           r["source"].get("cohort_sha256") != "da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34"
           for r in rows):
        raise ValueError("all rows must share the accepted Fresh100 run, artifact and cohort")
    source_bytes = Path(ledger_path).read_bytes()
    by_symbol = {r["symbol"]: r for r in rows}
    observations = {}
    apple = by_symbol.get("AAPL")
    # The saved source observation is issuer-specific but is only evidence that
    # SPUS reported a holding; it is not an activity or financial-ratio pass.
    if apple and apple.get("issuer_id") == "0000320193":
        observations["AAPL"] = [{
            "kind": "fund_holding_observation", "provider": "SP Funds",
            "observed_date": "2026-11-20", "cusip": "037833100",
            "reported_weight_pct": "14.32", "source_url": OBSERVATION_URL,
            "review_note_url": OBSERVATION_REPORT,
            "raw_sha256": None,
            "scope": "SPUS holding only; not an independent activity screen, financial-ratio pass, or certification",
        }]
    result_rows = []
    for symbol, issuer_id in sorted(((r["symbol"], r["issuer_id"]) for r in rows)):
        result_rows.append({
            "market": "US", "symbol": symbol, "issuer_key": "SEC:" + issuer_id,
            "issuer_id": issuer_id,
            "activity_screen": {"status": "bilinmiyor", "reason": "issuer-specific current business-activity and segment evidence has not been reviewed"},
            "financial_screen": {"status": "bilinmiyor", "reason": "no selected reviewed US standard and verified numerator/denominator evidence"},
            "participation_status": "bilinmiyor",
            "disposition": "yatirim_uygunlugu_verilmedi",
            "evidence": {
                "identity_and_score_snapshot": {
                    "run_id": 47063947786, "artifact_id": 15700838071,
                    "cohort_sha256": "da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34",
                    "ledger_url": LEDGER_URL, "ledger_sha256": hashlib.sha256(source_bytes).hexdigest(),
                    "ledger_chain_head": head,
                },
                "participation_observations": observations.get(symbol, []),
                "required_but_missing": ["issuer-specific activity evidence", "reviewed current standard/version", "interest-bearing debt evidence", "interest-bearing cash/securities evidence", "impermissible income evidence", "original-source hashes and reporting periods"],
            },
            "qualified_for_investment": False, "investment_approved": False,
        })
    counts = {k: sum(r["participation_status"] == k for r in result_rows)
              for k in ("kosullu_esik_gecisi", "uygunsuz", "bilinmiyor")}
    report = {
        "schema_version": 1, "generated_at": stamp.isoformat(),
        "cohort": {"run_id": 47063947786, "artifact_id": 15700838071,
                   "candidate_sha256": "da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34",
                   "members": 100, "ledger_sha256": hashlib.sha256(source_bytes).hexdigest(), "ledger_chain_head": head},
        "method": "tri_state_evidence_inventory_no_new_network_requests",
        "counts": counts, "investment_approved": 0,
        "reusable_evidence_inventory": [{
            "issuer_key": "SEC:0000320193", "symbol": "AAPL", "source_url": OBSERVATION_URL,
            "observed_date": "2026-11-20", "review_note_url": OBSERVATION_REPORT,
            "raw_sha256": None, "cohort_match": "not_in_fresh100_run9",
            "scope": "SPUS holding observation only; no activity or financial screen result",
        }],
        "limitations": ["No participation status was inferred from score, sector label, or fund membership.", "The only saved issuer-specific observation found (AAPL) does not match the Fresh100 run 9 cohort and lacks archived raw bytes SHA.", "No company was labeled definitely unsuitable because this evidence set contains no verified prohibited-activity or failed-ratio finding."],
        "companies": result_rows,
    }
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--generated-at", required=True)
    args = ap.parse_args(argv)
    report = build(args.ledger, args.output, generated_at=args.generated_at)
    print(json.dumps({"output": args.output, "companies": len(report["companies"]),
                      "counts": report["counts"], "investment_approved": 0,
                      "new_network_requests": 0, "ledger_sha256": report["cohort"]["ledger_sha256"]},
                     sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        sys.exit(1)
