"""Render the gelirsiz_evre overlay from the versioned annual audit; no live writes."""
import gzip
from pathlib import Path
import json
from decimal import Decimal

from equity_research.preliminary import revenue_stage, revenue_stage_diagnostics

SOURCE = Path("docs/evidence/us-annual-label-audit-2026-12-06.json.gz")


def rows_of(audit):
    for row in audit["rows"]:
        result = row["after"]
        if result.get("components") != 1:
            continue
        symbol, issuer = row["symbol"], row["issuer_id"]
        facts = result.get("facts", {})
        evidence = revenue_stage(facts, issuer, result["components_observed"])
        if evidence:
            status = "nonpositive_revenue"
        elif not facts.get("revenue"):
            status = "no_verified_annual_revenue"
        elif Decimal(str(facts["revenue"]["value"])) > 0:
            status = "positive_revenue"
        else:
            status = "nonpositive_revenue_not_classified"
        yield {"symbol": symbol, "issuer_id": issuer, "audit_status": status,
               "facts_url": result["facts_url"], "facts_sha256": result["facts_sha256"],
               "submissions_url": result["submissions_url"],
               "submissions_sha256": result["submissions_sha256"],
               **revenue_stage_diagnostics(evidence)}


def main():
    with gzip.open(SOURCE, "rt", encoding="utf-8") as source:
        annual = json.load(source)
    rows = sorted(rows_of(annual), key=lambda item: item["symbol"])
    print(json.dumps({"schema": "us-gelirsiz-evre-audit-v1", "audit_source": str(SOURCE),
                      "audit_cutoff": annual["cutoff"], "research_only": True,
                      "frozen_input_modified": False, "examined_single_component": len(rows),
                      "flagged": sum(r.get("company_stage") == "gelirsiz_evre" for r in rows),
                      "rows": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
