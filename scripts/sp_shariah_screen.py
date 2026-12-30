"""Conservative local screening against the pinned official November 2026 text.
Only derived ratios and bounded SEC evidence are published. No index-membership claim.
"""
from collections import Counter
from datetime import date,datetime,time,timedelta,timezone
from decimal import Decimal,localcontext
from hashlib import sha256
from pathlib import Path
from time import monotonic,sleep
from urllib.error import HTTPError
import json,math,os,re
from scripts import rotating_preliminary_v3 as r
from scripts import participation_measure_r as old
from scripts.score_ledger import read_batches
from equity_research.sector_policy import definite_primary_activity_exclusion

PROFILE={"version":"S&P Shariah Indices Methodology — November 2026",
         "source_url":"https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-shariah-indices.pdf",
         "retrieval_started_utc":"2026-12-14T08:53:19Z",
         "text_sha256":"da93aab514350950e4e19eaffb766cf9656fec24ed7c42ef386116c22053db4b",
         "text_characters":109569,"text_representation":"retrieved UTF-8 Markdown, unmodified",
         "pdf_sha256":None,"financial_change_effective_after_close":"2026-09-18"}
DISCLAIMER="Bu bir tarama aracıdır, nihai uygunluk kararı kullanıcıya aittir."
STATUSES={"UYGUN","UYGUNSUZ","BELİRSİZ"}
CRITERIA=("activity","impermissible_income","debt","cash")
TAGS={"DebtCurrent","LongTermDebtCurrent","LongTermDebtNoncurrent","ShortTermBorrowings",
      "LongTermDebtAndCapitalLeaseObligations","CashAndCashEquivalentsAtCarryingValue",
      "ShortTermInvestments","InterestBearingDepositsInBanks","DebtSecuritiesAvailableForSaleExcludingAccruedInterest",
      "HeldToMaturitySecurities","InterestAndDividendIncomeOperating","InvestmentIncomeInterest",
      "InterestIncomeExpenseNonoperatingNet","RevenueFromContractWithCustomerExcludingAssessedTax","Revenues","SalesRevenueNet"}
DURATION={"InterestAndDividendIncomeOperating","InvestmentIncomeInterest","InterestIncomeExpenseNonoperatingNet",
          "RevenueFromContractWithCustomerExcludingAssessedTax","Revenues","SalesRevenueNet"}
# Official activity categories; a SIC signal alone cannot prove absence.
ACTIVITY_CATEGORIES=("advertising","music_adult_entertainment","alcohol","conventional_finance","gambling",
                     "pork","tobacco_vaping","recreational_cannabis","deferred_gold_silver_cash_trade")
COHORTS={"fresh201","top20","near_al"}
KEYS={"symbol","issuer_id","cohorts","status","criteria","user_exclusion","sic","activity",
      "financial_receipts","share_receipts","basis","diagnostic_percentages"}
BASES={"not_checked","market_or_share_history_missing","disclosed_share_carry_forward_proxy"}
PCTS={"observed_debt_subtotal_pct","observed_cash_only_pct"}

def accounting_state(ratio,verified,previous,consecutive):
    if not verified or ratio is None:return "BELİRSİZ"
    x=Decimal(ratio)
    if not x.is_finite() or x<0:return "BELİRSİZ"
    if x>32:return "UYGUNSUZ"
    if previous=="UYGUN":
        if x<30:return "UYGUN"
        if type(consecutive) is not int or consecutive<1:return "BELİRSİZ"
        return "UYGUNSUZ" if consecutive>=3 else "UYGUN"
    if previous=="UYGUNSUZ":
        if x>=30:return "UYGUNSUZ"
        if x<28:return "UYGUN"
        if type(consecutive) is not int or consecutive<1:return "BELİRSİZ"
        return "UYGUN" if consecutive>=3 else "UYGUNSUZ"
    return "BELİRSİZ"

def income_state(ratio,verified):
    if not verified or ratio is None:return "BELİRSİZ"
    x=Decimal(ratio)
    return ("UYGUN" if x<5 else "UYGUNSUZ") if x.is_finite() and x>=0 else "BELİRSİZ"

def overall(criteria):
    if set(criteria)!=set(CRITERIA) or any(v not in STATUSES for v in criteria.values()):raise ValueError("criteria")
    if "UYGUNSUZ" in criteria.values():return "UYGUNSUZ"
    if all(v=="UYGUN" for v in criteria.values()):return "UYGUN"
    return "BELİRSİZ"

def empty(symbol,cik,cohorts):
    criteria=dict.fromkeys(CRITERIA,"BELİRSİZ")
    return {"symbol":symbol,"issuer_id":cik,"cohorts":sorted(set(cohorts)),
            "status":"BELİRSİZ","criteria":criteria,"user_exclusion":None,"sic":None,"activity":None,
            "financial_receipts":[],"share_receipts":[],"basis":"not_checked",
            "diagnostic_percentages":dict.fromkeys(PCTS)}

def latest_statement(meta,cutoff):
    x=meta["filings"]["recent"];out=[]
    for form,acc,fd,end in zip(x["form"],x["accessionNumber"],x["filingDate"],x["reportDate"],strict=True):
        if form not in ("10-Q","10-Q/A","10-K","10-K/A","20-F","40-F") or not old.ACC.fullmatch(acc) or not end:continue
        if old.day(end)<=old.day(fd)<=cutoff:out.append((end,fd,acc,form))
    if not out:return None
    e,f,a,form=max(out)
    return {"end":e,"filed":f,"accession":a,"form":form}

def numeric(value):
    if type(value) not in (int,Decimal):return None
    v=Decimal(value)
    return v if v.is_finite() and abs(v)<Decimal("1e20") else None

def receipt(cik,tag,ctx,value,digest):
    return {"accession":ctx["accession"],"concept":tag,"context":{k:v for k,v in ctx.items() if k!="accession"},
            "value":str(value),"sha256":digest,"url":r.companyfacts_url(cik)}

def financial_receipts(payload,cik,statement,digest):
    if statement is None:return []
    result=[]
    for tag in sorted(TAGS):
        choices=set()
        for x in payload.get("facts",{}).get("us-gaap",{}).get(tag,{}).get("units",{}).get("USD",[]):
            try:
                if (x["accn"],x["end"],x["filed"],x["form"])!=(statement["accession"],statement["end"],statement["filed"],statement["form"]):continue
                if any(x.get(k) for k in ("segment","segments","dimension","dimensions")):continue
                start=x.get("start")
                if tag in DURATION:
                    if start is None or not 60<=(old.day(x["end"])-old.day(start)).days+1<=380:continue
                elif start is not None:continue
                v=numeric(x.get("val"))
                if v is not None:choices.add((start,v))
            except (ValueError,TypeError,KeyError,ArithmeticError):continue
        # Prefer no ambiguous period. Never replace missing with zero.
        if len(choices)==1:
            start,v=next(iter(choices))
            result.append(receipt(cik,"us-gaap:"+tag,{**statement,"start":start,"unit":"USD"},v,digest))
    return result

def share_points(payload,cik,digest,session):
    start=three_years(session);by={}
    for x in payload.get("facts",{}).get("dei",{}).get("EntityCommonStockSharesOutstanding",{}).get("units",{}).get("shares",[]):
        try:
            e,f=old.day(x["end"]),old.day(x["filed"])
            v=numeric(x.get("val"));a=x["accn"];form=x["form"]
            if (v is None or v<=0 or v!=v.to_integral_value() or not old.ACC.fullmatch(a) or
                form not in ("10-K","10-Q","10-K/A","10-Q/A","20-F","40-F") or not start-timedelta(days=120)<=e<=f<=session or
                x.get("start") is not None or any(x.get(k) for k in ("segment","segments","dimension","dimensions"))):continue
            by.setdefault((e,f),[]).append((v,a,form))
        except (KeyError,ValueError,TypeError,ArithmeticError):continue
    if any(len({x[0] for x in z})!=1 for z in by.values()):return [],[]
    pts=[];receipts=[]
    for (e,f),choices in sorted(by.items()):
        v,a,form=max(choices,key=lambda x:x[1])
        pts.append((e,f,v))
        receipts.append(receipt(cik,"dei:EntityCommonStockSharesOutstanding",{"accession":a,"end":e.isoformat(),"filed":f.isoformat(),"form":form,"start":None,"unit":"shares"},v,digest))
    if len(pts)>80:return [],[]
    return pts,receipts

def three_years(d):
    try:return d.replace(year=d.year-3)
    except ValueError:return d.replace(year=d.year-3,day=28)

def disclosed_average(days,raw,split,points):
    if not days or set(days)!=set(raw) or set(raw)!=set(split) or any(raw[d]!=split[d] for d in days):return None
    with localcontext() as ctx:
        ctx.prec=60;total=Decimal(0)
        for d in days:
            day=date.fromisoformat(d)
            eligible=[p for p in points if p[0]<=p[1]<day and 0<=(day-p[0]).days<=120]
            if not eligible:return None
            e,f,v=max(eligible,key=lambda p:(p[0],p[1]))
            px=Decimal(raw[d])
            if not px.is_finite() or px<=0 or v<=0:return None
            total+=px*v
        return total/len(days)

def history(symbols,session,deadline):
    # Separate read-only lane: 36 calendar months, split check, strict page validation.
    key=os.getenv("ALPACA_API_KEY_ID");secret=os.getenv("ALPACA_API_SECRET_KEY")
    if not key or not secret:return {},{},[]
    headers={"APCA-API-KEY-ID":key,"APCA-API-SECRET-KEY":secret,"Accept":"application/json"}
    end = r.delayed_end(session, r.market_now())
    if end is None:
        return {}, {}, []
    start=three_years(session);attempts=0;blocked=False
    def collect(adjustment):
        nonlocal attempts,blocked
        out={}
        def scan(batch):
            nonlocal attempts,blocked
            if blocked or attempts>=180 or monotonic()+21>=deadline:return
            staged={s:{} for s in batch};seen=set()
            query={"symbols":",".join(batch),"timeframe":"1Day","feed":"sip","adjustment":adjustment,
                   "start":datetime.combine(start,time.min,r.NY).isoformat(),
                   "end":end.isoformat(),
                   "limit":10000,"sort":"asc","asof":session.isoformat(),"currency":"USD"}
            try:
                for _ in range(4):
                    if attempts>=180 or monotonic()+21>=deadline:return
                    attempts+=1
                    payload=r.alpaca_fetch(query,headers,20)
                    page,token=r.validate_page(payload,batch,staged,seen,start,session)
                    for s,series in page.items():staged[s].update({d:Decimal(str(v)) for d,v in series.items()})
                    sleep(.6)
                    if token is None:out.update(staged);return
                    seen.add(token);query["page_token"]=token
                raise ValueError("pagination")
            except HTTPError as err:
                blocked=err.code in (401,403,429);err.close()
            except Exception:pass
            if not blocked and len(batch)>1:
                mid=len(batch)//2;scan(batch[:mid]);scan(batch[mid:])
        names=sorted(set(symbols)|{"SPY"})
        for i in range(0,len(names),10):scan(names[i:i+10])
        return out
    raw=collect("raw");split=collect("split")
    days=sorted(raw.get("SPY",{}))
    # SPY is the shared observed session set, not a certified historic exchange calendar.
    if (len(days)<700 or set(days)!=set(split.get("SPY",{})) or not days or days[-1]!=session.isoformat()
        or (date.fromisoformat(days[0])-start).days>7 or
        any((date.fromisoformat(b)-date.fromisoformat(a)).days>7 for a,b in zip(days,days[1:]))):
        days=[]
    return raw,split,days

class Sec(r.SecBudget):
    def __init__(self,ua,deadline,limit):
        super().__init__(ua,deadline);self.limit=limit
    def get(self,url,accept="application/json"):
        if self.stop:return None,self.stop
        if self.count>=self.limit or monotonic()+7>=self.deadline:return None,"sec_budget"
        self.count+=1
        try:return self.transports[accept].get(url),None
        except r.ProviderFailure as err:
            if getattr(err,"http_status",None) in (401,403,429):self.stop="sec_access_denied"
            return None,"sec_unavailable"
        except (ValueError,OSError,TypeError):return None,"sec_invalid"

def registry():
    path=Path("docs/evidence/us-definite-exclusions.json");body=path.read_bytes()
    rows=json.loads(body)["exclusions"];digest=sha256(body).hexdigest()
    return {x["issuer_id"]:{"symbol":x["symbol"],"reason":x["reason"],"confirmed_on":x["last_confirmed_on"],
                            "registry_sha256":digest} for x in rows}

def validate_fact(f,cik):
    if set(f)!=old.RKEYS or not old.HEX.fullmatch(f["sha256"]) or f["url"]!=r.companyfacts_url(cik) or not old.ACC.fullmatch(f["accession"]):raise ValueError("fact receipt")
    ctx=f["context"];tag=f["concept"]
    if set(ctx)!={"end","filed","form","start","unit"} or old.day(ctx["end"])>old.day(ctx["filed"]):raise ValueError("context")
    if not isinstance(f["value"],str) or not re.fullmatch(r"-?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?",f["value"]):raise ValueError("value")
    v=Decimal(f["value"])
    if not v.is_finite() or abs(v)>=Decimal("1e20"):raise ValueError("value bound")
    if tag=="dei:EntityCommonStockSharesOutstanding":
        if ctx["unit"]!="shares" or ctx["start"] is not None or v<=0 or v!=v.to_integral_value():raise ValueError("share evidence")
    else:
        if tag not in {"us-gaap:"+t for t in TAGS} or ctx["unit"]!="USD":raise ValueError("financial evidence")
        if tag.split(":")[1] in DURATION:
            if ctx["start"] is None or not 60<=(old.day(ctx["end"])-old.day(ctx["start"])).days+1<=380:raise ValueError("duration")
        elif ctx["start"] is not None:raise ValueError("instant")

def validate_row(row):
    if set(row)!=KEYS or not r.SYMBOL.fullmatch(row["symbol"]) or not re.fullmatch(r"[0-9]{10}",row["issuer_id"]):raise ValueError("row")
    if not row["cohorts"] or row["cohorts"]!=sorted(set(row["cohorts"])) or not set(row["cohorts"])<=COHORTS:raise ValueError("cohorts")
    cik=row["issuer_id"];sic=row["sic"];act=row["activity"];user=row["user_exclusion"]
    if sic is not None:old.validate_receipt(sic,cik,"sic")
    if act is not None:old.validate_receipt(act,cik,"activity")
    if user is not None:
        if set(user)!={"symbol","reason","confirmed_on","registry_sha256"} or user["symbol"]!=row["symbol"] or user["reason"] not in ("prohibited_activity_confirmed","bank_or_insurance_policy","alcohol_activity_confirmed_by_specific_sec_sic","severe_financial_distress_confirmed") or not old.HEX.fullmatch(user["registry_sha256"]):raise ValueError("registry receipt")
        old.day(user["confirmed_on"])
    for k,limit in (("financial_receipts",len(TAGS)),("share_receipts",80)):
        if not isinstance(row[k],list) or len(row[k])>limit:raise ValueError("receipt census")
        for f in row[k]:validate_fact(f,cik)
    if row["basis"] not in BASES or set(row["diagnostic_percentages"])!=PCTS:raise ValueError("ratio schema")
    for v in row["diagnostic_percentages"].values():
        if v is not None and (row["basis"]!="disclosed_share_carry_forward_proxy" or type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100000000):raise ValueError("ratio value")
    # Current data adapters do NOT prove complete S&P numerators, historical class,
    # exact averaging method or prior evaluation history. No proxy can become PASS.
    expected=dict.fromkeys(CRITERIA,"BELİRSİZ")
    if user or act or (sic and definite_primary_activity_exclusion(sic["value"])):expected["activity"]="UYGUNSUZ"
    if row["criteria"]!=expected or row["status"]!=overall(expected):raise ValueError("unverified approval")

def assess(sec,cik,info,session,raw,split,days,exclusions):
    row=empty(info["symbol"],cik,info["cohorts"])
    if cik in exclusions and exclusions[cik]["symbol"]==row["symbol"]:row["user_exclusion"]=exclusions[cik]
    meta,err=sec.get(r.submissions_url(cik))
    statement=None
    if meta:
        try:
            obj=r.strict_json(meta.body)
            if str(obj["cik"]).zfill(10)!=cik:raise ValueError("identity")
            sic=str(obj.get("sic") or "")
            if re.fullmatch(r"[0-9]{4}",sic):row["sic"]=old.sic_receipt(cik,sic,sha256(meta.body).hexdigest())
            statement=latest_statement(obj,session)
        except Exception:pass
    response,err=sec.get(r.companyfacts_url(cik))
    if response:
        try:
            _,payload=r.SecCompanyFacts._parse(response,cik);digest=sha256(response.body).hexdigest()
            row["financial_receipts"]=financial_receipts(payload,cik,statement,digest)
            points,row["share_receipts"]=share_points(payload,cik,digest,session)
            denom=disclosed_average(days,raw.get(row["symbol"],{}),split.get(row["symbol"],{}),points)
            row["basis"]="market_or_share_history_missing" if denom is None else "disclosed_share_carry_forward_proxy"
            if denom:
                vals={x["concept"].split(":")[1]:Decimal(x["value"]) for x in row["financial_receipts"]}
                # Subtotals only: never label these as full S&P numerators.
                cur=vals.get("DebtCurrent");noncur=vals.get("LongTermDebtNoncurrent")
                cash=vals.get("CashAndCashEquivalentsAtCarryingValue")
                for name,value in (("observed_debt_subtotal_pct",cur+noncur if cur is not None and noncur is not None else None),
                                   ("observed_cash_only_pct",cash)):
                    if value is not None and value>=0:
                        pct=float((value/denom*100).quantize(Decimal(".01")))
                        if math.isfinite(pct) and 0<=pct<=100000000:row["diagnostic_percentages"][name]=pct
        except Exception:
            row["financial_receipts"]=[];row["share_receipts"]=[];row["basis"]="market_or_share_history_missing"
            row["diagnostic_percentages"]=dict.fromkeys(PCTS)
    if cik in old.ALCOHOL:
        acc,doc,_,_=old.ALCOHOL[cik]
        filing,_=sec.get(old.url_for(cik,acc,doc),"text/html")
        if filing:
            row["activity"]=old.alcohol_receipt(cik,filing.body.decode("utf-8",errors="replace"),sha256(filing.body).hexdigest())
    if row["user_exclusion"] or row["activity"] or (row["sic"] and definite_primary_activity_exclusion(row["sic"]["value"])):
        row["criteria"]["activity"]="UYGUNSUZ"
    row["status"]=overall(row["criteria"])
    validate_row(row);return row

def evaluate(infos,now,measurement=False):
    if len(infos)>221:raise ValueError("screen census")
    session,_=r.completed_session(now-timedelta(minutes=16))
    deadline=monotonic()+(1800 if measurement else 420)
    raw,split,days=history([x["symbol"] for x in infos.values()],session,min(deadline-60,monotonic()+(600 if measurement else 180)))
    sec=Sec(os.getenv("SEC_USER_AGENT"),deadline,2*len(infos)+2)
    ex=registry()
    rows=[assess(sec,cik,info,session,raw,split,days,ex) for cik,info in sorted(infos.items())]
    return rows,session.isoformat(),len(days),sec.count

def summarize(rows):
    out={}
    for group in ("fresh201","top20","near_al","unique"):
        subset=[x for x in rows if group=="unique" or group in x["cohorts"]]
        out[group]={"n":len(subset),**{k:sum(x["status"]==k for x in subset) for k in sorted(STATUSES)},
                    "sic":sum(x["sic"] is not None for x in subset),"financial":sum(bool(x["financial_receipts"]) for x in subset),
                    "historical_shares":sum(bool(x["share_receipts"]) for x in subset),
                    "denominator_proxy":sum(x["basis"]=="disclosed_share_carry_forward_proxy" for x in subset),
                    "debt_subtotal_pct":sum(x["diagnostic_percentages"]["observed_debt_subtotal_pct"] is not None for x in subset),
                    "cash_only_pct":sum(x["diagnostic_percentages"]["observed_cash_only_pct"] is not None for x in subset),
                    "user_excluded":sum(x["user_exclusion"] is not None for x in subset)}
    return out

def make_infos(candidates,data,prior=None):
    out={}
    def add(x,cohort):
        row=out.setdefault(x["issuer_id"],{"symbol":x["symbol"],"cohorts":[]})
        if row["symbol"]!=x["symbol"]:raise ValueError("issuer identity")
        if cohort not in row["cohorts"]:row["cohorts"].append(cohort)
    for x in prior or []:add(x,"fresh201")
    for x in candidates:add(x,"top20")
    # Existing ledger has no AL-eligible rows. Do not invent an AL threshold.
    for x in data.values():
        if x.get("decision_eligible") is True:add(x,"near_al")
    return out

def publish(rows,session,days,calls,path):
    for row in rows:validate_row(row)
    counts=summarize(rows)
    obj={"profile":PROFILE,"disclaimer":DISCLAIMER,"reference_session":session,"observed_spy_sessions":days,
         "sec_get":calls,"counts":counts,"rows":rows}
    with path.open("x",encoding="utf-8") as out:json.dump(obj,out,ensure_ascii=False,allow_nan=False,sort_keys=True)
    return counts

def render(rows):
    lines=["","## S&P katılım taraması — Kasım 2026",DISCLAIMER,
           "PDF hash'i yok; resmî metin SHA-256: "+PROFILE["text_sha256"]+".",
           "Borç ve nakit/menkul kıymet oranı <%30; uygunsuz gelir <%5. Önceki değerlendirmeler ve iki puanlık tampon korunur. Alacaklar için etkin eşik yok.",
           "Tam faaliyet/gelir kapsamı, kesin 36 aylık pay adedi ve önceki dönem kanıtı yoksa BELİRSİZ. Gözlenen alt toplam oranları tanısaldır, uygunluk ölçütü değildir.",
           "| Şirket | Sonuç | Faaliyet | Gelir | Borç | Nakit | Makbuz sayısı |","|---|---|---|---|---|---|---:|"]
    for x in rows:
        validate_row(x)
        lines.append("| "+" | ".join([x["symbol"],x["status"],*(x["criteria"][k] for k in CRITERIA),
            str(len(x["financial_receipts"])+len(x["share_receipts"])+int(x["sic"] is not None)+int(x["activity"] is not None)+int(x["user_exclusion"] is not None))])+" |")
    return "\n".join(lines)+"\n"

def main():
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/p5-sp-shariah"):return 1
    try:
        from scripts.daily_research_r import latest,build,SecReader
        now=datetime.now(timezone.utc)
        batches=read_batches(Path("_score_ledger"),r.frozen_members(now))
        if not batches or batches[0]["meta"]["run_id"]!=48973411032:raise ValueError("cohort")
        prior=json.loads(old.PRIOR.read_bytes())["companies"]
        union=old.union_cohorts(prior,batches[0]["rows"])
        if len(union)!=201:raise ValueError("201 census")
        original=[{"issuer_id":k,"symbol":v["symbol"]} for k,v in union.items()]
        data=latest(batches);reader=SecReader(os.getenv("SEC_USER_AGENT"),now)
        report=build(data,lambda x:reader.review(x["issuer_id"]),now)
        infos=make_infos(report["candidates"],data,original)
        rows,session,days,calls=evaluate(infos,now,True)
        counts=publish(rows,session,days,calls,Path(os.environ["RUNNER_TEMP"])/"p5-participation.json")
        print(json.dumps({"counts":counts,"observed_spy_sessions":days,"sec_get":calls},ensure_ascii=False))
        return 0
    except Exception:
        print("P5: source, cohort or publication validation blocked");return 1
if __name__=="__main__":raise SystemExit(main())
