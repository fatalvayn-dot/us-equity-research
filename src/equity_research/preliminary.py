"""Sparse, evidence-backed common-core scores for companies without full models.

Missing inputs are omitted and the original component weights are renormalized.
This module never turns absent data into a zero or a neutral imputation.
"""
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from statistics import median

LEGACY_PRELIMINARY_MODEL_VERSION = "fresh100-common-core-preliminary-v1"
TWO_COMPONENT_MODEL_VERSION = "fresh100-common-core-preliminary-v2"
PRELIMINARY_MODEL_VERSION = "fresh100-common-core-preliminary-v3"
PRELIMINARY_MODEL_VERSIONS = (LEGACY_PRELIMINARY_MODEL_VERSION, TWO_COMPONENT_MODEL_VERSION, PRELIMINARY_MODEL_VERSION)
VERY_LOW_CONFIDENCE = "very_low"
PRELIMINARY_MODEL_IDS = {
    version: f"common_financial_core_v{index}"
    for index, version in enumerate(PRELIMINARY_MODEL_VERSIONS, 1)
}


def allows_research_ranking(row):
    """List-only scores are not recommendation inputs or leaderboard entries."""
    return row.get("confidence") != VERY_LOW_CONFIDENCE and row.get("ranking_eligible") is not False
CORE_WEIGHTS = {
    "financial_strength": Decimal("20"),
    "valuation": Decimal("20"),
    "growth": Decimal("20"),
    "profitability": Decimal("15"),
    "cash_flow": Decimal("15"),
    "risk": Decimal("10"),
}
CORE_FIELDS = {
    "financial_strength": ("assets", "liabilities", "current_assets", "current_liabilities"),
    "valuation": ("operating_cash_flow", "capital_expenditure", "price", "shares"),
    "growth": ("revenue", "prior_revenue"),
    "profitability": ("operating_income", "revenue"),
    "cash_flow": ("operating_cash_flow", "capital_expenditure", "revenue"),
    "risk": ("financial_review",),
}


def _fact(company, name):
    item = next((x for x in company.get("fields", [])
                 if x.get("query", {}).get("field") == name and x.get("state") == "collected"), None)
    if not item or not isinstance(item.get("fact"), dict):
        return None
    return item["fact"]


def revenue_stage(facts, issuer_id, observed_components):
    """Explicit audited issuer-level nonpositive revenue, never missing/annualized."""
    if len(observed_components) != 1 or set(observed_components) & {"growth", "cash_flow", "profitability"}:
        return None
    verified = []
    for field in ("revenue", "revenue_total"):
        f = facts.get(field)
        if (not isinstance(f, dict) or not issuer_id or f.get("issuer_id") != issuer_id
                or f.get("consolidation_scope") != "SEC_companyfacts_entire_filing_entity"
                or f.get("form") not in {"10-K", "10-K/A"} or f.get("currency") != "USD"
                or not f.get("filing_accession") or not f.get("accounting_definition")
                or any(f.get(k) for k in ("segments", "dimensions", "segment", "dimension"))):
            continue
        try:
            start, end = (date.fromisoformat(str(f[k])) for k in ("period_start", "period_end"))
            value = Decimal(str(f["value"]))
        except (KeyError, ValueError, ArithmeticError):
            continue
        if 350 <= (end - start).days + 1 <= 380 and value.is_finite():
            verified.append((field, f, value))
    # Different verified periods or a positive audited total take precedence over zero.
    if (not verified or len({(str(f["period_start"]), str(f["period_end"]))
                             for _, f, _ in verified}) != 1 or any(v > 0 for _, _, v in verified)):
        return None
    field, fact, _ = verified[0]
    return dict(field=field, **{k: fact[k] for k in ("period_start", "period_end", "currency",
                 "value", "accounting_definition", "filing_accession", "form")})


def revenue_stage_diagnostics(evidence):
    if evidence is None:
        return {}
    return {
        "company_stage": "gelirsiz_evre",
        "component_status": {component: {"state": "structurally_not_applicable",
                             "reason": "nonpositive_revenue"} for component in ("growth", "cash_flow")},
        "revenue_stage_evidence": evidence,
    }


def _same_period(*facts):
    return bool(facts) and len({(f.get("period_start"), f.get("period_end"), f.get("currency"))
                                 for f in facts}) == 1


def _bands(value, thresholds):
    return next((Decimal(str(points)) for threshold, points in thresholds
                 if value >= Decimal(str(threshold))), Decimal(0))


def _inverse_bands(value, thresholds):
    return next((Decimal(str(points)) for threshold, points in thresholds
                 if value <= Decimal(str(threshold))), Decimal(0))


def preliminary_price_key(company, valuation_row):
    """Match one unambiguous raw quote in either supported report shape."""
    row = valuation_row or {}
    if row.get("issuer_id") != company["issuer_id"] or row.get("symbol") != company["symbol"]:
        return None
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + company["symbol"] + "?interval=1d&range=5d")
    proofs = [item.get("raw_sha256") for item in row.get("source_observations", [])
              if isinstance(item, dict) and item.get("url") == url]
    price = row.get("price_check") or {}
    evidence = price.get("evidence") or {}
    if (price.get("status") == "valid" and evidence.get("source_url") == url
            and evidence.get("issuer_id") == company["issuer_id"]
            and evidence.get("symbol") == company["symbol"]):
        proofs.append(evidence.get("raw_sha256"))
    if not proofs or not all(isinstance(sha, str) and sha for sha in proofs) or len(set(proofs)) != 1:
        return None
    return url, proofs[0]


def _short_window_liquidity(company, valuation_row, price_response):
    """A clearly half-weighted liquidity observation when long history is unavailable."""
    proof = preliminary_price_key(company, valuation_row)
    if not price_response or proof != (price_response.url, price_response.sha256):
        return None
    try:
        payload = json.loads(price_response.body)
        chart = payload["chart"]
        if chart.get("error") is not None or len(chart.get("result", [])) != 1:
            return None
        item = chart["result"][0]; meta = item["meta"]
        if (meta.get("symbol") != company["symbol"] or meta.get("currency") != "USD"
                or meta.get("instrumentType") != "EQUITY" or meta.get("dataGranularity") != "1d"
                or meta.get("range") != "5d"):
            return None
        market_stamp = meta.get("regularMarketTime")
        if type(market_stamp) is not int:
            return None
        market_at = datetime.fromtimestamp(market_stamp, timezone.utc)
        if market_at > price_response.retrieved_at:
            return None
        timestamps = item["timestamp"]; quotes = item["indicators"]["quote"]
        if len(quotes) != 1 or not isinstance(timestamps, list):
            return None
        close, volume = quotes[0]["close"], quotes[0]["volume"]
        if not isinstance(close, list) or not isinstance(volume, list) or len(close) != len(timestamps) or len(volume) != len(timestamps):
            return None
        quote_day = market_at.date()
        rows = []
        for stamp, c, v in zip(timestamps, close, volume):
            if type(stamp) is not int or type(v) is not int or v < 0 or type(c) not in (int, float):
                continue
            at = datetime.fromtimestamp(stamp, timezone.utc)
            if at.date() >= quote_day or at > price_response.retrieved_at:
                continue
            close_value = Decimal(str(c))
            if close_value > 0 and close_value.is_finite():
                rows.append(close_value * Decimal(v))
        if len(rows) < 3:
            return None
        median_volume = median(rows)
        score = Decimal(2) if median_volume >= 50000000 else Decimal(1) if median_volume >= 10000000 else Decimal(0)
        return score, {"formula": "5-session median close*volume; liquidity-only 2-point subcomponent",
                       "median_daily_dollar_volume": median_volume, "observations": len(rows),
                       "market_at": market_at, "source_url": price_response.url,
                       "raw_sha256": price_response.sha256}
    except (KeyError, TypeError, ValueError, ArithmeticError, OverflowError):
        return None


def preliminary_score(company, peer, valuation_row, price_response=None, *,
                      model_version=PRELIMINARY_MODEL_VERSION):
    """Return a low/medium/high-confidence score from complete available components."""
    if model_version not in PRELIMINARY_MODEL_VERSIONS:
        raise ValueError("unsupported preliminary score model")
    legacy = model_version == LEGACY_PRELIMINARY_MODEL_VERSION
    list_only_model = model_version == PRELIMINARY_MODEL_VERSION
    minimum = 2 if model_version == TWO_COMPONENT_MODEL_VERSION else 1
    facts = {name: _fact(company, name) for name in (
        "assets", "liabilities", "current_assets", "current_liabilities", "net_income",
        "operating_income", "operating_cash_flow", "capital_expenditure", "revenue")}
    values = {name: Decimal(item["value"]) for name, item in facts.items() if item is not None}
    available = {}
    component_weights = {}
    bases = {}
    missing = set()

    balance_fields = ("assets", "liabilities", "current_assets", "current_liabilities")
    if all(facts.get(k) for k in balance_fields) and _same_period(*(facts[k] for k in balance_fields)):
        a, l, ca, cl = (values[k] for k in balance_fields)
        if a > 0 and cl > 0:
            leverage, current_ratio = l / a, ca / cl
            available["financial_strength"] = (
                _inverse_bands(leverage, ((".3", 10), (".5", 7.5), (".7", 5), ("1", 2.5)))
                + _bands(current_ratio, (("2", 10), ("1.5", 7.5), ("1", 5), (".75", 2.5))))
            bases["financial_strength"] = {"formula": "liabilities/assets + current_assets/current_liabilities",
                                           "liabilities_to_assets": leverage, "current_ratio": current_ratio}
            component_weights["financial_strength"] = CORE_WEIGHTS["financial_strength"]
    else:
        missing.update(balance_fields)

    revenue, operating_income = facts.get("revenue"), facts.get("operating_income")
    if revenue and operating_income and _same_period(revenue, operating_income) and values["revenue"] > 0:
        margin = values["operating_income"] / values["revenue"]
        available["profitability"] = _bands(margin, ((".20", 15), (".12", 10), (".05", 5), ("0", 2)))
        component_weights["profitability"] = CORE_WEIGHTS["profitability"]
        bases["profitability"] = {"formula": "operating_income/revenue; shared provisional bands", "margin": margin,
                                  "source_definitions": [operating_income["accounting_definition"], revenue["accounting_definition"]]}
    elif operating_income:
        total_revenue = _fact(company, "revenue_total")
        total_value = Decimal(total_revenue["value"]) if total_revenue else Decimal(0)
        if total_revenue and _same_period(operating_income, total_revenue) and total_value > 0:
            margin = Decimal(operating_income["value"]) / total_value
            available["profitability"] = _bands(margin, ((".20", 15), (".12", 10), (".05", 5), ("0", 2)))
            component_weights["profitability"] = CORE_WEIGHTS["profitability"]
            bases["profitability"] = {"formula": "operating_income/revenue_total; exact same-period reported concepts",
                                      "margin": margin, "source_definitions": [operating_income["accounting_definition"], total_revenue["accounting_definition"]]}
        else:
            missing.update(("operating_income", "revenue"))
    else:
        net_income = facts.get("net_income") or _fact(company, "profit_loss")
        net_revenue = revenue or _fact(company, "revenue_total")
        if net_income and net_revenue and _same_period(net_income, net_revenue) and Decimal(net_revenue["value"]) > 0:
            net_margin = Decimal(net_income["value"]) / Decimal(net_revenue["value"])
            available["profitability"] = _bands(net_margin, ((".15", 15), (".10", 10), (".05", 5), ("0", 2)))
            component_weights["profitability"] = CORE_WEIGHTS["profitability"]
            bases["profitability"] = {"formula": "net_income/revenue; net-margin bands",
                                      "margin": net_margin, "source_definitions": [net_income["accounting_definition"], net_revenue["accounting_definition"]]}
    if "profitability" not in available:
        gross_profit = _fact(company, "gross_profit")
        gross_revenue = revenue or _fact(company, "revenue_total")
        if gross_profit and gross_revenue and _same_period(gross_profit, gross_revenue):
            if Decimal(gross_revenue["value"]) > 0:
                gross_margin = Decimal(gross_profit["value"]) / Decimal(gross_revenue["value"])
                available["profitability"] = _bands(gross_margin, ((".40", 15), (".25", 10), (".10", 5), ("0", 2)))
                component_weights["profitability"] = CORE_WEIGHTS["profitability"]
                bases["profitability"] = {"formula": "gross_profit/revenue_total; gross-margin bands",
                                          "margin": gross_margin, "source_definitions": [gross_profit["accounting_definition"], gross_revenue["accounting_definition"]]}
            else:
                missing.update(("gross_profit", "revenue_total"))
        else:
            missing.update(("operating_income", "revenue", "gross_profit", "revenue_total"))

    ocf, capex = facts.get("operating_cash_flow"), facts.get("capital_expenditure")
    if ocf and capex and revenue and _same_period(ocf, capex, revenue) and values["revenue"] > 0:
        cash_margin = (values["operating_cash_flow"] - values["capital_expenditure"]) / values["revenue"]
        available["cash_flow"] = _bands(cash_margin, ((".20", 15), (".10", 10), (".05", 5), ("0", 2)))
        component_weights["cash_flow"] = CORE_WEIGHTS["cash_flow"]
        bases["cash_flow"] = {"formula": "(operating_cash_flow-capital_expenditure)/revenue", "margin": cash_margin}
    else:
        missing.update(("operating_cash_flow", "capital_expenditure", "revenue"))

    prior_revenue = None
    if peer and peer.get("symbol") == company.get("symbol") and peer.get("status") == "review_required":
        calc = next((x for x in peer.get("calculations", []) if x.get("field") == "revenue"), None)
        if calc and calc.get("value") is not None and len(calc.get("inputs", [])) == 2:
            current, prior = calc["inputs"]
            current_fact = facts.get("revenue")
            if current_fact and all(current.get(k) == current_fact.get(k) for k in
                                    ("issuer_id", "period_start", "period_end", "currency", "accounting_definition", "value")):
                prior_revenue = Decimal(prior["value"])
                growth = Decimal(str(calc["value"]))
                available["growth"] = _bands(growth, ((".20", 20), (".10", 15), (".05", 10), ("0", 5)))
                component_weights["growth"] = CORE_WEIGHTS["growth"]
                bases["growth"] = {"formula": "exact comparable annual revenue growth", "growth": growth,
                                   "current": current, "prior": prior}
    if "growth" not in available:
        missing.update(("revenue", "prior_revenue"))

    v = (valuation_row or {}).get("valuation")
    if v and ocf and capex:
        try:
            price = Decimal(str(v["price"]["value"]))
            shares = Decimal(str(v["disclosed_shares"]["value"]))
            fcf = values["operating_cash_flow"] - values["capital_expenditure"]
            market_cap = price * shares * Decimal("1.25")
            if price > 0 and shares > 0 and market_cap > 0 and _same_period(ocf, capex):
                fcf_yield = fcf / market_cap
                available["valuation"] = _bands(fcf_yield, ((".08", 20), (".06", 15), (".04", 10), (".02", 5)))
                component_weights["valuation"] = CORE_WEIGHTS["valuation"]
                bases["valuation"] = {"formula": "FCF/(price*disclosed shares*1.25)", "fcf_yield": fcf_yield,
                                      "price_source": v["price"], "shares_source": v["disclosed_shares"]}
        except (KeyError, TypeError, ValueError, ArithmeticError):
            pass
    if "valuation" not in available:
        missing.update(("price", "shares", "operating_cash_flow", "capital_expenditure"))

    review = company.get("financial_assessment", {})
    unresolved = review.get("unresolved_checks", [] if legacy else None)
    if isinstance(unresolved, list) and not unresolved and (legacy or isinstance(review.get("watch_flags"), list)):
        flags = review.get("watch_flags", [])
        net_loss = Decimal(2) if values.get("net_income", Decimal(0)) < 0 else Decimal(0)
        available["risk"] = max(Decimal(0), Decimal(10) - 2 * len(flags) - net_loss)
        component_weights["risk"] = CORE_WEIGHTS["risk"]
        bases["risk"] = {"formula": "10 - 2*financial_watch_flags - net_loss_penalty",
                          "watch_flags": flags, "net_loss_penalty": net_loss}
    else:
        missing.add("financial_review")

    history = (valuation_row or {}).get("history_check", {}).get("evidence")
    if "risk" not in available and isinstance(history, dict) and history.get("status", "valid") == "valid":
        try:
            volatility = Decimal(str(history["annualized_sample_volatility"]))
            dollar_volume = Decimal(str(history["median_63_session_close_times_volume"]))
            vol_penalty = _bands(volatility, ((".60", 3), (".40", 2), (".25", 1)))
            liquidity_penalty = Decimal(0) if dollar_volume >= 50000000 else Decimal(1) if dollar_volume >= 10000000 else Decimal(2)
            available["risk"] = max(Decimal(0), Decimal(5) - vol_penalty - liquidity_penalty)
            component_weights["risk"] = Decimal(5)
            bases["risk"] = {"formula": "5 - observed-volatility penalty - observed-dollar-volume penalty; market-only risk half-weight",
                              "annualized_sample_volatility": volatility,
                              "median_63_session_close_times_volume": dollar_volume,
                              "volatility_penalty": vol_penalty, "liquidity_penalty": liquidity_penalty,
                              "source_url": history.get("source_url"), "raw_sha256": history.get("raw_sha256")}
        except (KeyError, ValueError, TypeError, ArithmeticError):
            pass
    if "risk" not in available:
        short_liquidity = _short_window_liquidity(company, valuation_row, price_response)
        if short_liquidity is not None:
            available["risk"], bases["risk"] = short_liquidity
            component_weights["risk"] = Decimal(2)
            missing.add("63_session_market_risk_history")

    used = sum((component_weights[name] for name in available), Decimal(0))
    coverage = used
    list_only = list_only_model and len(available) == 1
    eligible = len(available) >= minimum
    if eligible:
        total = sum(available.values(), Decimal(0)) * Decimal(100) / used
        confidence = VERY_LOW_CONFIDENCE if list_only else "high" if coverage >= 80 else "medium" if coverage >= 50 else "low"
        used_weights = {name: component_weights[name] * Decimal(100) / used for name in available}
    else:
        total, confidence, used_weights = None, "low", {}

    assessment = company.get("financial_assessment", {})
    risk_flags = []
    if assessment.get("unresolved_checks"):
        risk_flags.extend("unresolved:" + str(x) for x in assessment["unresolved_checks"])
    if "assets" in values and "liabilities" in values and values["liabilities"] > values["assets"]:
        risk_flags.append("negative_equity_balance_deficit")
    if company.get("scope_status") not in (None, "eligible", "reviewed"):
        risk_flags.append("sector_scope_not_cleared")
    if "risk" in bases and "5-session" in bases["risk"].get("formula", ""):
        risk_flags.append("short_history_liquidity_only")
    risk_flags.extend(("participation_screen_pending", "alcohol_activity_screen_pending"))
    components = {name: {"weight": weight, "score": available.get(name),
                         "effective_weight": component_weights.get(name, Decimal(0)),
                         "used_weight_pct": used_weights.get(name),
                         "basis": bases.get(name)} for name, weight in CORE_WEIGHTS.items()}
    missing.update(field for name, fields in CORE_FIELDS.items() if name not in available for field in fields)
    stage_evidence = (revenue_stage({**facts, "revenue_total": _fact(company, "revenue_total")},
                                    company.get("issuer_id"), available) if list_only_model else None)
    if stage_evidence is not None:
        missing.discard("prior_revenue")
        missing.discard("revenue")
        if stage_evidence["field"] == "revenue_total":
            missing.discard("revenue_total")
        # These fields may still be legitimately missing for valuation; do not
        # report a verified cash input as missing solely because of the margin.
        missing.difference_update(name for name in ("operating_cash_flow", "capital_expenditure")
                                  if facts.get(name) is not None)
    result = {
        **revenue_stage_diagnostics(stage_evidence),
        "score_type": "preliminary" if eligible else "unscored",
        "model_version": model_version,
        "total_score": total,
        "data_coverage_pct": coverage,
        "confidence": confidence,
        "missing_fields": sorted(missing),
        "risk_flags": sorted(set(risk_flags)),
        "used_weights": used_weights,
        "components": components,
        "score_status": ("single_component_list_only" if list_only else "scored" if eligible else "insufficient_supported_components"
                         if available else "no_observable_core_component"),
    }
    if not legacy:
        result["observed_component_count"] = len(available)
        result["minimum_supported_components"] = minimum
    if list_only_model:
        result.update(ranking_eligible=eligible and not list_only,
                      decision_eligible=eligible and not list_only)
    return result
