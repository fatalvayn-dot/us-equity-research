"""Read-only A-v2 valuation probe. No raw market inputs in artifacts or logs."""
import argparse
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import re

from equity_research.companyfacts import SecCompanyFacts, companyfacts_url
from equity_research.forward_valuation import (ANNUAL_FORMS, MULTICLASS_FLAG, SOURCE,
    annual_cells, gate, market_check, ratios)
from equity_research.providers import ProviderFailure
from equity_research.reviewed_multiclass import filing_url, review
from equity_research.assessment import assess_financials
from equity_research.cyclical_risk import applicable, historical_cyclical_risk
from equity_research.fields import SPECS
from equity_research.legal_evidence import registered_legal_contraindications
from equity_research.models import FactRequest
from equity_research.scoring import ALTERNATE_DEFINITIONS, REQUIRED, SHARE_UPLIFT, operating_components
from equity_research.sector_models import MODELS
from equity_research.sector_policy import definite_primary_activity_exclusion
from equity_research.submissions import parse_submissions, submissions_url
from equity_research.transport import HttpTransport, RateLimiter, strict_json
from equity_research.valuation import (SNAPSHOT_TTL, ShareFailure, disclosed_shares, verify_share_class)
from scripts import forward_alpaca
from scripts.us_market_data_probe import completed_session

A_FILE = Path("docs/evidence/us-forward-review-selection-v2-2026-12-06.json")
SCORES = Path("data/analyst/us-forward-scored-input.json")
# Research comparison only; never input to the automated score.
PRIOR_SCORES = {"ALAB":77, "CRDO":77, "MU":87, "NBIX":79, "PLTR":77}
PRIOR_CROSSCHECK_FCF_YIELD_PCT = {"AUPH":"6.846", "ISRG":"1.704", "ADI":"3.227",
                                   "INCY":"5.521", "MLI":"5.919"}
# Only documented affirmative flags. Absence is not clearance.
KNOWN_FLAGS = {"NVDA":{"internal_controls"}, "MPWR":{"internal_controls"},
    "CRDO":{"customer_concentration"}, "MU":{"cycle_peak"}, "INCY":{"nonrecurring_items"},
    "MLI":{"nonrecurring_items"}, "RIGL":{"nonrecurring_items"}}
# Affirmative manual-review evidence, following the initial automated run.
# No qualitative score delta is inferred from these review notes.
REVIEW_EVIDENCE = {
    "CF": ("nonrecurring_items", "https://www.sec.gov/Archives/edgar/data/1324404/000132440426000025/cf-20260930.htm",
           "2026 dokuz ay: 137 milyon USD sigorta tahsilatı, yaklaşık 170 milyon USD dava uzlaşması kazancı."),
    "FSLR": ("customer_concentration", "https://www.sec.gov/Archives/edgar/data/1274494/000127449426000021/fslr-20251231.htm",
             "2025 net satışlarının en az %10'u ayrı ayrı Silicon Ranch ve NextEra kaynaklı."),
    "DVN": ("merger_or_suspension", "https://www.sec.gov/Archives/edgar/data/1090012/000119312526451216/dvn-20260930.htm",
            "Coterra 7 Mayıs 2026'da birleşti; 2025 tek başına Devon nakit akışı bugünkü grubu temsil etmiyor."),
    "EOG": ("merger_or_suspension", "https://www.sec.gov/Archives/edgar/data/821189/000082118926000227/eog-20260930.htm",
            "Encino satın alımının muhasebe dağıtımı 2026 üçüncü çeyreğinde kesinleşti; baz dönem farkı var.")
}


def original_url(metadata, cik, accession):
    results = [doc for acc, doc in zip(metadata["filings"]["recent"]["accessionNumber"],
                                      metadata["filings"]["recent"]["primaryDocument"], strict=True)
               if acc == accession]
    if (len(results) != 1 or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", results[0])
            or ".." in results[0]):
        raise ValueError("missing original filing")
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/{results[0]}"


def components(*, cells, payload, annual, cf, snap, filing, shares, market, cutoff, states, row):
    """No changes to the model weights; block absent and unproved inputs."""
    model_id = MODELS.get(snap.sic_label)
    if model_id is None or snap.entity_type_label != "operating":
        return {}, ["sector_or_operating_scope_not_supported"]
    if registered_legal_contraindications(filing, snap.issuer_id)["blocked"]:
        return {}, ["security_requires_specialized_review"]
    raw = {}
    selected_fields = {}
    missing = []
    for name in REQUIRED:
        key = name if name in cells else ALTERNATE_DEFINITIONS.get(name)
        if key not in cells:
            missing.append(name)
            continue
        start, value = cells[key]
        spec = SPECS[key]
        req = FactRequest(snap.issuer_id,key,start,annual.report_end,"USD","currency",spec.accounting_definition,cutoff)
        fact = SecCompanyFacts(None)._extract(req,spec.tag,cf,payload)
        if fact is None or fact.value != value:
            missing.append(name + "_sec_confirmation")
            continue
        raw[key] = fact
        selected_fields[name] = key
    if missing:
        return {}, missing
    src = selected_fields.__getitem__
    revenue = raw[src("revenue")]
    capex = raw[src("capital_expenditure")]
    assets, liabilities, ca, cl, ni, oi, ocf, ppe, sales = (raw[src(k)].value for k in REQUIRED)
    if assets <= 0 or cl <= 0 or sales <= 0 or ppe < 0:
        return {}, ["unsupported_ratio_base_or_capex_sign"]
    period_start = revenue.period_start
    assessment = assess_financials(raw, issuer_id=snap.issuer_id, period_start=period_start,
        period_end=annual.report_end, currency="USD",as_of=cutoff)
    if assessment["quantitative_gate"] != "no_screen_trigger":
        return {}, [assessment["quantitative_gate"]]
    previous_end = period_start - timedelta(days=1)
    prior_cells, _ = annual_cells(payload, replace(annual, report_end=previous_end),
                                  with_starts=True, alternates=True)
    if revenue.field not in prior_cells or prior_cells[revenue.field][1] <= 0:
        return {}, ["comparable_prior_revenue_missing"]
    prior_start, prior_value = prior_cells[revenue.field]
    spec = SPECS[revenue.field]
    request = FactRequest(snap.issuer_id,revenue.field,prior_start,previous_end,"USD","currency",
                          spec.accounting_definition,cutoff)
    prior = SecCompanyFacts(None)._extract(request,spec.tag,cf,payload)
    if prior is None or prior.value != prior_value:
        return {}, ["comparable_prior_revenue_unconfirmed"]
    if not applicable(snap.sic_label, snap.issuer_id):
        states["cycle_peak"] = "clear"
    else:
        cyc = historical_cyclical_risk(payload, annual=annual, capex=capex, revenue=revenue,
                                        operating_income=raw["operating_income"])
        if cyc["flagged"]:
            states["cycle_peak"] = "flagged"
        elif "capex_change" in cyc and "mean_prior_operating_margin" in cyc and states.get("cycle_peak") != "flagged":
            states["cycle_peak"] = "clear"
    price, volatility, dollar_volume = market
    precision = shares["decimals"]
    rounding = Decimal(0) if precision == "INF" else Decimal(10) ** (-int(precision))
    stressed_cap = price * (shares["value"] + rounding) * (1 + SHARE_UPLIFT)
    cash = ocf - ppe
    points, _, _ = operating_components(leverage=liabilities/assets,liquidity=ca/cl,
        stressed_yield=cash/stressed_cap,growth=sales/prior.value-1,margin=oi/sales,cash_margin=cash/sales,
        model_id=model_id,vol=volatility,dollar_volume=dollar_volume,net_income=ni,
        watch_flags=assessment["watch_flags"])
    row["component_basis"] = {k:v for k,v in selected_fields.items()}
    row["computed_research_components"] = {k:str(v) for k,v in points.items()}
    if row["prior_full_score"] is not None:
        row["computed_minus_prior_research_score"] = str(sum(points.values())-row["prior_full_score"])
    return points, []


def run():
    selection = json.loads(A_FILE.read_bytes())["A"]
    roster = {row["symbol"]: row["issuer_id"] for row in json.loads(SCORES.read_bytes())["scores"]}
    names = selection["symbols"]
    if len(names) != 20 or len(set(names)) != 20 or len({roster[s] for s in names}) != 20:
        raise ValueError("invalid A population")
    now = datetime.now(timezone.utc)
    target = completed_session(now)[0].isoformat()
    # The same completed target is required for each lane, and there is no fallback.
    raw, re_, rc, rt = forward_alpaca.collect_bars(names, target, days=400, adjustment="raw", include_volume=True)
    split, se, sc, st = forward_alpaca.collect_bars(names, target, days=400, adjustment="split")
    adjusted, ae, ac, at = forward_alpaca.collect_bars(names + ["SPY"], target, days=400)
    user_agent = os.environ.get("SEC_USER_AGENT")
    limiter = RateLimiter(interval=.4)
    json_client = HttpTransport(user_agent=user_agent, allowed_hosts={"data.sec.gov"}, limiter=limiter,
                                max_bytes=30_000_000,max_attempts=2) if user_agent else None
    html_client = HttpTransport(user_agent=user_agent, allowed_hosts={"www.sec.gov"}, limiter=limiter,
                max_bytes=30_000_000,max_attempts=2,accept="text/html") if user_agent else None
    results = []
    for symbol in names:
        cik = roster[symbol]
        states = {f:"flagged" for f in KNOWN_FLAGS.get(symbol, ())}
        row = {"symbol":symbol, "issuer_id":cik, "prior_full_score":PRIOR_SCORES.get(symbol),
               "prior_crosscheck_fcf_yield_pct":PRIOR_CROSSCHECK_FCF_YIELD_PCT.get(symbol)}
        results.append(row)
        if symbol in REVIEW_EVIDENCE:
            flag, source, note = REVIEW_EVIDENCE[symbol]
            states[flag] = "flagged"
            row["filed_risk_review"] = dict(flag=flag, sec_source=source, finding=note)
        stage = "sec_named_access"
        sic = None
        missing = []
        points = {}
        try:
            if not json_client:
                raise ValueError("SEC_USER_AGENT missing")
            stage = "sec_access_or_identity"
            metadata = json_client.get(submissions_url(cik))
            cf = json_client.get(companyfacts_url(cik))
            cutoff = datetime.now(timezone.utc)
            snap = parse_submissions(metadata, cik)
            if symbol not in snap.tickers:
                raise ValueError("SEC ticker mismatch")
            sic = snap.sic_label
            row["sic"] = sic
            stage = definite_primary_activity_exclusion(sic)
            if stage:
                raise ValueError("permanent sector exclusion")
            stage = "sec_annual_filing"
            annual = snap.latest_annual()
            if not annual or annual.form not in ANNUAL_FORMS or not 0 <= (date.fromisoformat(target) - annual.report_end).days <= 460 or annual.filed_on >= date.fromisoformat(target):
                raise ValueError("annual filing not available under safe cutoff")
            payload = SecCompanyFacts._parse(cf,cik)[1]
            cells, field_reasons = annual_cells(payload, annual)
            candidate_cells, _ = annual_cells(payload, annual, with_starts=True, alternates=True)
            missing = [k for k in REQUIRED if k not in candidate_cells and ALTERNATE_DEFINITIONS.get(k) not in candidate_cells]
            row.update(annual_period=str(annual.report_end), annual_source=annual.source_url,
                       sec_companyfacts=cf.url, field_reasons=field_reasons)
            stage = "sec_shares_dei_or_class"
            approved = filing_url(cik, symbol)
            if approved:
                filing = html_client.get(approved)
                cutoff = datetime.now(timezone.utc)
                shares = review(metadata, filing, as_of=cutoff, ttl=SNAPSHOT_TTL, cik=cik, symbol=symbol)
                available = shares["available_at"]
                states["share_classes"] = "flagged"
                row["share_flag"] = MULTICLASS_FLAG
            else:
                preliminary = disclosed_shares(cf, cik=cik, as_of=cutoff)
                if preliminary is None:
                    raise ValueError("share count missing")
                filing = html_client.get(original_url(strict_json(metadata.body),cik,preliminary["accession"]))
                cutoff = datetime.now(timezone.utc)
                shares = verify_share_class(preliminary, metadata, filing, symbol=symbol, as_of=cutoff)
                available = preliminary["available_at"]
                states["share_classes"] = "clear"
            row.update(dei_concept=shares["concept"], shares_disclosed_on=str(shares["disclosed_on"]),
                       shares_source=shares["original_filing"]["url"])
            stage = "shares_not_public_by_target_close"
            if available > forward_alpaca.close_for(date.fromisoformat(target)):
                raise ValueError("share count after target")
            stage, market = market_check(symbol, target, shares["disclosed_on"], raw[symbol], split[symbol],
                                      adjusted[symbol], adjusted["SPY"], (re_, se, ae), with_history=True)
            if market is None:
                raise ValueError("market evidence rejected")
            stage = "ratio_arithmetic"
            if "revenue" not in cells and "revenue_total" in candidate_cells:
                cells["revenue"] = candidate_cells["revenue_total"][1]
                row.setdefault("valuation_definition_variants", {})["revenue"] = "revenue_total"
            if "capital_expenditure" not in cells and "productive_asset_cash_payments" in candidate_cells:
                cells["capital_expenditure"] = candidate_cells["productive_asset_cash_payments"][1]
                row.setdefault("valuation_definition_variants", {})["capital_expenditure"] = "productive_asset_cash_payments"
            derived = ratios(market[0], shares["value"], cells)
            row.update(indicators=derived, target_session=target, price_source=SOURCE,
                       share_split_test="raw_vs_split_since_dated_cover", history_sessions=250)
            if derived["enterprise_value_to_sales"] is not None or derived["enterprise_value_to_fcf"] is not None:
                row["ev_scope"] = "long_term_debt_current_and_noncurrent_less_cash_proxy"
            old = row["prior_crosscheck_fcf_yield_pct"]
            if old is not None and derived["fcf_yield_pct"] is not None:
                row["fcf_yield_difference_pp"] = str((Decimal(derived["fcf_yield_pct"])-Decimal(old)).quantize(Decimal(".001")))
            stage = "full_component_validation"
            points, reasons = components(cells=candidate_cells,payload=payload,annual=annual,cf=cf,
                snap=snap,filing=filing,shares=shares,market=market,cutoff=cutoff,states=states,row=row)
            missing = reasons
        except ShareFailure as exc:
            row["valuation_blocker"] = stage
            row["sec_status"] = exc.status.value
            if getattr(exc, "issue", None) is not None:
                row["share_issue"] = exc.issue.value
        except ProviderFailure as exc:
            row["valuation_blocker"] = stage
            row["sec_status"] = exc.status.value
        except (ValueError, KeyError, TypeError, ArithmeticError):
            row["valuation_blocker"] = stage
        complete_val = ("indicators" in row and row["indicators"]["fcf_yield_pct"] is not None
                        and row["indicators"]["price_to_sales"] is not None)
        # No prior scores or preliminary points are admissible as fresh full components.
        assessed = gate(valuation_ok=complete_val, financial_missing=missing, sic=sic,
                        component_scores=points, risk_states=states)
        row["automatic_gate"] = assessed
        row["comparison"] = (("compared_numeric_components" if points else "prior_research_score_no_new_full_score") if row["prior_full_score"] is not None
                              else "crosscheck_only" if row["prior_crosscheck_fcf_yield_pct"] is not None else None)
    return dict(schema="us-forward-valuation-staging-v2", selection=selection["selection_version"],
                target_session=target, lane="v2_staging_only", decision_weight=0, orders=0,
                price_source=SOURCE, ratio_reported_only=True, prior_crosscheck_is_not_input=True,
                http_counts={"raw":rc,"split":sc,"adjusted":ac}, market_seconds=round(rt+st+at,2),
                counts=dict(Counter(row["automatic_gate"]["status"] for row in results)),
                indicators_count=sum("indicators" in r for r in results),
                fcf_yield_count=sum(r.get("indicators",{}).get("fcf_yield_pct") is not None for r in results),
                flagged_count=sum(bool(r["automatic_gate"]["flagged"]) for r in results), rows=results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    opts = parser.parse_args()
    report = run()
    # Only this fixed local artifact may be written; never overwrite inputs.
    if opts.out.resolve().parent != Path.cwd().resolve() or opts.out.name != "valuation-v2-receipt.json":
        parser.error("output must be ./valuation-v2-receipt.json")
    opts.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(f"A-v2 {len(report['rows'])} sembol; seans {report['target_session']}; "
          f"gösterge {report['indicators_count']}; SNAG {report['fcf_yield_count']}; {report['counts']}")
    # An all-empty receipt is valuable failure evidence, not a green job.
    if report["indicators_count"] == 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
