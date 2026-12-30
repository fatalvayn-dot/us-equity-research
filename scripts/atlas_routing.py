"""Dated SEC industry evidence for routing only. Never authorize a deep score."""
import gzip
from hashlib import sha256
from pathlib import Path

from equity_research.sec_sector_groups import MAP_VERSION, sector_group
from equity_research.sector_model_registry import for_sic
from equity_research.sector_policy import definite_primary_activity_exclusion, excluded_banking_or_insurance
from equity_research.submissions import submissions_url
from scripts.rotating_preliminary_v3 import V1_SCORE_SHA
from scripts.score_ledger import HEX, loads, stamp, day

ARCHIVE = Path("data/analyst/us-forward-classifications.json.gz")
PIN = "e731c624579adb9f6dc0884a142d529f900556d7a1d609cd12ce4f9d5c93f70a"
# Operating divisions stated by the issuer. Do not exclude all beverage companies.
ACTIVITY = {("0000016918", "STZ"):
    "https://www.sec.gov/Archives/edgar/data/16918/000001691826000039/stzex991_83120268kearnings.htm"}
INDUSTRIES = {
    "health_care":"Sağlık", "industrials":"Sanayi", "information_technology":"Teknoloji",
    "consumer_discretionary":"İsteğe bağlı tüketim", "consumer_staples":"Temel tüketim",
    "materials":"Malzeme", "energy":"Enerji", "communication_services":"İletişim",
    "utilities":"Altyapı hizmetleri", "financials":"Finans", "real_estate":"Gayrimenkul",
}
# Exact model family => annual fields to inspect. No fallback across unrelated SICs.
CHECKS = {
    "prepackaged_software_v1": ("revenue","operating_income","operating_cash_flow","capital_expenditure"),
    "digital_services_v1": ("revenue","operating_income","capital_expenditure"),
    "semiconductors_v1": ("revenue","net_income","capital_expenditure"),
    "healthcare_devices_v1": ("revenue","net_income","operating_cash_flow"),
    "pharmaceuticals_biotech_v1": ("operating_cash_flow","net_income"),
    "hardware_networks_v1": ("revenue","operating_income","operating_cash_flow"),
    "electronic_computers_v1": ("revenue","operating_income","capital_expenditure"),
    "industrial_instruments_v1": ("operating_income","operating_cash_flow","capital_expenditure"),
    "industrial_manufacturing_v1": ("operating_cash_flow","capital_expenditure","revenue"),
    "transport_v1": ("operating_cash_flow","capital_expenditure","operating_income"),
    "consumer_products_v1": ("net_income","operating_cash_flow","revenue"),
    "retail_and_distribution_v1": ("net_income","operating_cash_flow","capital_expenditure","revenue"),
    "restaurants_v1": ("revenue","operating_income","capital_expenditure"),
    "oil_gas_refining_v1": ("operating_cash_flow","capital_expenditure","revenue"),
    "materials_mining_v1": ("operating_cash_flow","capital_expenditure","net_income"),
    "regulated_utilities_v1": ("operating_cash_flow","capital_expenditure","operating_income"),
    "telecommunications_v1": ("net_income","operating_cash_flow","capital_expenditure"),
}


def routes(members, now):
    raw = ARCHIVE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("classification archive changed")
    doc = loads(gzip.decompress(raw))
    if (doc["schema"]!="us-forward-classifications-v1" or doc["classification_version"]!=MAP_VERSION
            or doc["score_input_sha256"]!=V1_SCORE_SHA or len(doc["records"])!=666):
        raise ValueError("universe binding")
    out = {}
    for r in doc["records"]:
        s,c,sic = r["symbol"],r["issuer_id"],r["sec_sic"]
        override = r["sector_assignment_basis"]=="reviewed_sec_business_filing_override"
        if (s in out or members.get(c)!=s or r["source_url"]!=submissions_url(c)
                or not HEX.fullmatch(r["source_sha256"]) or stamp(r["reviewed_at"])>now
                or day(r["effective_from"])>now.date()
                or (not override and (r["sector_assignment_basis"]!=MAP_VERSION
                                      or sector_group(sic)!=r["sector"]))):
            raise ValueError("classification evidence")
        reason = ("alcohol_activity" if (c,s) in ACTIVITY else
                  "financial_policy" if excluded_banking_or_insurance(sic)
                  or definite_primary_activity_exclusion(sic) else None)
        spec = None if override or reason else for_sic(sic)
        out[s] = dict(sic=sic, industry=INDUSTRIES[r["sector"]], effective=r["effective_from"],
                      override=override, family=spec.model_id if spec else None, hold=reason,
                      evidence=ACTIVITY.get((c,s),r["source_url"]))
    return out
