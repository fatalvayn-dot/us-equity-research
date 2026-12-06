"""Run round 16 against EDGAR only, reusing the pinned A-v2 numerical proof."""
import argparse
from collections import Counter
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace

from equity_research.companyfacts import SecCompanyFacts, companyfacts_url
from equity_research.cyclical_risk import applicable, historical_cyclical_risk
from equity_research.fields import SPECS
from equity_research.forward_sec_risk import (
    ANNUAL, CHECKS, HALT, PERIODIC, Filing, checked, classify, controls_evidence,
    dated_events, filed_record, filed_signals, key, quote,
)
from equity_research.sector_policy import definite_primary_activity_exclusion, excluded_banking_or_insurance
from equity_research.forward_valuation import annual_cells
from equity_research.providers import ProviderFailure
from equity_research.submissions import parse_submissions, submissions_url
from equity_research.transport import HttpTransport, RateLimiter, strict_json

INPUT = Path("docs/evidence/us-forward-a-numeric-proof-round16.json")
TARGET = date(2026, 12, 4)  # Pinned numerical session only.
RISK_AS_OF = date(2026, 12, 6) # SEC filing dates through Dec 5 inclusive.
OLD_SCORES = {"ALAB":77,"CRDO":77,"MU":87,"NBIX":79,"PLTR":77}
MANUAL = {
    "ALAB":{"cycle_peak"}, "CRDO":{"customer_concentration","cycle_peak"}, "MU":{"cycle_peak"},
    "NBIX":{"customer_concentration","material_acquisition"}, "PLTR":{"share_classes"},
    "ZM":{"share_classes"}, "REGN":{"share_classes"}, "FSLR":{"customer_concentration"},
    "MPWR":{"internal_controls"}, "NVDA":{"internal_controls","cycle_peak","late_filing"},
}


def history(source, cik):
    p = strict_json(source.body)
    issues = p["filings"]["recent"]
    keys = ("accessionNumber","form","filingDate","reportDate","primaryDocument","items")
    rows = []
    for values in zip(*(issues[k] for k in keys),strict=True):
        row = dict(zip(keys, values))
        d = date.fromisoformat(row["filingDate"])
        # With SEC date as the conservative bound, do not use same-day filings.
        if d < RISK_AS_OF:
            rows.append((d, row))
    start = RISK_AS_OF.replace(year=RISK_AS_OF.year-1)
    truncated = bool(p["filings"]["files"]) and (
        not rows or min(d for d,_ in rows)>start)
    return [(d,r) for d,r in rows if d>=start], not truncated


def notice_narrative(plain):
    # Exclude Part II instructions and Part IV signatures.
    match = re.search(r"\bPART\s+III\s*[-–:]?\s*NARRATIVE\b(.+?)\bPART\s+IV\b",plain,re.I)
    if not match:
        return None
    reason = re.sub(r"^\s*State below[^.]+\.\s*","",match.group(1),flags=re.I).strip()
    return reason if len(reason) >= 45 else None


def disclose_classes(rec, filing):
    # On an actual SEC cover, only DEI trading symbols and issuer share tags
    # taken together may affirm coverage of one/multiple economic classes.
    classes = set()
    seen = 0
    for f in filing.facts:
        a=f["attrs"]; name=a.get("name","").lower()
        if name != "dei:entitycommonstocksharesoutstanding" or not filing.namespaces.get("dei"):
            continue
        c=filing.contexts.get(a.get("contextref"),{})
        if not c:
            continue
        seen += 1
        classes.update(m for d,m in zip(c.get("dimensions",[]),c.get("members",[]))
                       if "classofstock" in d.lower() and m)
    if len(classes) >= 2:
        return checked("flagged",[dict(rec,locator="SEC DEI pay sınıfları",classes=sorted(classes))])
    if seen and re.search(r"\b(?:dual.class|multiple classes) (?:of (?:common )?stock|structure)\b",
                         filing.plain[:6000],re.I):
        return checked("flagged",[dict(rec,locator="SEC kapak/metin pay sınıfları")])
    # A single share tag on a cover is not proof that all economic classes were disclosed.
    return checked("unknown",reason="bağımsız pay sınıfı mutabakatı tamamlanmadı")



def check_company(row, json_client, html_client):
    cik,symbol=row["issuer_id"],row["symbol"]
    checks = {k:checked("unknown",reason="kanıt bulunamadı veya kontrol tamamlanmadı") for k in CHECKS}
    missing_docs = []
    src = submissions_url(cik)
    def metadata_check(name, matches, coverage, reason):
        checks[name] = checked("flagged" if matches else "clear" if coverage else "unknown",
            matches or [{"source":src,"locator":"filings.recent","as_of":str(RISK_AS_OF)}],reason)
    try:
        submission = json_client.get(src)
        snapshot = parse_submissions(submission,cik)
        if symbol not in snapshot.tickers:
            raise ValueError("symbol mismatch")
        rows,coverage = history(submission,cik)
    except (ProviderFailure,ValueError,KeyError,TypeError):
        return checks, ["sec_submissions"], src
    forms = [filed_record(cik,r) for _,r in rows if r["form"] in ("NT 10-K","NT 10-Q","NT 10-K/A","NT 10-Q/A")]
    notice_findings = []
    for rec in forms:
        try:
            doc = Filing(html_client.get(rec["source"]).body)
            reason = notice_narrative(doc.plain)
            if reason is None:
                raise ValueError("missing NT Part III narrative")
            rec["reason_context"]=" ".join(reason.split()[:20])
            rec["source_type"]="SEC NT / 12b-25 Part III"
            proof,_=controls_evidence(rec,reason)
            notice_findings.extend(proof)
        except (ProviderFailure,ValueError,TypeError,UnicodeError):
            rec["reason_context"]=None
            rec["reason_status"]="bildirim gerekçesi doğrulanamadı"
            missing_docs.append(rec["source"])
    metadata_check("late_filing",forms,coverage,"SEC 12 aylık geç bildirim ve Part III gerekçesi")
    events = [(filed_record(cik,r),set(re.split(r"[,;\s]+",r["items"].strip())))
              for _,r in rows if r["form"] in ("8-K","8-K/A")]
    event_coverage = coverage and all(tokens!={""} for _,tokens in events)
    halt_coverage = event_coverage
    legal = [dict(d,items=["1.03"],locator="SEC Form 8-K Item 1.03: Bankruptcy or Receivership")
             for d,tokens in events if "1.03" in tokens]
    sic = snapshot.sic_label
    sic_reason = definite_primary_activity_exclusion(sic) or (
        "bank_or_insurance_screen" if excluded_banking_or_insurance(sic) else None)
    if sic_reason:
        legal.append({"source":src,"locator":"SEC SIC","sic":sic,"basis":sic_reason})
    metadata_check("hard_exclusion_suspicion",legal,event_coverage and bool(sic and re.fullmatch(r"[0-9]{4}",sic)),
                   "kesin eleme şüphesi: SIC ve SEC 8-K 1.03; katılım teyidi değildir")
    audit = [dict(d,items=sorted(tokens&{"4.01","4.02"})) for d,tokens in events if tokens&{"4.01","4.02"}]
    metadata_check("auditor_or_restatement",audit,event_coverage,"SEC 8-K 4.01 / 4.02")
    acquisitions = [d for d,tokens in events if "2.01" in tokens]
    alerts = [dict(d,items=sorted(tokens&{"3.01"})) for d,tokens in events if tokens&{"3.01"}]
    # 8-K 2.01 alone is acquisition OR disposition. Read it before classifying.
    for rec in acquisitions:
        try:
            doc = Filing(html_client.get(rec["source"]).body)
            completions = [(m,day) for m,day in dated_events(doc.plain,RISK_AS_OF)
                           if abs((date.fromisoformat(rec["filed_on"])-day).days)<=15]
            for match, day in completions[:1]:
                proof=dict(rec,items=["2.01"],event_on=str(day),context=quote(match))
                checks["material_acquisition"]["evidence"].append(proof)
            if not completions:
                # A disposition label or boilerplate heading is not positive
                # acquisition evidence or complete scope clearance.
                event_coverage = False
        except (ProviderFailure,ValueError):
            missing_docs.append(rec["source"])
            event_coverage = False
    # Item 3.01 signals a potential listing problem, not proof of a halt.
    if alerts:
        for rec in alerts:
            try:
                doc = Filing(html_client.get(rec["source"]).body)
                m = HALT.search(doc.plain)
                # A definite future exchange suspension in a 3.01 notice is also material.
                m = m or re.search(r"\b(?:trading|listing)\b.{0,95}\b(?:will be|has been) suspended\b",doc.plain,re.I)
                if m:
                    checks["trading_halt"]["evidence"].append(dict(rec,context=quote(m)))
                elif not re.search(r"\b(?:deficiency|minimum bid price|listing requirement|delist)\b",doc.plain,re.I):
                    halt_coverage=False
            except (ValueError,ProviderFailure):
                missing_docs.append(rec["source"])
                halt_coverage=False

    periodic = {}
    for d,r in sorted(rows,key=lambda x:(x[0],x[1]["accessionNumber"])):
        if r["form"] in PERIODIC:
            periodic[r["form"].split("/")[0],r["reportDate"]] = filed_record(cik,r)
    statements = sorted(periodic.values(),key=lambda r:r["period_end"],reverse=True)
    documents=[]
    for rec in statements:
        try:
            doc = Filing(html_client.get(rec["source"]).body)
            if not doc.contexts or len(doc.plain)<1000:
                raise ValueError("incomplete annual/quarter inline document")
            signals, clear = filed_signals(cik,rec,doc)
            documents.append((rec,doc,clear))
            for k,v in signals.items():
                if k != "internal_controls":
                    checks[k]["evidence"].extend(v[:8])
            clear = set(clear)
            if signals["internal_controls"]:
                clear.discard("internal_controls")
                checks["internal_controls"]["evidence"].extend(signals["internal_controls"])
        except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError):
            missing_docs.append(rec["source"])
    has_annual = any(rec["form"] in ANNUAL for rec,_,_ in documents)
    complete = bool(statements and has_annual and len(documents)==len(statements))
    latest=documents[0] if documents else None
    controls = checks["internal_controls"]["evidence"]
    # A later affirmative controls statement supersedes older weakness evidence.
    # Keep NT disclosures that post-date it, even if their reporting period is older.
    if latest and "internal_controls" in latest[2]:
        controls[:] = [e for e in controls if e["filed_on"] >= latest[0]["filed_on"]]
    controls.extend(e for e in notice_findings if not latest or
                    e["filed_on"] >= latest[0]["filed_on"] or "internal_controls" not in latest[2])
    unread_notice = any(not r.get("reason_context") and
                        (not latest or r["filed_on"] >= latest[0]["filed_on"]) for r in forms)
    next_state = lambda k: "flagged" if checks[k]["evidence"] else "unknown"
    for k in ("going_concern","internal_controls","customer_concentration","nonrecurring_items","material_acquisition","trading_halt"):
        state = next_state(k)
        evidence = checks[k]["evidence"]
        if state=="unknown" and complete:
            if (k=="material_acquisition" and event_coverage) or (k=="trading_halt" and halt_coverage):
                state="clear"
                evidence=[{"source":src,"locator":"SEC 8-K ve 10-K/10-Q son 12 ay","as_of":str(RISK_AS_OF)}]
            elif k in latest[2] and not (k=="internal_controls" and unread_notice):
                state="clear"
                evidence=[dict(latest[0],locator="döneme özgü olumlu SEC beyanı")]
            elif k=="going_concern" and any("report of independent registered public accounting firm" in d.plain.lower()
                                            for r,d,_ in documents if r["form"] in ANNUAL):
                state="clear"
                evidence=[dict(r,locator="bağımsız denetçi raporu ve mevcut 10-Q taraması") for r,_,_ in documents if r["form"] in ANNUAL][:1]
        checks[k]=checked(state,evidence,None if state!="unknown" else
                            "etiket/beyan veya dönem kapsamı yetersiz")
    # The independent round-15 receipt already reconciled the cover via
    # exact original SEC DEI and a controlled multis-class exception policy.
    if row.get("shares_source"):
        checks["share_classes"]=checked("flagged" if row.get("multi_class") else "clear",
           [{"source":row["shares_source"],"locator":"SEC kapak DEI / şirket sınıfı doğrulaması"}])

    elif latest:
        checks["share_classes"]=disclose_classes(latest[0],latest[1])

    if not applicable(snapshot.sic_label or "",cik):
        if snapshot.sic_label:
            checks["cycle_peak"]=checked("clear",[{"source":src,"locator":"SEC SIC","sic":snapshot.sic_label}])
    else:
        try:
            annual_record=next(r for r,_,_ in documents if r["form"] in ANNUAL)
            annual = next(a for a in snapshot.annual_filings if a.accession==annual_record["accession"])
            cf=json_client.get(companyfacts_url(cik))
            payload=SecCompanyFacts._parse(cf,cik)[1]
            cells,_=annual_cells(payload,annual,with_starts=True,alternates=True)
            ns = {}
            for aliases in (("capital_expenditure","productive_asset_cash_payments"),("revenue","revenue_total"),("operating_income",)):
                f = next(k for k in aliases if k in cells)
                start,v=cells[f]
                ns[aliases[0]]=SimpleNamespace(field=f,period_start=start,period_end=annual.report_end,
                    value=v,currency="USD",accounting_definition=SPECS[f].accounting_definition)
            cyc=historical_cyclical_risk(payload,annual=annual,capex=ns["capital_expenditure"],
                    revenue=ns["revenue"],operating_income=ns["operating_income"])
            if cyc["flagged"] or {"capex_change","mean_prior_operating_margin"}<=cyc.keys():
                checks["cycle_peak"]=checked("flagged" if cyc["flagged"] else "clear",[
                    dict(annual_record,locator="aynı erişim numarasındaki yıllık CAPEX ve faaliyet marjı",
                         companyfacts=cf.url,capex_change=str(cyc.get("capex_change","")),
                         margin_trigger=cyc["margin_trigger"])])
        except (ValueError,StopIteration,KeyError,TypeError,ProviderFailure,ArithmeticError):
            pass
    return checks,missing_docs,src


def run():
    user_agent=os.getenv("SEC_USER_AGENT")
    if not user_agent:
        raise SystemExit("SEC erişim tanımı eksik; tarama yapılmadı.")
    limit=RateLimiter(interval=.35)
    json_client=HttpTransport(user_agent=user_agent,allowed_hosts={"data.sec.gov"},
                limiter=limit,max_bytes=30_000_000,max_attempts=2)
    html_client=HttpTransport(user_agent=user_agent,allowed_hosts={"www.sec.gov"},accept="text/html",
                limiter=limit,max_bytes=30_000_000,max_attempts=2)
    raw=INPUT.read_bytes(); dataset=json.loads(raw)
    inp=dataset["rows"]; out=[]
    if (len(inp)!=20 or len({r["symbol"] for r in inp})!=20 or len({r["issuer_id"] for r in inp})!=20
            or dataset.get("target_session")!=str(TARGET)):
        raise ValueError("invalid frozen numeric evidence")
    for row in inp:
        symbol=row["symbol"]
        try:
            checks,missing,source=check_company(row,json_client,html_client)
        except (ValueError,KeyError,TypeError,AttributeError):
            checks={k:checked("unknown",reason="SEC dosya sözleşmesi doğrulanamadı") for k in CHECKS}
            missing=["sec_data_contract"]
            source=submissions_url(row["issuer_id"])
        status=classify(checks,row["numeric_pass"])
        expect=MANUAL.get(symbol)
        comparison=None if expect is None else {
            "manual":sorted(expect),"caught":sorted(expect&set(status["flags"])),
            "missed":sorted(expect-set(status["flags"])),"additional":sorted(set(status["flags"])-expect)}
        rank_score = row["numeric_research_score"]
        historic = OLD_SCORES.get(symbol)
        auto = status["auto_full"]
        out.append(dict(symbol=symbol,issuer_id=row["issuer_id"],source=source,**status,
                        numerical_gate=row["numeric_pass"],model_blocked=row["model_blocked"],
                        numeric_research_score=row["numeric_research_score"],
                        score_type=(("tam puan (otomatik, bayraklı)" if status["info_flags"] else
                                     "tam puan (otomatik, kanıt eksik)" if status["missing_info"] else
                                     "tam puan (otomatik)") if auto else None),
                        historical_manual_score=historic,
                        delta_to_historical_manual=(float(rank_score)-historic if historic is not None and auto else None),
                        price_source="alpaca_sip_daily" if status["auto_full"] else None,
                        automatic_full_score=row["numeric_research_score"] if status["auto_full"] else None,
                        checks=checks,missing_filings=missing,comparison=comparison))
    return dict(schema="us-forward-sec-risk-round17-v1",target_session=str(TARGET),risk_as_of=str(RISK_AS_OF),decision_weight=0,orders=0,
        numeric_source_run=dataset["source_run"],numeric_input_sha256=sha256(raw).hexdigest(),population=len(out),
        counts=dict(Counter(r["risk_class"] for r in out)),auto_full=sum(r["auto_full"] for r in out),
        automatic_flagged=sum(r["auto_full"] and bool(r["info_flags"]) for r in out),
        critical_waiting=sum(bool(r["critical_flags"]) for r in out),
        missing_evidence=sum(bool(r["unknown"]) for r in out),
        missing_critical=sum(bool(r["missing_critical"]) for r in out),
        models_blocked=sum(r["model_blocked"] for r in out),numeric_blocked=sum(not r["numerical_gate"] for r in out),
        covered_metadata=sum(r["checks"]["late_filing"]["state"]!="unknown" for r in out),rows=out)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",default="sec-risk-v2-receipt.json",choices=("sec-risk-v2-receipt.json",))
    args=p.parse_args()
    result=run()
    Path(args.out).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(f"A-v2 SEC kapsamı {result['covered_metadata']}/{result['population']}; "
          f"risk {result['counts']}; otomatik tam {result['auto_full']}; model engeli {result['models_blocked']}")
    if result["covered_metadata"]==0:
        raise SystemExit(1)
