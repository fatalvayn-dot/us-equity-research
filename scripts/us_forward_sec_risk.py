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
from equity_research.forward_sec_risk import ANNUAL, CHECKS, PERIODIC, Filing, checked, classify, dated_events, filed_record, filed_signals, quote
from equity_research.forward_valuation import annual_cells
from equity_research.providers import ProviderFailure
from equity_research.submissions import parse_submissions, submissions_url
from equity_research.transport import HttpTransport, RateLimiter, strict_json

INPUT = Path("docs/evidence/us-forward-a-numeric-proof-round16.json")
TARGET = date(2026, 12, 4)  # Pinned numerical session only.
RISK_AS_OF = date(2026, 12, 6) # SEC filing dates through Dec 5 inclusive.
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
    metadata_check("late_filing",forms,coverage,"SEC 12 aylık geç bildirim denetimi")
    events = [(filed_record(cik,r),set(re.split(r"[,;\s]+",r["items"].strip())))
              for _,r in rows if r["form"] in ("8-K","8-K/A")]
    event_coverage = coverage and all(tokens!={""} for _,tokens in events)
    audit = [dict(d,items=sorted(tokens&{"4.01","4.02"})) for d,tokens in events if tokens&{"4.01","4.02"}]
    metadata_check("auditor_or_restatement",audit,event_coverage,"SEC 8-K 4.01 / 4.02")
    acquisitions = [d for d,tokens in events if "2.01" in tokens]
    alerts = [dict(d,items=sorted(tokens&{"3.01","5.01"})) for d,tokens in events if tokens&{"3.01","5.01"}]
    # 8-K 2.01 alone is acquisition OR disposition. Read it before classifying.
    for rec in acquisitions:
        try:
            doc = Filing(html_client.get(rec["source"]).body)
            completions = [(m,day) for m,day in dated_events(doc.plain,RISK_AS_OF)
                           if abs((date.fromisoformat(rec["filed_on"])-day).days)<=15]
            for match, day in completions[:1]:
                proof=dict(rec,items=["2.01"],event_on=str(day),context=quote(match))
                checks["material_acquisition"]["evidence"].append(proof)
                if "merger" in match.group(0).lower():
                    checks["merger_or_halt"]["evidence"].append(proof)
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
                m = re.search(r"\btrading\b.{0,90}\b(?:halted|suspended)\b|\bcompleted\b.{0,70}\bmerger\b",
                              doc.plain,re.I)
                if m:
                    checks["merger_or_halt"]["evidence"].append(dict(rec,context=quote(m)))
                else:
                    event_coverage=False
            except (ValueError,ProviderFailure):
                missing_docs.append(rec["source"])
                event_coverage=False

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
                checks[k]["evidence"].extend(v[:8])
        except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError):
            missing_docs.append(rec["source"])
    has_annual = any(rec["form"] in ANNUAL for rec,_,_ in documents)
    complete = bool(statements and has_annual and len(documents)==len(statements))
    latest=documents[0] if documents else None
    next_state = lambda k: "flagged" if checks[k]["evidence"] else "unknown"
    for k in ("going_concern","internal_controls","customer_concentration","nonrecurring_items","material_acquisition","merger_or_halt"):
        state = next_state(k)
        evidence = checks[k]["evidence"]
        if state=="unknown" and complete:
            if k in ("material_acquisition","merger_or_halt") and event_coverage:
                state="clear"
                evidence=[{"source":src,"locator":"SEC 8-K ve 10-K/10-Q son 12 ay","as_of":str(RISK_AS_OF)}]
            elif k in latest[2]:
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
        out.append(dict(symbol=symbol,issuer_id=row["issuer_id"],source=source,**status,
                        numerical_gate=row["numeric_pass"],model_blocked=row["model_blocked"],
                        numeric_research_score=row["numeric_research_score"],
                        score_type="tam puan (otomatik)" if status["auto_full"] else None,
                        price_source="alpaca_sip_daily" if status["auto_full"] else None,
                        automatic_full_score=row["numeric_research_score"] if status["auto_full"] else None,
                        checks=checks,missing_filings=missing,comparison=comparison))
    return dict(schema="us-forward-sec-risk-round16-v1",target_session=str(TARGET),risk_as_of=str(RISK_AS_OF),decision_weight=0,orders=0,
        numeric_source_run=dataset["source_run"],numeric_input_sha256=sha256(raw).hexdigest(),population=len(out),
        counts=dict(Counter(r["risk_class"] for r in out)),auto_full=sum(r["auto_full"] for r in out),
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
