"""Provenance-bound, research-only paired valuation for flagged cyclical issuers."""
from datetime import date, timedelta
from decimal import Decimal, DecimalException, localcontext
from hashlib import sha256
import re
from unicodedata import normalize, combining

from .concept_diagnostics import inspect_concepts
from .cyclical_risk import FLAG
from .fields import SPECS

METHOD = "cycle-normalized-score-v1"
SHA256 = re.compile(r"[a-f0-9]{64}")
SCOPE_FIELDS = ("segment", "segments", "dimensions", "scenario", "contextRef", "contextref")


def missing_variant(reported_score, reason):
    return {"method": METHOD, "reported": {"score": str(reported_score)},
            "normalized": None, "reason": reason, "research_only": True}


def _full_period(start, end):
    return 350 <= (end - start).days + 1 <= 380


def _points(value, bands):
    return next((Decimal(str(points)) for threshold, points in bands
                 if value >= Decimal(str(threshold))), Decimal(0))


def _literal_periods(payload, annual, fact):
    spec = SPECS[fact.field]
    if (fact.currency != "USD" or fact.accounting_definition != spec.accounting_definition
            or annual.form not in ("10-K", "10-K/A")):
        return {}
    rows = (payload["facts"].get("us-gaap", {}).get(spec.tag, {}).get("units", {}).get("USD", ()))
    values = {}
    for row in rows:
        if (row.get("accn"), row.get("filed"), row.get("form")) != (
                annual.accession, annual.filed_on.isoformat(), annual.form):
            continue
        if any(key in row for key in SCOPE_FIELDS):
            continue
        try:
            span = date.fromisoformat(row["start"]), date.fromisoformat(row["end"])
            if type(row["val"]) not in (int, Decimal):
                continue
            value = Decimal(row["val"])
        except (KeyError, ValueError, TypeError, DecimalException):
            continue
        if value.is_finite() and _full_period(*span):
            values.setdefault(span, set()).add(value)
    return {span: v.pop() for span, v in values.items() if len(v) == 1}


def build_variants(payload, *, annual, revenue, operating_income, operating_cash_flow, capex,
                   reported_points, profit_bands, stressed_capitalization, source_sha256, original_body):
    """Rescore only profitability, cash flow and valuation; retain verified other points.

    Use the latest 10-K's restated comparatives when available, not mixed vintages.
    An exact contiguous fiscal window is mandatory, including the latest year.
    """
    total = sum(reported_points.values(), Decimal(0))
    miss = lambda reason: missing_variant(total, reason)
    items = revenue, operating_income, operating_cash_flow, capex
    latest = revenue.period_start, revenue.period_end
    if (not SHA256.fullmatch(source_sha256) or latest[1] != annual.report_end
            or not _full_period(*latest)
            or any((f.period_start, f.period_end) != latest or f.currency != "USD" for f in items)
            or revenue.value <= 0 or capex.value < 0 or stressed_capitalization <= 0):
        return miss("latest_reported_window_or_valuation_not_verified")
    if not isinstance(original_body, bytes) or not original_body:
        return miss("original_annual_filing_required_for_normalization")
    hist = [_literal_periods(payload, annual, f) for f in items]
    if any(h.get(latest) != f.value for h, f in zip(hist, items)):
        return miss("latest_annual_context_conflicts_with_verified_facts")
    joint = set.intersection(*(set(x) for x in hist))
    spans = [latest]
    for _ in range(4):
        preceding = [p for p in joint if p[1] + timedelta(days=1) == spans[-1][0]]
        if len(preceding) != 1 or hist[0][preceding[0]] <= 0 or hist[3][preceding[0]] < 0:
            break
        spans.append(preceding[0])
    concepts = ["us-gaap:" + SPECS[f.field].tag for f in items]
    verified = []
    for start,end in spans:
        try:
            evidence = inspect_concepts(original_body, cik=revenue.issuer_id, concepts=concepts,
                                        period_start=start, period_end=end)["concepts"]
            if (len(evidence) != len(items) or any(r["status"] != "exact_original_value"
                    or Decimal(r["value"]) != h[(start,end)] for r,h in zip(evidence,hist))):
                break
        except (KeyError, ValueError, UnicodeError, TypeError, DecimalException):
            break
        verified.append((start,end))
    if len(verified) < 3:
        reason = ("fewer_than_three_contiguous_exact_annual_years" if len(verified) == len(spans)
                  else "original_filing_does_not_reconcile_three_full_years")
        return {**miss(reason), "available_full_years": len(verified)}
    spans = verified
    with localcontext() as ctx:
        ctx.prec = 60
        ops = sum((hist[1][p]/hist[0][p] for p in spans), Decimal(0))/len(spans)
        cash = sum(((hist[2][p]-hist[3][p])/hist[0][p] for p in spans), Decimal(0))/len(spans)
        norm_op_income = ops * revenue.value
        norm_cash_flow = cash * revenue.value
        norm_yield = norm_cash_flow / stressed_capitalization
        adjusted_points = {**reported_points,
                           "valuation": _points(norm_yield, ((".08",20),(".06",15),(".04",10),(".02",5))),
                           "profitability": _points(ops, profit_bands),
                           "cash_flow": _points(cash, ((".20",15),(".10",10),(".05",5),("0",2)))}
        return {"method": METHOD, "reported": {
                     "score": str(total),
                     "operating_margin": str(operating_income.value / revenue.value),
                     "fcf_margin": str((operating_cash_flow.value - capex.value) / revenue.value),
                     "stressed_fcf_yield": str((operating_cash_flow.value - capex.value)/stressed_capitalization)},
                "normalized": {
                     "score": str(sum(adjusted_points.values(), Decimal(0))),
                     "operating_margin": str(ops), "fcf_margin": str(cash),
                     "estimated_operating_income": str(norm_op_income),
                     "estimated_fcf": str(norm_cash_flow), "stressed_fcf_yield": str(norm_yield),
                     "stressed_capitalization": str(stressed_capitalization),
                     "components": {k: str(v) for k, v in adjusted_points.items()},
                     "fiscal_periods": [[s.isoformat(), e.isoformat()] for s,e in spans],
                     "source_url": annual.source_url, "source_sha256": source_sha256,
                     "original_filing_sha256": sha256(original_body).hexdigest(),
                     "source_accession": annual.accession, "source_filed_on": annual.filed_on.isoformat()},
                "research_only": True}


def _decimal(value):
    if isinstance(value, bool):
        raise ValueError("boolean is not a score variant number")
    try:
        n = Decimal(str(value))
    except (TypeError, DecimalException) as exc:
        raise ValueError("invalid score variant number") from exc
    if not n.is_finite():
        raise ValueError("nonfinite score variant number")
    return n


def validate_variants(variants, reported_score):
    """Check optional nested snapshot evidence without changing the original score."""
    if variants is None:
        return None
    try:
        if (not isinstance(variants, dict) or variants.get("method") != METHOD
                or variants.get("research_only") is not True
                or _decimal(variants["reported"]["score"]) != _decimal(reported_score)):
            raise ValueError("score variant not bound to the reported score")
        n = variants["normalized"]
        if n is None:
            if not isinstance(variants.get("reason"), str) or not variants["reason"]:
                raise ValueError("missing normalization reason")
            return variants
        if (not 0 <= _decimal(n["score"]) <= 100 or not SHA256.fullmatch(n["source_sha256"])
                or not SHA256.fullmatch(n["original_filing_sha256"])
                or not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", n["source_accession"])
                or not n["source_url"].startswith("https://www.sec.gov/Archives/edgar/data/")
                or _decimal(n["stressed_capitalization"]) <= 0):
            raise ValueError("invalid normalized valuation")
        for f in ("operating_margin", "fcf_margin", "estimated_operating_income", "estimated_fcf",
                  "stressed_fcf_yield"):
            _decimal(n[f])
        spans = [(date.fromisoformat(start), date.fromisoformat(end)) for start,end in n["fiscal_periods"]]
        if (not 3 <= len(spans) <= 5 or not all(_full_period(s,e) for s,e in spans)
                or any(a[0] != b[1] + timedelta(days=1) for a,b in zip(spans, spans[1:]))
                or date.fromisoformat(n["source_filed_on"]) < spans[0][1]):
            raise ValueError("normalization has no continuous annual history")
        from .policy import SCORE_WEIGHTS
        comp = n["components"]
        if (set(comp) != set(SCORE_WEIGHTS)
                or any(not 0 <= _decimal(v) <= SCORE_WEIGHTS[k] for k,v in comp.items())
                or sum(_decimal(v) for v in comp.values()) != _decimal(n["score"])):
            raise ValueError("normalized component integrity failed")
        return variants
    except (TypeError, KeyError, AttributeError, OverflowError) as exc:
        raise ValueError("malformed score variant") from exc


def requires_review(source, decision, *, decision_date=None):
    """Apply gate to explicit positive labels, never accept evidence from the decision row."""
    labels = "".join(c for c in normalize("NFD", str(decision.get("decision_label", "")).casefold())
                     if not combining(c))
    positive = decision.get("decision_category") == "buy" or bool(
        re.search(r"(?:^|[^a-z])(?:al|yatirima uygun)(?:$|[^a-z])", labels))
    flags = set(source.get("risk_flags", ())) | set(decision.get("risk_flags", ()))
    if not positive or FLAG not in flags:
        return False
    try:
        valid = validate_variants(source.get("score_variants"), source["score"])
        if not valid or not valid.get("normalized"):
            return True
        when = date.fromisoformat(valid["normalized"]["source_filed_on"])
        return decision_date is not None and when >= date.fromisoformat(decision_date)
    except (KeyError, ValueError, TypeError):
        return True


def matched_spearman(rows, priced_result, *, mature):
    """Both variants use precisely the same issuer set and adjusted future outcomes."""
    # Lazy import keeps scoring and the forward-writer dependency graph acyclic.
    from .forward_weight_gate import spearman
    seen, pairs = set(), []
    diagnostics = {"flagged": 0, "missing_normalization": 0, "pending_price": 0,
                   "paired_issuers": 0, "reported_spearman": None, "normalized_spearman": None,
                   "delta_normalized_minus_reported": None, "research_only": True}
    for r in rows:
        cik = r["issuer_id"]
        if cik in seen or FLAG not in r.get("risk_flags", ()):
            continue
        seen.add(cik)
        diagnostics["flagged"] += 1
        try:
            v = validate_variants(r.get("score_variants"), r["score"])
            if not v or not v.get("normalized"):
                raise ValueError("normalized score absent")
            rt = _decimal(v["reported"]["score"])
            nt = _decimal(v["normalized"]["score"])
        except (KeyError, ValueError):
            diagnostics["missing_normalization"] += 1
            continue
        if not mature:
            diagnostics["pending_price"] += 1
            continue
        try:
            result = priced_result(r["symbol"])
            adj = _decimal(result["return_value"])
        except (KeyError, ValueError):
            diagnostics["pending_price"] += 1
            continue
        pairs.append((rt, nt, adj))
    diagnostics["paired_issuers"] = len(pairs)
    if not mature:
        return {**diagnostics, "status": "future_sessions_pending"}
    if len(pairs) < 3:
        return {**diagnostics, "status": "fewer_than_three_valid_paired_issuers"}
    a,b,y = map(list, zip(*pairs))
    reported, norm = spearman(a,y), spearman(b,y)
    if reported is None or norm is None:
        return {**diagnostics, "status": "tied_or_degenerate_issuer_ranks"}
    return {**diagnostics, "status": "paired_descriptive_only",
            "reported_spearman": str(reported), "normalized_spearman": str(norm),
            "delta_normalized_minus_reported": str(norm - reported)}
