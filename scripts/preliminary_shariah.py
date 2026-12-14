"""P7 report-only conservative screening. Missing proof is not a pass."""
from collections import Counter
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from time import monotonic
import json,os,re,math
from scripts import sp_shariah_screen as p
from scripts import rotating_preliminary_v3 as r
from scripts import participation_measure_r as old
from scripts.daily_research_r import Text,url_for
from scripts.score_ledger import read_batches

VERSION="sp-preliminary-bounds-v1"
METHOD=p.PROFILE["version"]
MAP={
 "debt_current":("DebtCurrent","LongTermDebtCurrent","ShortTermBorrowings","ShortTermDebtCurrent"),
 "debt_noncurrent":("LongTermDebtNoncurrent","LongTermDebtAndCapitalLeaseObligations","LongTermDebt"),
 "debt_total":("DebtAndCapitalLeaseObligations","LongTermDebtAndCapitalLeaseObligations"),
 "cash":("CashAndCashEquivalentsAtCarryingValue","CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"),
 "securities":("ShortTermInvestments","InterestBearingDepositsInBanks","DebtSecuritiesAvailableForSaleExcludingAccruedInterest","HeldToMaturitySecurities","MarketableSecuritiesCurrent","MarketableSecuritiesNoncurrent","LongTermInvestments","Investments"),
 "liability_ceiling":("Liabilities",),
 "asset_ceiling":("Assets",),
 "income":("RevenueFromContractWithCustomerExcludingAssessedTax","Revenues","SalesRevenueNet"),
 "interest":("InvestmentIncomeInterest","InterestAndDividendIncomeOperating","InterestIncomeExpenseNonoperatingNet"),
}
TAGS=set().union(*MAP.values())|p.TAGS
TERMS={
 "advertising":r"\badvertis(?:ing|ement|ements)\b",
 "entertainment":r"\b(?:music|pornograph\w*|adult entertainment|nightclubs?|cinemas?|movies?|film production)\b",
 "alcohol":r"\b(?:alcohol(?:ic)?|beer|wine|spirits|brewer\w*|distiller\w*)\b",
 "conventional_finance":r"\b(?:conventional financ\w*|banking|insurance|interest-bearing loans|mortgage lending|consumer lending|payday loans|financial leasing)\b",
 "gambling":r"\b(?:gambling|casinos?|betting|lotter\w*)\b",
 "pork":r"\b(?:pork|swine|pig farming|ham|bacon)\b",
 "tobacco":r"\b(?:tobacco|cigarettes?|vaping|e-cigarettes?|nicotine)\b",
 "cannabis":r"\b(?:cannabis|marijuana|recreational drugs)\b",
 "deferred_gold_silver":r"\b(?:gold|silver)\b.{0,80}\b(?:deferred|forward|futures|credit)\b",
}
# Broad SIC screening signals are review-only, never a new automatic exclusion.
SIC_PREFIX=("60","61","62","63","64","65","67","21","79")
SIC_CODES={"2011","2013","2082","2083","2084","2085","5180","5181","5182","7310","7311","7812","7822","7830","7841"}
HEX=re.compile(r"[0-9a-f]{64}")
CRITERIA=("activity","debt","cash","impermissible_income")
KEYS={"symbol","issuer_id","cohorts","status","criteria","legacy","activity_scan","mapped_receipts","upper_bounds","method","map_version"}
def upper_pct(upper,lower):
    if upper is None or lower is None:return None
    a,b=Decimal(upper),Decimal(lower)
    if not a.is_finite() or not b.is_finite() or a<0 or b<=0:return None
    return a/b*100
def pass_bound(bound,limit):
    return bound is not None and Decimal(bound).is_finite() and 0<=Decimal(bound)<Decimal(limit)
def status(excluded,activity,debt,cash,income):
    if excluded:return "UYGUNSUZ"
    if activity=="clean" and pass_bound(debt,30) and pass_bound(cash,30) and pass_bound(income,5):return "ÖN UYGUN"
    return "BELİRSİZ"
def al_candidate(participation,full_score,receipts_complete):
    return participation=="ÖN UYGUN" and full_score is True and receipts_complete is True
def scan_item1(html):
    parser=Text();parser.feed(html);parser.close()
    text=re.sub(r"\s+"," ","".join(parser.parts)).lower()
    starts=list(re.finditer(r"\bitem\s+1\s*[.\-:]?\s+business\b",text))
    sections=[]
    for m in starts:
        remaining=text[m.end():];end=re.search(r"\bitem\s+1a\s*[.\-:]?\s+risk factors\b|\bitem\s+2\s*[.\-:]?\s+properties\b",remaining)
        if end:sections.append(remaining[:end.start()])
    if not sections:return "unknown",[]
    section=max(sections,key=len)
    if not section.strip():return "unknown",[]
    hits=sorted(k for k,v in TERMS.items() if re.search(v,section,re.S))
    return ("match" if hits else "clean"),hits
def activity_scan(sec,cik,meta,session):
    if not meta:return None
    try:
        obj=r.strict_json(meta.body);x=obj["filings"]["recent"]
        choices=[]
        for form,a,f,e,doc in zip(x["form"],x["accessionNumber"],x["filingDate"],x["reportDate"],x["primaryDocument"],strict=True):
            if form=="10-K" and old.day(e)<=old.day(f)<=session:
                choices.append((e,f,a,doc))
        if not choices:return None
        e,f,a,doc=max(choices);url=url_for(cik,a,doc)
        response,_=sec.get(url,"text/html")
        if not response:return None
        state,hits=scan_item1(response.body.decode("utf-8",errors="replace"))
        return {"accession":a,"concept":"SEC 10-K Item 1 Business","context":{"end":e,"filed":f,"form":"10-K"},
                "value":state,"categories":hits,"sha256":sha256(response.body).hexdigest(),"url":url,"method":METHOD,"map_version":VERSION}
    except Exception:return None

def expanded_receipts(payload,cik,statement,digest):
    if statement is None:return []
    result=[]
    for tag in sorted(TAGS):
        choices=set()
        for x in payload.get("facts",{}).get("us-gaap",{}).get(tag,{}).get("units",{}).get("USD",[]):
            try:
                if (x["accn"],x["end"],x["filed"],x["form"])!=(statement["accession"],statement["end"],statement["filed"],statement["form"]):continue
                if any(x.get(k) for k in ("segment","segments","dimension","dimensions")):continue
                start=x.get("start")
                if tag in p.DURATION:
                    if start is None or not 60<=(old.day(x["end"])-old.day(start)).days+1<=380:continue
                elif start is not None:continue
                v=p.numeric(x.get("val"))
                if v is not None:choices.add((start,v))
            except Exception:continue
        if len(choices)==1:
            start,v=next(iter(choices))
            for field,tags in MAP.items():
                if tag not in tags:continue
                fact=p.receipt(cik,"us-gaap:"+tag,{**statement,"start":start,"unit":"USD"},v,digest)
                result.append({**fact,"field":field,"kind":"primary" if tags[0]==tag else "alternative_concept","map_version":VERSION,"method":METHOD})
    return result

def assess(sec,cik,info,session,raw,split,days,exclusions):
    class Cache:
        def __init__(self):self.data={}
        def get(self,url,accept="application/json"):
            key=(url,accept)
            if key not in self.data:self.data[key]=sec.get(url,accept)
            return self.data[key]
    cache=Cache()
    legacy=p.assess(cache,cik,info,session,raw,split,days,exclusions)
    meta,_=cache.get(r.submissions_url(cik));cf,_=cache.get(r.companyfacts_url(cik))
    scan=activity_scan(cache,cik,meta,session);receipts=[]
    if meta and cf:
        try:
            obj=r.strict_json(meta.body)
            if str(obj["cik"]).zfill(10)!=cik:raise ValueError("identity")
            _,payload=r.SecCompanyFacts._parse(cf,cik)
            receipts=expanded_receipts(payload,cik,p.latest_statement(obj,session),sha256(cf.body).hexdigest())
        except Exception:receipts=[]
    sic=legacy["sic"]["value"] if legacy["sic"] else None
    activity="unknown" if not scan or not sic else "match" if sic.startswith(SIC_PREFIX) or sic in SIC_CODES else scan["value"]
    excluded=legacy["status"]=="UYGUNSUZ"
    # Consolidated total liabilities/assets are broad numerator ceilings only.
    # Disclosed shares carried forward do not establish a lower bound for equity
    # market value. No proxy or assumed haircut can turn these into safe ratios.
    # Income inventory has no complete prohibited-revenue decomposition.
    bounds={k:{"upper_pct":None,"reason":"denominator_lower_bound_unverified" if k!="impermissible_income" else "complete_income_scope_unverified",
              "numerator_ceiling_concept":("us-gaap:Liabilities" if k=="debt" else "us-gaap:Assets" if k=="cash" else None)}
            for k in ("debt","cash","impermissible_income")}
    concepts={x["concept"] for x in receipts}
    for k,v in bounds.items():
        if v["numerator_ceiling_concept"] not in concepts and k!="impermissible_income":v["reason"]="numerator_ceiling_missing"
    criteria={"activity":activity,**{k:"BELİRSİZ" for k in bounds}}
    row={"symbol":info["symbol"],"issuer_id":cik,"cohorts":legacy["cohorts"],"status":status(excluded,activity,None,None,None),
         "criteria":criteria,"legacy":legacy,"activity_scan":scan,"mapped_receipts":receipts,
         "upper_bounds":bounds,"method":METHOD,"map_version":VERSION}
    validate_row(row);return row

def validate_row(row):
    if set(row)!=KEYS or row["method"]!=METHOD or row["map_version"]!=VERSION:raise ValueError("P7 schema")
    legacy=row["legacy"];p.validate_row(legacy)
    if any(row[k]!=legacy[k] for k in ("symbol","issuer_id","cohorts")):raise ValueError("identity")
    scan=row["activity_scan"];cik=row["issuer_id"]
    if scan is not None:
        if set(scan)!={"accession","concept","context","value","categories","sha256","url","method","map_version"} or scan["concept"]!="SEC 10-K Item 1 Business" or scan["method"]!=METHOD or scan["map_version"]!=VERSION or scan["value"] not in ("clean","match","unknown") or not HEX.fullmatch(scan["sha256"]) or scan["url"]!=url_for(cik,scan["accession"],scan["url"].rsplit("/",1)[-1]) or set(scan["context"])!={"end","filed","form"} or scan["context"]["form"]!="10-K" or old.day(scan["context"]["end"])>old.day(scan["context"]["filed"]) or not isinstance(scan["categories"],list) or not set(scan["categories"])<=set(TERMS) or bool(scan["categories"])!=(scan["value"]=="match"):raise ValueError("activity proof")
    receipts=row["mapped_receipts"]
    if not isinstance(receipts,list) or len(receipts)>sum(map(len,MAP.values())):raise ValueError("receipt census")
    seen=set()
    for f in receipts:
        if set(f)!=old.RKEYS|{"field","kind","map_version","method"} or f["map_version"]!=VERSION or f["method"]!=METHOD or f["field"] not in MAP:raise ValueError("map receipt")
        tag=f["concept"].removeprefix("us-gaap:")
        if f["concept"]!="us-gaap:"+tag or tag not in MAP[f["field"]] or f["kind"]!=("primary" if tag==MAP[f["field"]][0] else "alternative_concept") or (f["field"],tag) in seen:raise ValueError("mapping")
        seen.add((f["field"],tag));ctx=f["context"]
        if set(ctx)!={"end","filed","form","start","unit"} or ctx["unit"]!="USD" or old.day(ctx["end"])>old.day(ctx["filed"]) or not old.ACC.fullmatch(f["accession"]) or not HEX.fullmatch(f["sha256"]) or f["url"]!=r.companyfacts_url(cik):raise ValueError("fact context")
        if not isinstance(f["value"],str) or not re.fullmatch(r"-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?",f["value"]) or not Decimal(f["value"]).is_finite() or abs(Decimal(f["value"]))>=Decimal("1e20"):raise ValueError("fact value")
    sic=legacy["sic"]["value"] if legacy["sic"] else None
    activity="unknown" if not scan or not sic else "match" if sic.startswith(SIC_PREFIX) or sic in SIC_CODES else scan["value"]
    if row["criteria"]!={"activity":activity,"debt":"BELİRSİZ","cash":"BELİRSİZ","impermissible_income":"BELİRSİZ"}:raise ValueError("criteria")
    if set(row["upper_bounds"])!={"debt","cash","impermissible_income"}:raise ValueError("bound census")
    for k,v in row["upper_bounds"].items():
        concept="us-gaap:Liabilities" if k=="debt" else "us-gaap:Assets" if k=="cash" else None
        reason="complete_income_scope_unverified" if k=="impermissible_income" else "denominator_lower_bound_unverified" if concept in {x["concept"] for x in receipts} else "numerator_ceiling_missing"
        if v!={"upper_pct":None,"reason":reason,"numerator_ceiling_concept":concept}:raise ValueError("unproved upper bound")
    if row["status"]!=status(legacy["status"]=="UYGUNSUZ",activity,None,None,None):raise ValueError("unverified approval")

def evaluate(infos,now,measurement=False):
    if len(infos)>250:raise ValueError("census")
    session,_=r.completed_session(now-timedelta(minutes=16))
    deadline=monotonic()+(2600 if measurement else 650)
    raw,split,days=p.history([x["symbol"] for x in infos.values()],session,min(deadline-60,monotonic()+(600 if measurement else 180)))
    sec=p.Sec(os.getenv("SEC_USER_AGENT"),deadline,3*len(infos)+2)
    ex=p.registry()
    rows=[assess(sec,cik,info,session,raw,split,days,ex) for cik,info in sorted(infos.items())]
    return rows,session.isoformat(),len(days),sec.count

def summarize(rows):
    groups={}
    for name in ("fresh201","top20","near_al","unique"):
        subset=[x for x in rows if name=="unique" or name in x["cohorts"]]
        counts=Counter(x["status"] for x in subset)
        groups[name]={"n":len(subset),**{k:counts[k] for k in ("UYGUNSUZ","ÖN UYGUN","BELİRSİZ")},
                      "activity":dict(Counter(x["criteria"]["activity"] for x in subset)),
                      "mapped_concepts":dict(Counter(k for x in subset for k in {f["concept"] for f in x["mapped_receipts"]})),
                      "upper_bounds":{k:sum(x["upper_bounds"][k]["upper_pct"] is not None for x in subset) for k in ("debt","cash","impermissible_income")},
                      "debt_ceiling":sum(any(f["field"]=="liability_ceiling" for f in x["mapped_receipts"]) for x in subset),
                      "cash_ceiling":sum(any(f["field"]=="asset_ceiling" for f in x["mapped_receipts"]) for x in subset)}
    return groups
def publish(rows,session,days,calls,path):
    for x in rows:validate_row(x)
    counts=summarize(rows)
    with path.open("x",encoding="utf-8") as out:json.dump({"profile":p.PROFILE,"map_version":VERSION,"disclaimer":p.DISCLAIMER,"reference_session":session,"observed_spy_sessions":days,"sec_get":calls,"counts":counts,"rows":rows},out,ensure_ascii=False,sort_keys=True,allow_nan=False)
    return counts
def render(rows,data):
    lines=["","## P7 — Ön katılım taraması",p.DISCLAIMER,"ÖN UYGUN kesin uygunluk değildir. Faaliyet eşleşmesi tek başına dışlama değildir. Sağlam üst sınır için doğrulanmış payda alt sınırı ve eksiksiz gelir kapsamı gerekir.",
           "| Şirket | Katılım | Faaliyet | Borç | Nakit | Uygunsuz gelir | Karar |","|---|---|---|---|---|---|---|"]
    for x in rows:
        validate_row(x)
        # The preliminary ledger has decision_eligible=false; no full score
        # receipt is available here. Never equate component_count=6 to full gate.
        gate=al_candidate(x["status"],False,False)
        lines.append("| "+" | ".join([x["symbol"],x["status"],x["criteria"]["activity"],*(x["criteria"][k] for k in ("debt","cash","impermissible_income")),"AL ADAYI — katılım onayı kullanıcıda" if gate else "AL YOK: tam puan / kriter teyidi yok"])+" |")
    return "\n".join(lines)+"\n"
def main():
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/p7-preliminary-screen"):return 1
    try:
        from scripts.daily_research_r import latest,build,SecReader
        now=datetime.now(timezone.utc);batches=read_batches(Path("_score_ledger"),r.frozen_members(now))
        prior=json.loads(old.PRIOR.read_bytes())["companies"];union=old.union_cohorts(prior,batches[0]["rows"])
        if len(union)!=201 or batches[0]["meta"]["run_id"]!=48973411032:raise ValueError("cohort")
        data=latest(batches);reader=SecReader(os.getenv("SEC_USER_AGENT"),now);report=build(data,lambda x:reader.review(x["issuer_id"]),now)
        infos=p.make_infos(report["candidates"],data,[{"issuer_id":k,"symbol":v["symbol"]} for k,v in union.items()])
        rows,session,days,calls=evaluate(infos,now,True)
        counts=publish(rows,session,days,calls,Path(os.environ["RUNNER_TEMP"])/"p7-participation.json")
        print(json.dumps({"counts":counts,"sec_get":calls,"observed_spy_sessions":days},ensure_ascii=False));return 0
    except Exception:print("P7: evidence or publication validation blocked");return 1
if __name__=="__main__":raise SystemExit(main())
