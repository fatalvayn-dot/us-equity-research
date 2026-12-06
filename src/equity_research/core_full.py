"""Opt-in research-only core score, explicitly not an unsupported sector model."""
from datetime import date, timedelta
import re

from .sector_policy import definite_primary_activity_exclusion, excluded_banking_or_insurance
from .transport import strict_json

POLICY = "common-core-full-research-v1"
SCORE_TYPE = "core_full"
PROFIT_BANDS = ((".25", 15), (".15", 10), (".08", 5), ("0", 2))
RISK_FLAG = "no_sector_model"
# No financial/real-estate/fund/holding classification by generic ratios.
# Reject an unidentified or special-purpose category rather than guessing.
RISK_LOOKBACK = timedelta(days=365)
CRITICAL_ITEMS = frozenset({"1.03", "4.01", "4.02"})


def scope_candidate(snapshot, symbol):
    sic = snapshot.sic_label
    return (snapshot.entity_type_label == "operating" and symbol in snapshot.tickers
            and isinstance(sic, str) and re.fullmatch(r"[0-9]{4}", sic) is not None
            and 100 <= int(sic) < 9000 and not sic.startswith("6")
            and not excluded_banking_or_insurance(sic)
            and not definite_primary_activity_exclusion(sic))


def filing_risk_blocker(metadata, *, as_of):
    """A verified complete SEC recent-index screen, not qualitative clearance."""
    filings = strict_json(metadata.body)["filings"]
    recent = filings["recent"]
    items = recent.get("items")
    if not isinstance(items, list) or len(items) != len(recent["form"]):
        return "core_qualitative_screen_evidence_unavailable"
    if any(not isinstance(item, str) for item in items):
        return "core_qualitative_screen_evidence_unavailable"
    cutoff = as_of.date() - RISK_LOOKBACK
    listings = [(form, date.fromisoformat(filed), codes)
                for form, filed, codes in zip(recent["form"], recent["filingDate"], items, strict=True)]
    # A current metadata payload with less than a year of recent filings and
    # older files not fetched is not enough evidence to clear the risk gate.
    dates = [filed for _, filed, _ in listings if filed <= as_of.date()]
    if not dates or (min(dates) > cutoff and filings["files"]):
        return "core_qualitative_screen_evidence_unavailable"
    for form, filed, codes in listings:
        if not cutoff <= filed <= as_of.date():
            continue
        if form in {"8-K", "8-K/A"}:
            if not codes.strip():
                return "core_qualitative_screen_evidence_unavailable"
            if CRITICAL_ITEMS & {item.strip() for item in codes.split(",")}:
                return "core_critical_filing_risk"
        if form in {"NT 10-K", "NT 10-Q", "NT 20-F", "NT 40-F"}:
            # The index's reportDate for NT can be the notice date, not the
            # delayed period. A later periodic filing is not automatic
            # clearance of the disclosed reason for the delay.
            return "core_late_filing_notice_requires_review"
    return None
