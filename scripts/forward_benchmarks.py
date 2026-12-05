#!/usr/bin/env python3
"""Write an exclusive separate forward benchmark report without editing the journal."""
import argparse
import json
from pathlib import Path

from equity_research.forward_benchmarks import report
from equity_research.forward_closing import read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--market", type=Path, help="Optional reviewed-adjusted OHLC bundle")
    parser.add_argument("--as-of", required=True, help="ISO timestamp including timezone")
    parser.add_argument("--out", type=Path, required=True, help="New JSON file, never overwrites")
    args = parser.parse_args()
    journal = args.journal.resolve()
    target = args.out.resolve()
    if journal == target or (args.market and args.market.resolve() == target):
        parser.error("report output must not be a journal or evidence file")
    rows, _ = read(journal)
    evidence = json.loads(args.market.read_bytes()) if args.market else None
    result = report(rows, args.as_of, evidence)
    with target.open("x", encoding="utf-8") as out:
        out.write(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    target.chmod(0o444)
    print(json.dumps({key: result[key] for key in ("status", "evaluated_count", "due_count", "fully_compared",
                                                 "etkin_ornek_sayisi", "independent_decision_threshold_met")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
