"""Contemporaneous annual SEC margins. No market feed, valuation or order path."""
from collections import Counter
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import os
from pathlib import Path
from time import monotonic

from equity_research.companyfacts import companyfacts_url, SecCompanyFacts
from scripts import annual_input_map as annual
from scripts.atlas_routing import routes
from equity_research.fields import SPECS
from equity_research.providers import ProviderFailure
from scripts.atlas_pilot import PILOT
from scripts.atlas_scale import manifest
from scripts.rotating_preliminary_v3 import SecBudget, frozen_members
from scripts.score_ledger import canonical, digest
from scripts.sp_shariah_screen import registry

METRICS = {
    "Yazılım": ("operating","fcf"), "Yarı iletken": ("operating","capex"),
    "Sağlık": ("net","ocf"), "Tüketim": ("net","fcf"),
    "Sanayi": ("operating","ocf","capex"), "Enerji": ("ocf","capex","fcf"),
    "İletişim": ("net","fcf","capex"),
}
FAMILIES = {
    "prepackaged_software_v1": ("operating","fcf"),
    "digital_services_v1": ("operating","capex"),
    "semiconductors_v1": ("operating","capex"),
    "healthcare_devices_v1": ("net","ocf"),
    "pharmaceuticals_biotech_v1": ("net","ocf"),
    "hardware_networks_v1": ("operating","ocf"),
    "electronic_computers_v1": ("operating","capex"),
    "industrial_instruments_v1": ("operating","ocf","capex"),
    "industrial_manufacturing_v1": ("ocf","fcf","capex"),
    "transport_v1": ("operating","fcf"),
    "consumer_products_v1": ("net","ocf"),
    "retail_and_distribution_v1": ("net","fcf"),
    "restaurants_v1": ("operating","capex"),
    "oil_gas_refining_v1": ("ocf","capex","fcf"),
    "materials_mining_v1": ("net","fcf","capex"),
    "regulated_utilities_v1": ("operating","ocf","capex"),
    "telecommunications_v1": ("net","fcf","capex"),
}
PLANS = {**METRICS, **FAMILIES}
NUMERATOR = {"operating":("operating_income",), "net":("net_income",),
             "fcf":("operating_cash_flow","capital_expenditure"),
             "ocf":("operating_cash_flow",), "capex":("capital_expenditure",)}
BAD = (ValueError, TypeError, AttributeError, KeyError, IndexError, ArithmeticError,
       OSError, ProviderFailure, RecursionError)
SOURCE_ERRORS = {"sec_unavailable","sec_budget","sec_invalid","sec_missing_agent",
                 "sec_rate_limited","sec_access_denied"}


def stages(members):
    by_symbol = {s:c for c,s in members.items()}
    core = [(s,by_symbol[s],k) for s,k in PILOT.items()]
    if len(core)!=25 or len(set(by_symbol.values()))!=len(members):
        raise ValueError("pilot identity")
    try:
        extension = [(s,c,k) for s,(c,k,_) in manifest().items() if s not in PILOT]
        if len(extension)!=75 or any(by_symbol.get(s)!=c or k not in METRICS for s,c,k in extension):
            raise ValueError("extension identity")
    except BAD:
        extension = []
    return core, extension


def expansion(members, earlier, now):
    if len(earlier)!=100:
        return []
    used = {x[1] for x in earlier}
    try:
        by_symbol = routes(members,now)
        return [(s,c,by_symbol[s]["family"]) for c,s in sorted(members.items())
                if c not in used and not by_symbol[s]["hold"]
                and by_symbol[s]["family"] in FAMILIES]
    except BAD:
        return []


def annual_evidence(facts,payload,now):
    # A 10-Q may contain a 12-month value. Verify the selected accession
    # and amount against a non-segmented annual filing before computing.
    verified={}
    for key,f in facts.items():
        if key not in annual.MAP or not f["period_start"]:
            continue
        try:
            tag=f["accounting_definition"].removeprefix("us-gaap:")
            if tag not in annual.MAP[key]:
                continue
            chosen=annual.exact_annual(payload,tag,f["period_start"],f["period_end"],now)
            if chosen and chosen[2:]==(f["filed_on"],f["filing_accession"],f["value"]):
                verified[key]=f
        except BAD:
            continue
    return verified


def ratio(facts, name, cik, now):
    fields = ("revenue", *NUMERATOR[name])
    if not all(k in facts for k in fields):
        return None
    items = [facts[k] for k in fields]
    for k,f in zip(fields,items):
        if (f["currency"] != "USD" or f["issuer_id"] != cik
            or f["accounting_definition"] not in {"us-gaap:"+tag for tag in annual.MAP[k]}
            or not f["value"].is_finite() or not f["period_start"]
            or not 350 <= (f["period_end"]-f["period_start"]).days <= 380
            or not f["period_end"] <= f["filed_on"] < now.date()
            or not 0 <= (now.date()-f["period_end"]).days <= 460
            or (k=="capital_expenditure" and f["value"] < 0)):
            return None
    if len({(f["period_start"],f["period_end"],f["filing_accession"],f["filed_on"])
            for f in items}) != 1 or items[0]["value"] <= 0:
        return None
    numerator = items[1]["value"]
    if name == "fcf":
        numerator -= items[2]["value"]
    value = (numerator*Decimal(100)/items[0]["value"]).quantize(Decimal("0.001"))
    return float(value) if value.is_finite() else None


def blank(entry,status):
    s,c,k=entry
    return dict(symbol=s,issuer_id=c,profile=k,status=status,decision_eligible=False,
                percent={name:None for name in PLANS[k]},alternate_percent={},alternates={},
                source=companyfacts_url(c))


def analyze(entry,response,now):
    symbol,cik,profile=entry
    if not timedelta(0) <= now-response.retrieved_at <= timedelta(minutes=10):
        raise ValueError("retrieval cutoff")
    company,_,_,_=annual.mapped_inputs(response,cik,symbol,response.retrieved_at)
    result=blank(entry,"missing")
    result.update(retrieved_at=response.retrieved_at.isoformat(),source_sha256=response.sha256)
    if not company:
        return result
    facts={item["query"]["field"]:item["fact"] for item in company["fields"]}
    _,payload=SecCompanyFacts._parse(response,cik)
    facts=annual_evidence(facts,payload,response.retrieved_at)
    for key in PLANS[profile]:
        value=ratio(facts,key,cik,response.retrieved_at)
        if value is None:
            continue
        alternative={field:facts[field]["accounting_definition"]
                     for field in ("revenue",*NUMERATOR[key])
                     if facts[field]["accounting_definition"]!=SPECS[field].accounting_definition}
        if alternative:
            result["alternates"].update(alternative)
            result["alternate_percent"][key]=value
        else:
            result["percent"][key]=value
    present=sum(x is not None for x in result["percent"].values())
    if not present and not result["alternate_percent"]:
        return result
    if present:
        result["status"]="complete" if present==len(PLANS[profile]) else "partial"
    base=facts["revenue"]
    result.update(period_start=str(base["period_start"]),period_end=str(base["period_end"]),
                  accession=base["filing_accession"],filed=str(base["filed_on"]))
    return result


def collect(entries,reader,clock):
    rows=[]
    for entry in entries:
        try:
            resp,error=reader.get(companyfacts_url(entry[1]))
            if error or resp is None:
                row=blank(entry,error if error in SOURCE_ERRORS else "sec_invalid")
            else:
                row=analyze(entry,resp,clock())
        except BAD:
            row=blank(entry,"invalid")
        rows.append(row)
    return rows


def clock():
    return datetime.now(timezone.utc)


def main():
    if (os.getenv("GITHUB_REPOSITORY")!="fatalvayn-dot/us-equity-research"
        or os.getenv("GITHUB_REF")!="refs/heads/main"
        or os.getenv("GITHUB_EVENT_NAME") not in {"push","schedule","workflow_dispatch"}):
        return 1
    start=clock()
    members=frozen_members(start)
    core,extra=stages(members)
    matched=expansion(members,core+extra,start)
    excluded=registry()
    reader=SecBudget(os.getenv("SEC_USER_AGENT"),monotonic()+900)
    out=Path(os.environ["RUNNER_TEMP"])/"atlas-sec"
    out.mkdir(mode=0o700,exist_ok=False)
    usable=0
    for label,entries in (("pilot",core),("extension",extra),("matched",matched)):
        if not entries:
            print("Ek liste doğrulanamadı.")
            continue
        rows=collect([x for x in entries if x[1] not in excluded],reader,clock)
        rows.extend(blank(x,"excluded") for x in entries if x[1] in excluded)
        counts=Counter(r["status"] for r in rows)
        usable+=counts["complete"]+counts["partial"]
        record=dict(schema="atlas-sec-ratios-v2",scope=label,started_at=start.isoformat(),
                    observed_at=clock().isoformat(),count=len(rows),counts=dict(counts),
                    alternate_count=sum(bool(r["alternate_percent"]) for r in rows),
                    requested_total=reader.count,unit="percent",currency="USD",
                    annual_fields={k:SPECS[k].accounting_definition for k in
                                   sorted({"revenue"}|{k for v in NUMERATOR.values() for k in v})},
                    rows=rows)
        record["digest"]=digest(record)
        target=out/(label+".json")
        with target.open("x",encoding="utf-8") as f:
            f.write(canonical(record)+"\n")
        if target.read_text(encoding="utf-8")!=canonical(record)+"\n":
            raise ValueError("readback")
        print(canonical(dict(scope=label,count=len(rows),counts=dict(counts),requests=reader.count)))
    return 0 if usable and extra and matched and not reader.stop else 1


if __name__=="__main__":
    raise SystemExit(main())
