"""Offline filing reconciliation only. Never grants historical availability."""
import re
from equity_research.fields import SPECS, FieldSpec
from equity_research.companyfacts import SecCompanyFacts
from equity_research.models import FactRequest

# Equity is diagnostic only. Do not expand live scoring fields.
FIELDS = {k: SPECS[k] for k in ("assets", "net_income", "operating_cash_flow")}
FIELDS["equity"] = FieldSpec("equity", "StockholdersEquity", True, "Parent equity")


def pinned(response, cik, accession, filed, form, start, end):
    """Current snapshot against one explicitly supplied original, never latest."""
    if (not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession)
            or form not in ("10-K", "10-Q") or not start < end <= filed
            or filed.year >= 2024):
        raise ValueError("VERSION")
    if not period_kind(form, start, end):
        return {}
    return exact_fields(response, cik, accession, filed, form, start, end)


def period_kind(form, start, end):
    days = (end - start).days + 1
    if form == "10-K" and 350 <= days <= 381:
        return "annual"
    if form == "10-Q":
        if 80 <= days <= 100:
            return "quarter"
        if 170 <= days <= 195 or 260 <= days <= 290:
            return "ytd"
    return None


def exact_fields(response, cik, accession, filed, form, start, end):
    """Companyfacts USD values are already in base units. Never infer scale."""
    if not period_kind(form, start, end):
        raise ValueError("DURATION")
    if not start < end <= filed or not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession):
        raise ValueError("VERSION")
    reader = SecCompanyFacts(None)
    _, data = reader._parse(response, cik)
    found = {}
    for name, spec in FIELDS.items():
        first = None if spec.instant else start
        rows = data["facts"]["us-gaap"].get(spec.tag, {}).get("units", {}).get("USD", [])
        exact = [r for r in rows if (r["accn"], r["filed"], r["form"], r.get("start"), r["end"]) ==
                 (accession, filed.isoformat(), form, first and first.isoformat(), end.isoformat())]
        if len(exact) != 1 or any(k in exact[0] for k in ("scale", "segment", "dimensions")):
            continue
        subset = {"facts": {"us-gaap": {spec.tag: {"units": {"USD": exact}}}}}
        req = FactRequest(cik, name, first, end, "USD", "currency",
                          spec.accounting_definition, response.retrieved_at)
        fact = reader._extract(req, spec.tag, response, subset)
        if fact and fact.filing_accession == accession and not req.rejection(fact):
            found[name] = fact.value
    return found

