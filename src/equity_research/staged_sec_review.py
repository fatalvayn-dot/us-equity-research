"""Research-only SEC concept and period selection; never a closing-input writer."""
from collections import Counter
from datetime import date

from .companyfacts import SecCompanyFacts
from .fields import SPECS
from .models import FactRequest
from .preliminary import VERY_LOW_CONFIDENCE, preliminary_score
from .providers import ProviderFailure

# Retain the literal source definition. These can support margin fallback
# only; never substitute as ex-tax contract revenue, growth or an annualized
# quarter. The named utilities have an exact consolidated operating revenue
# tag in their 10-Ks. Do not combine scoped electric/gas/regulated segments.
REVIEW_CONCEPTS = {"revenue_total": ("SalesRevenueNet",
                                    "RevenueFromContractWithCustomerIncludingAssessedTax")}
UTILITY_TOTAL_REVIEWED_CIKS = frozenset({"0001326160", "0000072903"})
UTILITY_TOTAL_CONCEPT = "RegulatedAndUnregulatedOperatingRevenue"


def review_tags(field, cik):
    tags = REVIEW_CONCEPTS.get(field, ())
    if field == "revenue_total" and cik in UTILITY_TOTAL_REVIEWED_CIKS:
        return (UTILITY_TOTAL_CONCEPT,) + tags
    return tags


FIELDS = ("assets", "liabilities", "current_assets", "current_liabilities",
          "net_income", "operating_income", "operating_cash_flow",
          "capital_expenditure", "revenue", "revenue_total", "profit_loss", "gross_profit")
COMPONENT_FIELDS = {
    "financial_strength": ("assets", "liabilities", "current_assets", "current_liabilities"),
    "valuation": ("operating_cash_flow", "capital_expenditure", "price", "shares"),
    "growth": ("revenue", "prior_revenue"),
    "profitability": ("operating_income", "revenue", "revenue_total", "net_income", "profit_loss", "gross_profit"),
    "cash_flow": ("operating_cash_flow", "capital_expenditure", "revenue"),
    "risk": ("financial_review",),
}
DIAGNOSTIC_CONCEPTS = {
    "revenue": ("RevenueFromContractWithCustomerIncludingAssessedTax", "Revenues", "SalesRevenueNet",
                "RegulatedAndUnregulatedOperatingRevenue", "ElectricUtilityRevenue", "NaturalGasUtilityRevenue"),
    "capital_expenditure": ("PaymentsToAcquireProductiveAssets",),
    "liabilities": ("LiabilitiesAndStockholdersEquity",),
}


def rows(taxonomy, tag, currency="USD"):
    concept = taxonomy.get(tag)
    if not isinstance(concept, dict):
        return []
    units = concept.get("units")
    data = units.get(currency) if isinstance(units, dict) else None
    return [r for r in data if isinstance(r, dict)] if isinstance(data, list) else []


def quarter_score(cik, symbol, response, payload, accession, report_date):
    """Use one exact 10-Q accession and three-month contexts, never YTD/annual."""
    taxonomy = payload["facts"].get("us-gaap", {})
    end = date.fromisoformat(report_date)
    spans = Counter()
    for field in FIELDS:
        spec = SPECS[field]
        if spec.instant:
            continue
        for tag in (spec.tag,) + review_tags(field, cik):
            starts = set()
            for row in rows(taxonomy, tag):
                if row.get("accn") != accession or row.get("form") not in ("10-Q", "10-Q/A") or row.get("end") != report_date:
                    continue
                try:
                    start = date.fromisoformat(row.get("start", ""))
                except (ValueError, TypeError):
                    continue
                if 75 <= (end - start).days + 1 <= 105:
                    starts.add(start)
            spans.update(starts)
    if not spans:
        return {"reason": "no_same_accession_three_month_usd_xbrl_context", "score_type": "unscored",
                "observed_component_count": 0}
    start, hits = spans.most_common(1)[0]
    if sum(v == hits for v in spans.values()) != 1:
        return {"reason": "conflicting_three_month_periods", "score_type": "unscored",
                "observed_component_count": 0}
    facts = {}
    for field in FIELDS:
        spec = SPECS[field]
        for tag in (spec.tag,) + review_tags(field, cik):
            q = [r for r in rows(taxonomy, tag) if r.get("accn") == accession and r.get("form") in ("10-Q", "10-Q/A")]
            if not q:
                continue
            request = FactRequest(cik, field, None if spec.instant else start, end, "USD",
                                  "currency", "us-gaap:" + tag, response.retrieved_at)
            narrowed = {"facts": {"us-gaap": {tag: {"units": {"USD": q}}}}}
            try:
                fact = SecCompanyFacts(None)._extract(request, tag, response, narrowed)
            except ProviderFailure:
                break  # Conflicting canonical evidence cannot be bypassed by an alternate tag.
            if fact is not None:
                facts[field] = {k: getattr(fact, k) for k in ("issuer_id", "value", "period_start", "period_end",
                                                          "currency", "accounting_definition", "filing_accession", "filed_on")}
                break
    company = dict(issuer_id=cik, symbol=symbol, scope_status="research_candidate",
                   fields=[dict(query={"field": field}, state="collected", fact=fact)
                           for field, fact in facts.items()],
                   financial_assessment={"unresolved_checks": ["full_financial_risk_review_not_run"]})
    score = preliminary_score(company, None, None)
    return dict(reason="quarterly_list_only" if score["total_score"] is not None else score["score_status"],
                score_type=score["score_type"], total_score=score["total_score"],
                confidence=VERY_LOW_CONFIDENCE if score["total_score"] is not None else None,
                observed_component_count=score["observed_component_count"],
                observed_components=sorted(score["used_weights"]), coverage_pct=score["data_coverage_pct"],
                ranking_eligible=False, decision_eligible=False, investment_approved=False,
                annualized=False, period_start=start, period_end=end, duration_days=(end-start).days+1,
                evidence=facts, missing_fields=score["missing_fields"])
