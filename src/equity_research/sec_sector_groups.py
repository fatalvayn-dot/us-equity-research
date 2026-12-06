"""Auditable SEC SIC-based research sectors; not GICS or an investment screen."""

from collections import Counter
from decimal import Decimal
import re

SEC_REFERENCE = "https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list"
MAP_VERSION = "sec-sic-research-groups-v1"

# Specific industry exceptions precede broad SIC two-digit family rules.
EXACT = {
    "2833": "health_care", "2834": "health_care", "2835": "health_care", "2836": "health_care",
    "2840": "consumer_staples", "2844": "consumer_staples",
    "3559": "industrials", "3570": "information_technology", "3571": "information_technology", "3572": "information_technology",
    "3575": "information_technology", "3576": "information_technology", "3577": "information_technology",
    "3578": "information_technology", "3579": "information_technology",
    "3661": "information_technology", "3663": "information_technology", "3669": "information_technology",
    "3674": "information_technology", "3678": "information_technology", "3679": "information_technology",
    "3670": "information_technology", "3721": "industrials", "3724": "industrials",
    "3728": "industrials", "3730": "industrials", "3812": "industrials", "3826": "health_care", "3830": "health_care",
    "3841": "health_care", "3842": "health_care", "3843": "health_care", "3844": "health_care",
    "3845": "health_care", "3851": "health_care",
    "4922": "energy", "4953": "industrials", "4955": "industrials",
    "5045": "information_technology", "5047": "health_care", "5065": "information_technology",
    "5122": "health_care", "5912": "health_care", "6510": "real_estate", "6798": "real_estate",
}
FAMILIES = {
    "consumer_staples": {"01", "02", "07", "09", "20", "21", "51", "54"},
    "materials": {"08", "10", "14", "24", "26", "28", "30", "32", "33", "34"},
    "energy": {"12", "13", "29"},
    "industrials": {"15", "16", "17", "35", "36", "38", "39", "40", "41", "42", "44", "45",
                    "46", "47", "50", "73", "76", "87"},
    "consumer_discretionary": {"22", "23", "25", "27", "31", "37", "52", "53", "55", "56", "57",
                              "58", "59", "70", "72", "75", "78", "79", "82"},
    "communication_services": {"48"},
    "utilities": {"49"},
    "financials": {"60", "61", "62", "63", "64", "67"},
    "real_estate": {"65"},
    "health_care": {"80"},
    "information_technology": set(),
}
# Only map narrow industries to a tracked theme if the official SIC description
# itself supports the label. An unmatched issuer is reviewed-no-match; it is not
# proof the issuer has no other exposures.
SIC_THEMES = {
    "1040": ("precious_metals_mining",),
    "1311": ("oil_gas_production",),
    "1381": ("oil_gas_drilling",),
    "2086": ("packaged_soft_drinks",),
    "2834": ("pharmaceutical_preparations",),
    "2835": ("in_vitro_and_in_vivo_diagnostics",),
    "2836": ("biologic_products",),
    "2870": ("agricultural_chemicals",),
    "3571": ("electronic_computers",),
    "3572": ("data_storage_devices",),
    "3576": ("computer_communications_equipment",),
    "3661": ("telephone_communications_equipment",),
    "3674": ("semiconductors",),
    "3678": ("electronic_connectors",),
    "3823": ("industrial_measurement_control",),
    "3841": ("surgical_medical_instruments",),
    "3845": ("electromedical_apparatus",),
    "4813": ("telecommunications",),
    "4832": ("radio_broadcasting",),
    "4833": ("television_broadcasting",),
    "4911": ("electric_power_utilities",),
    "4941": ("water_utilities",),
    "5912": ("retail_pharmacies",),
    "6512": ("nonresidential_real_estate_operation",),
    "6798": ("real_estate_investment_trusts",),
    "7372": ("packaged_software",),
    "8071": ("medical_laboratories",),
}


def sector_group(sic):
    if not isinstance(sic, str) or not re.fullmatch(r"[0-9]{4}", sic) or sic == "0000":
        raise ValueError("missing or malformed SEC SIC")
    if sic in EXACT:
        return EXACT[sic]
    if sic[:3] == "737":
        return "information_technology"
    return next((name for name, prefixes in FAMILIES.items() if sic[:2] in prefixes),
                "other_sec_classified")


def ranked_for_concentration(rows):
    """As in the published cohort ranking, do not rank list-only observations."""
    return sorted((row for row in rows if row.get("confidence") != "very_low"
                   and row.get("ranking_eligible") is not False),
                  key=lambda row: (Decimal(str(row["score"])), row["symbol"]), reverse=True)


def exposure(rows, classified):
    sector, subsector, themes, status = Counter(), Counter(), Counter(), Counter()
    for row in rows:
        entry = classified.get(row["issuer_id"])
        if not entry:
            sector["unclassified"] += 1
            subsector["unclassified"] += 1
            status["unreviewed"] += 1
            continue
        sector[entry["sector"]] += 1
        subsector[entry["sec_sic"] + " " + entry["sec_sic_description"]] += 1
        themes.update(entry["themes"] or [])
        status[entry["theme_status"]] += 1
    return {"n": len(rows), "sector_counts": dict(sorted(sector.items())),
            "subsector_counts": dict(sorted(subsector.items())), "theme_counts": dict(sorted(themes.items())),
            "theme_status": dict(sorted(status.items()))}


def concentration(rows, classified, reviewed_queue=()):
    ranked = ranked_for_concentration(rows)
    by_symbol = {r["symbol"]: r for r in rows}
    return {
        "rankable_denominator": len(ranked),
        "top_20_by_score": exposure(ranked[:20], classified),
        "top_30_pct_by_score": exposure(ranked[:(len(ranked) * 3 + 9) // 10], classified),
        "all_scored_including_watch_only": exposure(rows, classified),
        "separately_reviewed_first_20_work_queue": exposure(
            [by_symbol[s] for s in reviewed_queue if s in by_symbol], classified),
    }
