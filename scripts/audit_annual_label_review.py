"""Re-evaluate the 84 round-six SEC annual follow-ups; output only to stdout."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path

from equity_research.annual_label_review import replay_annual
from equity_research.companyfacts import companyfacts_url
from equity_research.providers import ProviderFailure
from equity_research.submissions import submissions_url
from equity_research.transport import Response

NEEDS_ANNUAL = "annual_exists_check_context_scope_or_currency"


def scope(before):
    tracked = set()
    for row in before["concept_diagnostics"]:
        if any(item.get("state") == NEEDS_ANNUAL
               for fields in row["concepts"].values() for value in fields.values()
               for item in (value if isinstance(value, list) else [value])):
            tracked.add((row["symbol"], row["issuer_id"]))
    if len(tracked) != 84 or len({cik for _, cik in tracked}) != 84:
        raise ValueError("round-6 annual diagnostics must resolve to 84 distinct issuers")
    return sorted(tracked)


def run(args):
    at = datetime.now(timezone.utc)
    with gzip.open(args.baseline, "rt", encoding="utf-8") as stream:
        before = json.load(stream)
    old = {(r["symbol"], r["issuer_id"]): r for r in before["issuers"]}
    rows = []
    for symbol, cik in scope(before):
        prev = old[(symbol,cik)]["alias_after"]
        files = [args.companyfacts / (cik + ".json"), args.submissions / f"CIK{cik}.json"]
        sources = [companyfacts_url(cik), submissions_url(cik)]
        try:
            facts, submissions = [Response(url, f.read_bytes(),
                datetime.fromtimestamp(f.stat().st_mtime,timezone.utc))
                for url,f in zip(sources,files,strict=True)]
            after = replay_annual(facts, submissions, cik, symbol, at)
        except FileNotFoundError:
            after = dict(state="source_missing", missing_sources=[url for url,p in zip(sources,files) if not p.is_file()])
        except (ProviderFailure, TypeError, KeyError, ValueError, OSError) as e:
            after = dict(state="source_or_schema_rejected", reason=str(e))
        rows.append(dict(symbol=symbol, issuer_id=cik, before=prev, after=after))
    paired = [r for r in rows if r["after"]["state"] == "staged_research_only"]
    counts = Counter(r["after"]["state"] for r in rows)
    def newly_has(part):
        return sorted(r["symbol"] for r in paired if part in r["after"]["components_observed"]
                      and part not in r["before"]["components_observed"])
    result = dict(schema="us-annual-label-audit-v1", cutoff=at, total=len(rows),
                  source_validated=len(rows)-counts["source_missing"]-counts["source_or_schema_rejected"],
                  research_only=True, frozen_input_modified=False,
                  status_counts=counts, one_component_before=sum(r["before"]["components"] == 1 for r in rows),
                  one_component_after=sum(r["after"].get("components") == 1 for r in rows),
                  one_component_before_replayed=sum(r["before"]["components"] == 1 for r in paired),
                  one_component_after_replayed=sum(r["after"].get("components") == 1 for r in paired),
                  rose_out_of_very_low=sorted(r["symbol"] for r in paired
                                  if r["before"]["components"] == 1 and r["after"]["components"] > 1),
                  growth_added=newly_has("growth"), cash_flow_added=newly_has("cash_flow"), rows=rows)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, required=True)
    p.add_argument("--companyfacts", type=Path, required=True)
    p.add_argument("--submissions", type=Path, required=True)
    run(p.parse_args())
