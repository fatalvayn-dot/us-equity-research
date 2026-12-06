"""V2 valuation operands are in-memory only; serialize only reviewed derived metrics."""
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from .fields import SPECS
from .sector_models import MODELS
from .scoring import REQUIRED
from .reviewed_multiclass import FLAG as MULTICLASS_FLAG

SOURCE = "alpaca_sip_daily"
VALUATION_FIELDS = ("revenue", "net_income", "operating_cash_flow", "capital_expenditure")
ANNUAL_FORMS = {"10-K", "10-K/A"}
RISK_CHECKS = frozenset({"internal_controls", "customer_concentration", "nonrecurring_items",
                         "cycle_peak", "share_classes", "merger_or_suspension"})
CASH = SPECS["cash_equivalents"].tag
# Only explicitly tagged totals; do not add parent totals to their children
# or use total liabilities as interest-bearing debt.
DEBT = "LongTermDebtAndFinanceLeaseObligationsCurrent", "LongTermDebtAndFinanceLeaseObligationsNoncurrent"
DEBT_PLAIN = "LongTermDebtCurrent", "LongTermDebtNoncurrent"


def annual_cells(payload, annual, *, with_starts=False, alternates=False):
    """One latest SEC filing, USD, one adjacent annual duration, no segment."""
    fields = {name: (SPECS[name].tag, SPECS[name].instant) for name in REQUIRED}
    if alternates:
        for alternate in ("revenue_total", "productive_asset_cash_payments"):
            fields[alternate] = SPECS[alternate].tag, False
    fields.update(cash=(CASH, True), debt_current=(DEBT[0], True), debt_noncurrent=(DEBT[1], True),
                  plain_debt_current=(DEBT_PLAIN[0], True), plain_debt_noncurrent=(DEBT_PLAIN[1], True))
    taxonomy = payload["facts"].get("us-gaap", {})
    values, reasons = {}, {}
    for name, (tag, instant) in fields.items():
        pool = taxonomy.get(tag, {}).get("units", {}).get("USD", [])
        unique = set()
        for row in pool:
            if (row.get("accn"), row.get("form"), row.get("filed"), row.get("end")) != (
                    annual.accession, annual.form, str(annual.filed_on), str(annual.report_end)):
                continue
            if any(row.get(k) for k in ("segment", "dimensions", "dimension")):
                continue
            if instant and "start" in row or not instant and not row.get("start"):
                continue
            try:
                start = None if instant else date.fromisoformat(row["start"])
                if start and not 350 <= (annual.report_end - start).days + 1 <= 380:
                    continue
                raw = row["val"]
                if type(raw) not in (Decimal, int):
                    continue
                val = Decimal(raw)
                if val.is_finite() and abs(val) <= 10**20:
                    unique.add((start, val))
            except (ValueError, KeyError, TypeError, ArithmeticError):
                continue
        if len(unique) == 1:
            values[name] = next(iter(unique))
        else:
            reasons[name] = "conflicting_annual_cells" if unique else "no_same_accession_annual_usd_fact"
    if len({start for start, _ in values.values() if start is not None}) > 1:
        for name in list(values):
            if values[name][0] is not None:
                del values[name]
                reasons[name] = "annual_duration_conflict"
    return (values if with_starts else {name: val for name, (_, val) in values.items()}), reasons


def market_check(symbol, session, share_date, raw, split, adjusted, benchmark, errors, *, with_history=False):
    if any(symbol in e for e in errors):
        return next(e[symbol] for e in errors if symbol in e), None
    dates = sorted(benchmark)[-250:]
    if len(dates) != 250 or dates[-1] != session or not set(dates) <= adjusted.keys():
        return "adjusted_250_sessions_incomplete", None
    if not set(dates[-63:]) <= raw.keys() or share_date > date.fromisoformat(session):
        return "raw_price_or_63_session_volume_missing", None
    window = [day for day in dates if day >= share_date.isoformat()]
    if not window or date.fromisoformat(dates[0]) > share_date or not set(window) <= raw.keys() & split.keys():
        return "share_to_close_split_check_incomplete", None
    if any(abs(Decimal(str(raw[day][0])) / Decimal(str(split[day])) - 1) > Decimal(".0001") for day in window):
        return "split_since_disclosed_count_requires_review", None
    volume = median(Decimal(str(raw[day][0])) * raw[day][1] for day in dates[-63:])
    if volume < Decimal(5_000_000):
        return "insufficient_observed_trading_liquidity", None
    close = Decimal(str(raw[session][0]))
    if not with_history:
        return None, close
    observations = [Decimal(str(adjusted[day])) for day in dates]
    changes = [b/a - 1 for a,b in zip(observations, observations[1:])]
    mean = sum(changes) / len(changes)
    vol = (252 * sum((r-mean)**2 for r in changes)/(len(changes)-1)).sqrt()
    return None, (close, vol, volume)


def ratios(raw_close, shares, cells):
    """Exact internally, round the ratios for research output, never emit operands."""
    cap = raw_close * shares
    if not cap.is_finite() or cap <= 0:
        raise ValueError("invalid capitalization")
    def round_ratio(v):
        return str(v.quantize(Decimal(".01")))
    rev, income = cells.get("revenue"), cells.get("net_income")
    cashflow, capex = cells.get("operating_cash_flow"), cells.get("capital_expenditure")
    fcf = None if cashflow is None or capex is None or capex < 0 else cashflow - capex
    cash = cells.get("cash")
    pairs = (("debt_current", "debt_noncurrent"), ("plain_debt_current", "plain_debt_noncurrent"))
    debt = next((sum(cells[k] for k in pair) for pair in pairs
                 if all(k in cells and cells[k] >= 0 for k in pair)), None)
    ev = cap + debt - cash if debt is not None and cash is not None and cash >= 0 else None
    return dict(fcf_yield_pct=round_ratio(100*fcf/cap) if fcf is not None else None,
        price_to_earnings=round_ratio(cap/income) if income is not None and income > 0 else None,
        price_to_sales=round_ratio(cap/rev) if rev is not None and rev > 0 else None,
        enterprise_value_to_sales=round_ratio(ev/rev) if ev is not None and ev > 0 and rev is not None and rev > 0 else None,
        enterprise_value_to_fcf=round_ratio(ev/fcf) if ev is not None and ev > 0 and fcf is not None and fcf > 0 else None)


def gate(*, valuation_ok, financial_missing, sic, component_scores, risk_states):
    """Full score is possible only with six validated upstream components and known risk state."""
    from .policy import SCORE_WEIGHTS
    if set(risk_states) - RISK_CHECKS or any(s not in ("clear", "flagged", "unknown") for s in risk_states.values()):
        raise ValueError("unknown risk state")
    blockers = list(financial_missing)
    if sic not in MODELS:
        blockers.append("unsupported_sector_model")
    if not valuation_ok:
        blockers.append("valuation_or_history_not_verified")
    complete = set(component_scores) == set(SCORE_WEIGHTS) and all(
        type(v) in (Decimal, int) and Decimal(v).is_finite() and 0 <= v <= SCORE_WEIGHTS[k]
        for k, v in component_scores.items())
    if not complete:
        blockers.append("six_verified_components_missing")
    flags = sorted(k for k, val in risk_states.items() if val == "flagged")
    unknown = sorted(k for k in RISK_CHECKS if risk_states.get(k, "unknown") == "unknown")
    status = "blocked" if blockers else "review_pending" if flags or unknown else "automatic_full"
    return dict(status=status, blockers=blockers, flagged=flags, unresolved_risk_checks=unknown,
                score=str(sum(component_scores.values())) if status == "automatic_full" else None,
                price_source=SOURCE if valuation_ok else None)
