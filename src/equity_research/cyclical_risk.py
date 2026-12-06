"""Traceable, warning-only cyclical check. No influence on score or labels."""
from datetime import date, timedelta
from decimal import Decimal

from .fields import SPECS

FLAG = "döngü zirvesi olabilir"


# Issuer-specific proof avoids treating every storage/optical instruments
# company as a chip producer or chip equipment vendor.
REVIEWED_NONSTANDARD_SIC = {
    ("0002023554", "3572"): "https://www.sec.gov/Archives/edgar/data/2023554/000162828026057406/sndk-20260703.htm",
    ("0000319201", "3827"): "https://www.sec.gov/Archives/edgar/data/319201/000031920126000027/klac-20260630.htm",
}


def applicable(sic, issuer_id=None):
    # SIC broad classes classify the report warning only; they do not expand
    # the valuation model's exact issuer/sector admission.
    return ((issuer_id, sic) in REVIEWED_NONSTANDARD_SIC
            or sic in {"3674", "3559"} or sic[:2] in {"10", "12", "13", "14", "28", "29"})


def historical_cyclical_risk(payload, *, annual, capex, revenue, operating_income):
    # Hold filing accession, currency and definition fixed. Compare only
    # annual, adjacent periods from the exact verified current annual filing.
    posting = annual.filed_on.isoformat()
    by_field = {}
    for fact in (capex, revenue, operating_income):
        spec = SPECS[fact.field]
        rows = (payload["facts"].get("us-gaap", {}).get(spec.tag, {}).get("units", {})
                .get(fact.currency, []))
        periods = {}
        for row in rows:
            if (row.get("accn"), row.get("filed"), row.get("form")) != (annual.accession, posting, annual.form):
                continue
            if not row.get("start") or not row.get("end") or type(row.get("val")) not in (int, Decimal):
                continue
            start, end = date.fromisoformat(row["start"]), date.fromisoformat(row["end"])
            value = Decimal(row["val"])
            if 350 <= (end-start).days+1 <= 380 and end < fact.period_end and value.is_finite():
                periods.setdefault((start, end), set()).add(value)
        by_field[fact.field] = {period: next(iter(v)) for period,v in periods.items() if len(v)==1}

    def immediately_before(periods, start):
        eligible = [p for p in periods if p[1] == start - timedelta(days=1)]
        return eligible[0] if len(eligible)==1 else None

    basis = dict(source=annual.source_url, accession=annual.accession, risk_only=True,
                 capex_concept=capex.accounting_definition, declared_margin_rule=">=10 percentage points above mean of two prior annual margins")
    cap = by_field[capex.field]
    prior = immediately_before(cap, capex.period_start)
    capex_hit = False
    if prior and cap[prior] > 0:
        change = capex.value / cap[prior] - 1
        capex_hit = abs(change) > Decimal(".50")
        basis.update(capex_change=change, capex_prior_end=prior[1].isoformat())
    rev, op = by_field[revenue.field], by_field[operating_income.field]
    common = {p for p in set(rev)&set(op) if rev[p]>0}
    newest = immediately_before(common, revenue.period_start)
    older = immediately_before(common, newest[0]) if newest else None
    margin_hit = False
    if newest and older and revenue.value > 0:
        baseline = (op[newest]/rev[newest] + op[older]/rev[older]) / 2
        current = operating_income.value/revenue.value
        margin_hit = current - baseline >= Decimal(".10")
        basis.update(current_operating_margin=current, mean_prior_operating_margin=baseline,
                     prior_margin_period_ends=[p[1].isoformat() for p in (newest, older)])
    basis.update(capex_trigger=capex_hit, margin_trigger=margin_hit,
                 flagged=capex_hit or margin_hit)
    return basis
