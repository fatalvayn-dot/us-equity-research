"""Strict point-in-time, issuer-level annual facts for research staging only."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
import re

from .companyfacts import SecCompanyFacts, companyfacts_url
from .fields import SPECS
from .preliminary import preliminary_score
from .staged_sec_review import FIELDS, review_tags
from .submissions import submissions_url
from .transport import strict_json

ANNUAL = frozenset({"10-K", "10-K/A"})
ANCHORS = ANNUAL | {"20-F", "40-F", "10-KT", "10-KT/A"}
# Issuer-scoped: the exact filing's audited cash-flow statement labels this
# standard taxonomy fact as purchases of property and equipment.
REVIEWED_OTHER_PPE = {
    "0000059478": ("0000059478-26-000013",
        "https://www.sec.gov/Archives/edgar/data/59478/000005947826000013/lly-20251231.htm"),
}

# Sources are audited 10-K fiscal-calendar disclosures, not inferred from the
# mere proximity of a date to month-end or from CompanyFacts duration alone.
WEEK_BASED_CALENDARS = {
    "0000006281": (date(2026, 11, 24), "https://www.sec.gov/Archives/edgar/data/6281/000000628126000089/adi-20261031.htm"),
    "0000021535": (date(2026, 2, 17), "https://www.sec.gov/Archives/edgar/data/21535/000143774926004339/cohu20251227_10k.htm"),
    "0000202058": (date(2026, 2, 12), "https://www.sec.gov/Archives/edgar/data/202058/000020205826000015/hrs-20260102.htm"),
    "0000320193": (date(2026, 11, 3), "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm"),
}
WEEK_BASED_END_TOLERANCE = 7

SCOPE_SOURCE = "https://www.sec.gov/search-filings/edgar-application-programming-interfaces"
# Entire-entity non-custom facts is the SEC CompanyFacts publication contract.
# An explicit nonempty context marker always takes precedence over that contract.
DIMENSIONS = ("segment", "segments", "dimension", "dimensions", "scenario", "member", "members", "axis")


@dataclass(frozen=True)
class AnnualAnchor:
    filing_form: str
    report_end: date
    accepted: dict
    previous_end: date | None
    week_calendar_source: str | None = None


def _day(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError("date format")
    return date.fromisoformat(s)


def annual_anchor(response, cik, as_of):
    if response.url != submissions_url(cik) or response.retrieved_at > as_of:
        raise ValueError("unverified SEC submissions source")
    p = strict_json(response.body)
    identity = p.get("cik")
    if not ((type(identity) is int and identity == int(cik))
            or (type(identity) is str and identity in (cik, str(int(cik))))):
        raise ValueError("submissions issuer mismatch")
    filings = p["filings"]["recent"]
    cols = [filings[k] for k in ("form", "filingDate", "reportDate", "accessionNumber")]
    if len({len(c) for c in cols}) != 1:
        raise ValueError("submissions columns differ")
    records = {}
    for form, filed, end, acc in zip(*cols):
        if form not in ANCHORS or not end:
            continue
        filed, end = _day(filed), _day(end)
        if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", acc) or end > filed or acc in records:
            raise ValueError("ambiguous annual filing metadata")
        if filed < as_of.date():  # mirror existing conservative next-day timing gate
            records[acc] = (form, filed, end)
    if not records:
        return None
    end = max(r[2] for r in records.values())
    forms = {r[0] for r in records.values() if r[2] == end}
    anchor_form = "10-K" if "10-K" in forms else sorted(forms)[0]
    disclosed = WEEK_BASED_CALENDARS.get(cik)
    calendar = disclosed[1] if disclosed is not None and disclosed[0] < as_of.date() else None
    previous_end = max((r[2] for r in records.values() if r[2] < end
                        and (calendar is None or (end-r[2]).days > WEEK_BASED_END_TOLERANCE)), default=None)
    return AnnualAnchor(anchor_form, end, records, previous_end, calendar)


def inspect_tag(taxonomy, tag, *, anchor, target, as_of, instant=False):
    """Return one exact uncontested value or stable, auditable rejection reasons."""
    concept = taxonomy.get(tag)
    units = concept.get("units") if isinstance(concept, dict) else None
    if not isinstance(units, dict) or not units:
        return None, {"tag_not_present": 1}
    rejects, accepted = Counter(), []
    for unit, entries in units.items():
        if not isinstance(entries, list):
            rejects["invalid_unit_records"] += 1
            continue
        for row in entries:
            if not isinstance(row, dict):
                rejects["invalid_fact_record"] += 1
                continue
            try:
                end, filed = _day(row.get("end")), _day(row.get("filed"))
                start = _day(row["start"]) if "start" in row else None
            except ValueError:
                rejects["unreadable_dates"] += 1
                continue
            # Report useful rejection reasons at the actual annual end before suppressing unrelated periods.
            offset = (end - target).days
            tolerance = WEEK_BASED_END_TOLERANCE if anchor.week_calendar_source else 0
            if abs(offset) > tolerance:
                rejects["end_not_latest_completed_fiscal_year"] += 1
                continue
            if any(row.get(k) for k in DIMENSIONS):
                rejects["segment_or_dimensions"] += 1
                continue
            if unit != "USD":
                rejects[f"not_usd:{unit}"] += 1
                continue
            if instant:
                if start is not None:
                    rejects["expected_balance_sheet_instant"] += 1
                    continue
            else:
                if start is None:
                    rejects["missing_duration"] += 1
                    continue
                days = (end - start).days + 1
                if not 350 <= days <= 380:
                    rejects[f"duration_days:{days}"] += 1
                    continue
            form, acc, raw_val = row.get("form"), row.get("accn"), row.get("val")
            if form not in ANNUAL:
                rejects[f"not_10k_or_10ka:{form}"] += 1
                continue
            if filed >= as_of.date():
                rejects["not_yet_available"] += 1
                continue
            official = anchor.accepted.get(acc)
            if (official is None or official[:2] != (form, filed)
                    or official[2] not in (target, anchor.report_end) or official[2] < target):
                rejects["not_verified_matching_annual_accession"] += 1
                continue
            if type(raw_val) not in (int, Decimal) or not Decimal(raw_val).is_finite():
                rejects["not_numeric"] += 1
                continue
            accepted.append((start, end, Decimal(raw_val), filed, acc, form))
    if not accepted:
        return None, dict(rejects)
    if len({r[:3] for r in accepted}) != 1:
        rejects["conflicting_annual_values_or_starts"] += len(accepted)
        return None, dict(rejects)
    start, end, value, filed, acc, form = max(accepted, key=lambda r: (r[3], r[5] == "10-K/A", r[4]))
    calendar_basis = ({"period_end_anchor": target, "period_end_offset_days": (end-target).days,
                       "fiscal_calendar_source": anchor.week_calendar_source}
                      if end != target else {})
    return {"period_start": start, "period_end": end, "currency": "USD", "value": value,
            "accounting_definition": f"us-gaap:{tag}", "filing_accession": acc, "filed_on": filed,
            "form": form, "duration_days": (end-start).days+1 if start else None,
            "consolidation_scope": "SEC_companyfacts_entire_filing_entity", "scope_basis": SCOPE_SOURCE, **calendar_basis}, dict(rejects)


def annual_tags(field, cik):
    tags = (SPECS[field].tag,)
    if field == "revenue":
        # Whole-entity but not equivalent to the canonical ex-tax definition.
        tags += (SPECS["revenue_total"].tag, *review_tags("revenue_total", cik))
    elif field == "capital_expenditure":
        # This broader basis is already declared explicitly in full-score v3.
        tags += (SPECS["productive_asset_cash_payments"].tag,)
        if cik in REVIEWED_OTHER_PPE:
            tags += ("PaymentsToAcquireOtherPropertyPlantAndEquipment",)
    return tuple(dict.fromkeys(tags))


def replay_annual(facts_response, submission_response, cik, symbol, as_of):
    """Stage financial-only scores with exact annual contexts; never merge live input."""
    if facts_response.url != companyfacts_url(cik) or facts_response.retrieved_at > as_of:
        raise ValueError("unverified SEC facts source")
    _, payload = SecCompanyFacts._parse(facts_response, cik)
    anchor = annual_anchor(submission_response, cik, as_of)
    source = dict(facts_sha256=facts_response.sha256, submissions_sha256=submission_response.sha256,
                  facts_url=facts_response.url, submissions_url=submission_response.url)
    if anchor is None:
        return dict(state="annual_filing_anchor_missing", **source)
    if anchor.filing_form not in ANNUAL:
        return dict(state=f"latest_form_not_10k_or_10ka:{anchor.filing_form}", year_end=anchor.report_end, **source)
    if (as_of.date()-anchor.report_end).days > 460:
        return dict(state="last_available_annual_filing_stale", year_end=anchor.report_end, **source)
    taxonomy = payload["facts"].get("us-gaap")
    if not isinstance(taxonomy, dict):
        return dict(state="us_gaap_missing", year_end=anchor.report_end, **source)
    evidence, diagnosis = {}, {}
    for field in FIELDS:
        if field == "revenue_total":
            continue
        spec = SPECS[field]
        tags = annual_tags(field, cik)
        diagnosis[field] = {}
        for tag in tags:
            found, reasons = inspect_tag(taxonomy, tag, anchor=anchor, target=anchor.report_end,
                                         as_of=as_of, instant=spec.instant)
            if found is not None and tag == "PaymentsToAcquireOtherPropertyPlantAndEquipment":
                reviewed_acc, review_url = REVIEWED_OTHER_PPE[cik]
                if found["filing_accession"] != reviewed_acc:
                    found = None
                    reasons["cashflow_line_definition_scope_not_reviewed_in_this_filing"] = 1
                else:
                    found["semantic_review_source"] = review_url
            diagnosis[field][tag] = {"verified": found is not None, "rejections": reasons}
            if found is not None:
                evidence[field] = dict(found, issuer_id=cik, explicitly_modeled_alternate=(tag != spec.tag))
                break
            if "conflicting_annual_values_or_starts" in reasons:
                break
    revenue = evidence.get("revenue")
    previous_end = anchor.previous_end
    peer = None
    if revenue is not None and previous_end is not None:
        tag = revenue["accounting_definition"].split(":", 1)[1]
        previous, reasons = inspect_tag(taxonomy, tag, anchor=anchor, target=previous_end, as_of=as_of)
        diagnosis["prior_revenue"] = {tag: {"verified": previous is not None, "rejections": reasons}}
        if previous is not None and revenue["period_start"] - previous["period_end"] == timedelta(days=1):
            if revenue["value"] > 0 and previous["value"] > 0:
                previous = dict(previous, issuer_id=cik)
                peer = {"symbol": symbol, "status": "review_required", "calculations": [{
                    "field": "revenue", "inputs": [revenue, previous],
                    "value": revenue["value"] / previous["value"] - Decimal(1)}]}
            else:
                diagnosis["prior_revenue"][tag]["growth_block"] = "nonpositive_revenue"
        elif previous is not None:
            diagnosis["prior_revenue"][tag]["growth_block"] = "prior_period_not_adjacent"
    cash_inputs = [evidence[f] for f in ("operating_cash_flow", "capital_expenditure", "revenue") if f in evidence]
    mismatched_cash = (len(cash_inputs) == 3
                       and len({(f["period_start"], f["period_end"]) for f in cash_inputs}) != 1)
    if mismatched_cash:
        diagnosis["cash_flow_period"] = {"verified": False, "reason": "nonmatching_annual_cash_flow_periods"}
    company = dict(symbol=symbol, issuer_id=cik, scope_status="research_candidate",
                   fields=[dict(query={"field": f}, state="collected", fact=v) for f, v in evidence.items()],
                   financial_assessment={"unresolved_checks": ["full_financial_risk_review_not_run"]})
    sc = preliminary_score(company, peer, None)
    alternates = {f: v["accounting_definition"] for f, v in evidence.items() if v["explicitly_modeled_alternate"]}
    return dict(state="staged_research_only", year_end=anchor.report_end, prior_year_end=previous_end,
                facts=evidence, alternate_accounting_definitions=alternates, diagnosis=diagnosis, score=sc["total_score"], confidence=sc["confidence"],
                components=sc["observed_component_count"], components_observed=sorted(sc["used_weights"]),
                missing_fields=sc["missing_fields"], approved_for_live=False, investment_approved=False,
                **{k: sc[k] for k in ("company_stage", "component_status", "revenue_stage_evidence") if k in sc},
                **source)
