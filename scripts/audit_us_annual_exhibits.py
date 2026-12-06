"""Replay two verified filing exhibits for research. Writes JSON to stdout only."""
import argparse
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from equity_research.concept_diagnostics import inspect_concepts
from equity_research.fields import SPECS
from equity_research.preliminary import preliminary_score

ROOT = "https://www.sec.gov/Archives/edgar/data/"
PROOFS = {
    "CLX": ("0000021076", "0000021076-26-000034", "2026-08-07",
            ("2025-07-01", "2026-06-30"), ("2024-07-01", "2025-06-30"),
            (
                ("21076/000002107626000034/clx-20260630.htm",
                 "e82172776af5cdeeac882cd6093abe4f7f7361faac5aff80b39bd61c2a2e22ea"),
                ("21076/000002107626000034/clx-20260630_d2.htm",
                 "f8470eac7638039bf2de98ace821ca38879e963abb67812e1a6275edd134e2e9"),
            )),
    "SENEA": ("0000088948", "0001437749-26-020290", "2026-06-11",
              ("2025-04-01", "2026-03-31"), ("2024-04-01", "2025-03-31"),
              (("88948/000143774926020290/ex_965137.htm",
                "4c92c3b3b36d31d81b2fae1bfae3c4aaf9c6a8039b5a6e70af687ea5017c8a4e"),)),
}
UNSTRUCTURED = {
    "EIKN": ("1861123/000119312526130395/eikn_form_10-k_2025.htm", "0001861123", "2026-03-30",
             "1a4a68f36dcd28312684eb076f724349c486b45c0d7781c6d9a540772947f2eb"),
    "OFRM": ("1696556/000169655626000004/ofrm_10-k_2025.htm", "0001696556", "2026-03-16",
             "4c52c15bc12d1eb6ec73d3ddf9f367f4bf490d93c533f5363baed0796f3724b7"),
}
FLOW = ("revenue", "operating_income", "net_income", "gross_profit", "operating_cash_flow", "capital_expenditure")
BALANCE = ("assets", "liabilities", "current_assets", "current_liabilities")


def replay(symbol, bodies):
    cik, acc, filed, current, previous, documents = PROOFS[symbol]
    if len(bodies) != len(documents) or any(sha256(b).hexdigest() != h
                                          for b, (_, h) in zip(bodies, documents)):
        raise ValueError("filing bytes do not match the verified SEC accession document set")
    # CLX publishes context/unit declarations in the main document and the
    # financial tags in its companion exhibit. Both belong to the same accession.
    body = b"\n".join(bodies)

    def scan(fields, period):
        tags = {f: SPECS[f].tag for f in fields}
        if symbol == "SENEA" and "revenue" in tags:
            # Issuer-scoped: same net-sales table line in both years; never
            # rename this tag to the excluding-assessed-tax accounting definition.
            tags["revenue"] = "RevenueFromContractWithCustomerIncludingAssessedTax"
        start, end = period
        result = inspect_concepts(body, cik=cik, concepts=["us-gaap:" + tags[f] for f in fields],
                                  period_start=date.fromisoformat(start) if start else None,
                                  period_end=date.fromisoformat(end))
        return {f: dict(r, issuer_id=cik, period_start=start, period_end=end, filing_accession=acc,
                        filed_on=filed, accounting_definition=(
                            "issuer_reported_net_sales_tag_including_assessed_tax"
                            if symbol == "SENEA" and f == "revenue" else SPECS[f].accounting_definition))
                for f, r in zip(fields, result["concepts"])}

    current_fields = {**scan(FLOW, current), **scan(BALANCE, (None, current[1]))}
    prior = scan(("revenue",), previous)["revenue"]
    company = {
        "symbol": symbol, "issuer_id": cik, "scope_status": "research_candidate",
        "fields": [dict(query={"field": f}, state="collected", fact=r)
                   for f, r in current_fields.items() if r["status"] == "exact_original_value"],
        "financial_assessment": {"unresolved_checks": ["full_financial_risk_review_not_run"]},
    }
    cv = current_fields["revenue"]
    peer = None
    if (cv["status"] == prior["status"] == "exact_original_value"
            and Decimal(cv["value"]) > 0 and Decimal(prior["value"]) > 0):
        pv = Decimal(prior["value"])
        peer = {"symbol": symbol, "status": "review_required",
                "calculations": [{"field": "revenue", "inputs": [cv, prior],
                                  "value": (Decimal(cv["value"]) - pv) / pv}]}
    score = preliminary_score(company, peer, None)
    return dict(symbol=symbol, issuer_id=cik, before_score=None, before_component_count=0,
                after_score=score["total_score"], after_component_count=score["observed_component_count"],
                score_type=score["score_type"], confidence=score["confidence"], current_fields=current_fields,
                prior_revenue=prior, source_documents=[dict(url=ROOT + p, sha256=h) for p, h in documents],
                source_classification="companyfacts_missing_current_annual_exhibit_facts_recovered",
                research_only=True, approved_for_live=False, investment_approved=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clx-main", type=Path, required=True)
    parser.add_argument("--clx-exhibit", type=Path, required=True)
    parser.add_argument("--senea-exhibit", type=Path, required=True)
    args = parser.parse_args()
    recovered = [replay("CLX", (args.clx_main.read_bytes(), args.clx_exhibit.read_bytes())),
                 replay("SENEA", (args.senea_exhibit.read_bytes(),))]
    blocked = [dict(symbol=symbol, issuer_id=cik, sec_submissions_url="https://data.sec.gov/submissions/CIK" + cik + ".json",
                    annual_url=ROOT + url, annual_sha256=h, filed_on=filed, annual_period_end="2025-12-31",
                    is_xbrl=False, is_inline_xbrl=False, before_score=None, before_component_count=0,
                    after_score=None, after_component_count=0, approved_for_live=False,
                    status="audited_annual_exists_but_not_sec_xbrl; separate structured verification required")
               for symbol, (url, cik, filed, h) in UNSTRUCTURED.items()]
    print(json.dumps(dict(schema="us-annual-exhibit-audit-v1", research_only=True,
                          live_manifest_mutated=False, recovered=recovered, blocked=blocked),
                     default=str, indent=2))


if __name__ == "__main__":
    main()
