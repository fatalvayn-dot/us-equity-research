"""SEC-only participation evidence census; no active financial method or buy approval."""
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from equity_research.sector_policy import definite_primary_activity_exclusion
from equity_research.transport import HttpTransport, RateLimiter, strict_json
from equity_research.providers import ProviderFailure
from scripts.score_ledger import read_batches
from scripts.rotating_preliminary_v3 import frozen_members, SYMBOL
from scripts.daily_research_r import Text, ACC, url_for

REPO="fatalvayn-dot/us-equity-research"
METHOD=Path("docs/reviews/US_PARTICIPATION_METHOD_PROFILE_2026_12_03.md")
PRIOR=Path("docs/evidence/fresh100/us-participation-evidence-run9-2026-12-03.json")
COHORTS=("fresh100","ledger134")
TAGS={
 "LongTermDebtCurrent":"instant","LongTermDebtNoncurrent":"instant",
 "ShortTermBorrowings":"instant","DebtCurrent":"instant",
 "CashAndCashEquivalentsAtCarryingValue":"instant","ShortTermInvestments":"instant",
 "InterestAndDividendIncomeOperating":"duration","InvestmentIncomeInterest":"duration",
 "InterestIncomeExpenseNonoperatingNet":"duration",
 "RevenueFromContractWithCustomerExcludingAssessedTax":"duration",
 "Revenues":"duration","SalesRevenueNet":"duration",
}
ALCOHOL={
 "0000940944":("0000940944-26-000025","dri-20260531.htm","2026-05-31",
              r"during fiscal 2026,?\s+(\d+(?:\.\d+)?)\s+percent of our sales were attributable to the sale of alcoholic beverages"),
 "0001289460":("0001104659-26-021292","txrh-20251230x10k.htm","2025-12-30",
               r"in 2025,?\s+alcoholic beverages at all company restaurants accounted for\s+(\d+(?:\.\d+)?)\s*%\s+of restaurant sales"),
}
RKEYS={"accession","concept","context","value","sha256","url"}
KEYS={"symbol","issuer_id","cohorts","status","criteria","sic","facts","activity"}
CRITERIA={"activity","financial_inventory","debt_ratio","impermissible_income","interest_cash_securities","method"}
HEX=re.compile(r"[0-9a-f]{64}")

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:raise ValueError("date")
    return date.fromisoformat(s)

def union_cohorts(prior,score):
    out={}
    for label,rows in zip(COHORTS,(prior,score)):
        for r in rows:
            cik,sym=r["issuer_id"],r["symbol"]
            if not re.fullmatch(r"[0-9]{10}",cik) or not SYMBOL.fullmatch(sym):raise ValueError("identity")
            obj=out.setdefault(cik,{"symbol":sym,"cohorts":[]})
            if obj["symbol"]!=sym or label in obj["cohorts"]:raise ValueError("cohort identity")
            obj["cohorts"].append(label)
    return out

def sic_receipt(cik,sic,h):
    return {"accession":None,"concept":"SEC Submissions.sic","context":{"scope":"issuer_metadata"},
            "value":sic,"sha256":h,"url":f"https://data.sec.gov/submissions/CIK{cik}.json"}

def annual_from(meta,today):
    r=meta["filings"]["recent"];rows=[]
    for f,a,fd,end in zip(r["form"],r["accessionNumber"],r["filingDate"],r["reportDate"],strict=True):
        if f in ("10-K","10-K/A","20-F","40-F") and ACC.fullmatch(a) and end and day(end)<=day(fd)<=today:
            rows.append({"accession":a,"form":f,"filed":fd,"end":end})
    return max(rows,key=lambda x:(x["end"],x["filed"],x["accession"])) if rows else None

def fact_receipts(obj,cik,annual,h):
    taxonomy=obj.get("facts",{}).get("us-gaap",{});out=[]
    for tag,kind in TAGS.items():
        options=set()
        for r in taxonomy.get(tag,{}).get("units",{}).get("USD",[]):
            try:
                if (r.get("accn"),r.get("form"),r.get("filed"),r.get("end"))!=(annual["accession"],annual["form"],annual["filed"],annual["end"]):continue
                if any(r.get(k) for k in ("segment","dimension","dimensions")):continue
                start=r.get("start")
                if kind=="instant" and start is not None:continue
                if kind=="duration" and (start is None or not 350<=(day(annual["end"])-day(start)).days+1<=380):continue
                v=r.get("val")
                if type(v) not in (int,Decimal) or not Decimal(v).is_finite() or abs(Decimal(v))>=Decimal("1e20"):continue
                options.add((start,str(v)))
            except (ValueError,TypeError,ArithmeticError):continue
        if len(options)!=1:continue
        start,value=next(iter(options))
        out.append({"accession":annual["accession"],"concept":"us-gaap:"+tag,
                    "context":{"start":start,"end":annual["end"],"filed":annual["filed"],"form":annual["form"],"unit":"USD"},
                    "value":value,"sha256":h,"url":f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"})
    return out

def alcohol_receipt(cik,html,h):
    if cik not in ALCOHOL:return None
    acc,doc,end,pattern=ALCOHOL[cik];p=Text();p.feed(html);p.close()
    text=re.sub(r"\s+"," ","".join(p.parts)).lower()
    hits=set(re.findall(pattern,text))
    if len(hits)!=1:return None
    value=next(iter(hits))
    if not 0<Decimal(value)<=100:return None
    return {"accession":acc,"concept":"SEC 10-K alcohol sales disclosure",
            "context":{"end":end,"unit":"percent","form":"10-K"},"value":value,
            "sha256":h,"url":url_for(cik,acc,doc)}

def classify(symbol,cik,cohorts,sic,facts,activity):
    direct=definite_primary_activity_exclusion(sic["value"]) if sic else None
    state="excluded" if direct or activity else "unverified"
    row={"symbol":symbol,"issuer_id":cik,"cohorts":cohorts,"status":"UYGUNSUZ" if state=="excluded" else "BELİRSİZ",
         "criteria":{"activity":direct or ("confirmed_alcohol_sales" if activity else "unverified"),
                     "financial_inventory":"observed_candidates" if facts else "unavailable",
                     "debt_ratio":"method_unpinned","impermissible_income":"method_unpinned",
                     "interest_cash_securities":"method_unpinned","method":"unreviewed_unpinned"},
         "sic":sic,"facts":facts,"activity":activity}
    validate_row(row);return row

def validate_receipt(r,cik,kind):
    if not isinstance(r,dict) or set(r)!=RKEYS or not isinstance(r["sha256"],str) or not HEX.fullmatch(r["sha256"]):
        raise ValueError("receipt schema")
    if kind=="sic":
        if r["accession"] is not None or r["concept"]!="SEC Submissions.sic" or r["context"]!={"scope":"issuer_metadata"} or not re.fullmatch(r"[0-9]{4}",r["value"]) or r["url"]!=f"https://data.sec.gov/submissions/CIK{cik}.json":
            raise ValueError("SIC receipt")
        return
    if not isinstance(r["accession"],str) or not ACC.fullmatch(r["accession"]) or not isinstance(r["value"],str) or not re.fullmatch(r"-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?",r["value"]):
        raise ValueError("receipt value")
    v=Decimal(r["value"])
    if not v.is_finite() or abs(v)>=Decimal("1e20"):raise ValueError("receipt range")
    c=r["context"]
    if kind=="activity":
        if cik not in ALCOHOL:raise ValueError("activity source")
        acc,doc,end,_=ALCOHOL[cik]
        if r["accession"]!=acc or r["url"]!=url_for(cik,acc,doc) or r["concept"]!="SEC 10-K alcohol sales disclosure" or c!={"end":end,"unit":"percent","form":"10-K"} or not 0<v<=100:raise ValueError("activity receipt")
        return
    if r["concept"] not in {"us-gaap:"+t for t in TAGS} or r["url"]!=f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json" or not isinstance(c,dict) or set(c)!={"start","end","filed","form","unit"} or c["unit"]!="USD" or c["form"] not in ("10-K","10-K/A","20-F","40-F") or day(c["end"])>day(c["filed"]):
        raise ValueError("fact receipt")
    kind=TAGS[r["concept"].split(":")[1]]
    if (kind=="instant" and c["start"] is not None) or (kind=="duration" and not 350<=(day(c["end"])-day(c["start"])).days+1<=380):
        raise ValueError("context")

def validate_row(row):
    if not isinstance(row,dict) or set(row)!=KEYS or not SYMBOL.fullmatch(row["symbol"]) or not re.fullmatch(r"[0-9]{10}",row["issuer_id"]) or row["cohorts"] not in (["fresh100"],["ledger134"],["fresh100","ledger134"]):
        raise ValueError("row schema")
    cik=row["issuer_id"];criteria=row["criteria"]
    if not isinstance(criteria,dict) or set(criteria)!=CRITERIA or any(criteria[k]!="method_unpinned" for k in ("debt_ratio","impermissible_income","interest_cash_securities")) or criteria["method"]!="unreviewed_unpinned":
        raise ValueError("unreviewed method")
    if row["sic"] is not None:validate_receipt(row["sic"],cik,"sic")
    if row["activity"] is not None:validate_receipt(row["activity"],cik,"activity")
    if not isinstance(row["facts"],list) or len(row["facts"])>len(TAGS):raise ValueError("facts")
    for fact in row["facts"]:validate_receipt(fact,cik,"fact")
    if len({f["concept"] for f in row["facts"]})!=len(row["facts"]):raise ValueError("duplicate fact")
    direct=definite_primary_activity_exclusion(row["sic"]["value"]) if row["sic"] else None
    expected=direct or ("confirmed_alcohol_sales" if row["activity"] else "unverified")
    if criteria["activity"]!=expected or criteria["financial_inventory"]!=("observed_candidates" if row["facts"] else "unavailable") or row["status"]!=("BELİRSİZ" if expected=="unverified" else "UYGUNSUZ"):
        raise ValueError("criterion binding")

class Sec:
    def __init__(self,ua,deadline):
        self.calls=0;self.stop=not bool(ua);self.deadline=deadline;self.clients={}
        if ua:
            limiter=RateLimiter(.2)
            for accept in ("application/json","text/html"):
                self.clients[accept]=HttpTransport(user_agent=ua,allowed_hosts={"data.sec.gov","www.sec.gov"},
                    timeout=8,budget=8,max_attempts=1,max_bytes=32_000_000,limiter=limiter,accept=accept)
    def get(self,url,accept="application/json"):
        if self.stop or self.calls>=501 or monotonic()+9>=self.deadline:return None
        self.calls+=1
        try:return self.clients[accept].get(url)
        except ProviderFailure as e:
            if getattr(e,"http_status",None) in (401,403,429):self.stop=True
        except (ValueError,OSError):pass
        return None

def assess(sec,cik,info,today):
    sic=None;facts=[];activity=None;annual=None
    meta=sec.get(f"https://data.sec.gov/submissions/CIK{cik}.json")
    if meta:
        try:
            obj=strict_json(meta.body)
            if str(obj["cik"]).zfill(10)!=cik:raise ValueError("identity")
            s=str(obj.get("sic") or "")
            if re.fullmatch(r"[0-9]{4}",s):sic=sic_receipt(cik,s,sha256(meta.body).hexdigest())
            annual=annual_from(obj,today)
        except (ValueError,KeyError,TypeError,AttributeError,ProviderFailure):pass
    if annual:
        resp=sec.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json")
        if resp:
            try:
                obj=strict_json(resp.body)
                if str(obj["cik"]).zfill(10)!=cik:raise ValueError("identity")
                facts=fact_receipts(obj,cik,annual,sha256(resp.body).hexdigest())
            except (ValueError,KeyError,TypeError,AttributeError,ArithmeticError,ProviderFailure):pass
    if cik in ALCOHOL:
        acc,doc,_,_=ALCOHOL[cik];response=sec.get(url_for(cik,acc,doc),"text/html")
        if response:
            try:activity=alcohol_receipt(cik,response.body.decode("utf-8",errors="replace"),sha256(response.body).hexdigest())
            except (ValueError,TypeError,ArithmeticError):pass
    return classify(info["symbol"],cik,info["cohorts"],sic,facts,activity)

def summarize(rows):
    counts={}
    for group in (*COHORTS,"unique"):
        subset=[r for r in rows if group=="unique" or group in r["cohorts"]]
        counts[group]={"n":len(subset),"UYGUN":0,"UYGUNSUZ":sum(r["status"]=="UYGUNSUZ" for r in subset),
                       "BELİRSİZ":sum(r["status"]=="BELİRSİZ" for r in subset),
                       "sic_receipt":sum(r["sic"] is not None for r in subset),
                       "xbrl_receipt":sum(bool(r["facts"]) for r in subset),
                       "alcohol_receipt":sum(r["activity"] is not None for r in subset)}
    return counts

def main():
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/phase-r-participation-measure"):
        print("Katılım ölçümü: workflow sınırı");return 1
    try:
        now=datetime.now(timezone.utc);method=METHOD.read_bytes()
        if "Aktif kural profili: **yok**".encode() not in method:raise ValueError("method changed")
        prior=json.loads(PRIOR.read_bytes())["companies"]
        batches=read_batches(Path("_score_ledger"),frozen_members(now))
        if not batches or batches[0]["meta"]["run_id"]!=48973411032 or len(prior)!=100 or len(batches[0]["rows"])!=134:
            raise ValueError("cohort binding")
        cohort=union_cohorts(prior,batches[0]["rows"])
        sec=Sec(os.getenv("SEC_USER_AGENT"),monotonic()+3200)
        rows=[assess(sec,cik,info,now.date()) for cik,info in sorted(cohort.items())]
        for row in rows:validate_row(row)
        counts=summarize(rows)
        if counts["fresh100"]["n"]!=100 or counts["ledger134"]["n"]!=134:raise ValueError("census")
        report={"schema":"phase-r-participation-measure-v1","method_document_sha256":sha256(method).hexdigest(),
                "active_method":False,"generated_at":now.isoformat(),"sec_get":sec.calls,
                "counts":counts,"rows":rows}
        output=Path(os.environ["RUNNER_TEMP"])/"participation-r.json"
        with output.open("x",encoding="utf-8") as out:json.dump(report,out,ensure_ascii=False,allow_nan=False,sort_keys=True)
        print(json.dumps({"counts":counts,"sec_get":sec.calls,"active_method":False},ensure_ascii=False))
        return 0
    except Exception:
        print("Katılım ölçümü: kaynak, bağlam veya yayım doğrulaması başarısız");return 1

if __name__=="__main__":raise SystemExit(main())
