"""Independent v3 research rotation. No provider bytes or operands are written."""
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, localcontext
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import HTTPError, URLError

from equity_research.companyfacts import SecCompanyFacts, companyfacts_url
from equity_research.fields import SPECS
from equity_research.models import FactRequest
from equity_research.preliminary import PRELIMINARY_MODEL_VERSION, preliminary_score
from equity_research.providers import ProviderFailure
from equity_research.transport import HttpTransport, RateLimiter, strict_json
from equity_research.valuation import disclosed_shares, verify_share_class
from equity_research.submissions import submissions_url
from equity_research.forward_closing import NY, close_for, utc
from equity_research.forward_universe import load as load_universe
from scripts.forward_score_input import load_score_input
from scripts.us_forward_volume_probe import SCORES, UNIVERSE, V1_SCORE_SHA, V1_UNIVERSE_SHA
from scripts.us_market_data_probe import completed_session
from scripts.forward_alpaca import fetch as alpaca_fetch, validate_page, SYMBOL, InvalidResponse
from scripts import annual_input_map as input_map

REPO = "fatalvayn-dot/us-equity-research"
WORKFLOW = "rotating-preliminary-v3.yml"
STATE_ARTIFACT = "rotating-preliminary-v3-state"
MAX_SEC_GET = 501
SEC_INTERVAL = 0.2
RUNTIME_SECONDS = 3300
BATCH_SIZE = 134
FIELDS = ("assets","liabilities","current_assets","current_liabilities","net_income",
          "operating_income","operating_cash_flow","capital_expenditure","revenue",
          "revenue_total","profit_loss","gross_profit")
REASONS = frozenset({"scored","single_component_list_only","no_observable_core_component",
    "insufficient_supported_components","sec_unavailable","sec_missing_agent",
    "sec_access_denied","sec_rate_limited","sec_budget","sec_invalid",
    "annual_period_missing","annual_fact_missing","market_unavailable","market_missing_credentials",
    "market_short_history","market_reference_missing","valuation_unverified",
    "share_class_unverified","split_basis_unverified","financial_review_pending",
    "financial_strength_missing","growth_missing","profitability_missing","cash_flow_missing",
    "risk_missing","valuation_missing","runtime_budget"}) | input_map.FLAGS
CONF = {"very_low":"Düşük","low":"Düşük","medium":"Orta","high":"Yüksek"}
ROW_KEYS = frozenset({"symbol","score","confidence","coverage_pct","component_count",
                      "very_low","ranking_eligible","decision_eligible","reasons"})

def day(value):
    if not isinstance(value,str) or date.fromisoformat(value).isoformat()!=value:
        raise ValueError("invalid state date")
    return date.fromisoformat(value)

def validate_state(state,members,today):
    if not isinstance(state,dict) or not set(state)<=set(members):
        raise ValueError("invalid state identities")
    for cik,row in state.items():
        if not re.fullmatch(r"[0-9]{10}",cik) or not isinstance(row,dict) or set(row) not in ({"attempt_date","score_date"},{"attempt_date","score_date","market_retry"}):
            raise ValueError("invalid state schema")
        if "market_retry" in row and type(row["market_retry"]) is not bool:
            raise ValueError("retry flag type")
        a=day(row["attempt_date"])
        if a>today or (row["score_date"] is not None and day(row["score_date"])>a):
            raise ValueError("invalid state chronology")
    return state

def select(members,state,limit=BATCH_SIZE):
    # Never attempted first, then oldest attempt. A failed score is retried on
    # the next rotation, rather than permanently starving untouched issuers.
    ordered=sorted(members,key=lambda cik:(state.get(cik,{}).get("attempt_date",""),cik))
    priority=[c for c in ordered if state.get(c,{}).get("market_retry")][:min(34,limit//4+1)]
    seen=set(priority)
    return (priority+[c for c in ordered if c not in seen])[:limit]

def percent(value):
    return type(value) in (int,float) and math.isfinite(value) and 0<=value<=100

def validate_row(row,symbols):
    if (not isinstance(row,dict) or set(row) not in (ROW_KEYS,ROW_KEYS|input_map.EXTRA) or row["symbol"] not in symbols
            or not SYMBOL.fullmatch(row["symbol"])):
        raise ValueError("publication schema")
    if set(row)==ROW_KEYS|input_map.EXTRA:
        input_map.validate_extension(row)
        if "annual_fact_missing" in row["reasons"]:raise ValueError("legacy annual flag in new schema")
    n=row["component_count"]
    if (type(n) is not int or not 0<=n<=6 or row["confidence"] not in CONF.values()
            or not percent(row["coverage_pct"]) or
            any(type(row[k]) is not bool for k in ("very_low","ranking_eligible","decision_eligible")) or
            row["decision_eligible"] or row["very_low"]!=(n==1) or row["ranking_eligible"]!=(n>=2)):
        raise ValueError("publication types")
    if ((n==0 and (row["score"] is not None or row["coverage_pct"]!=0)) or
            (n>0 and (not percent(row["score"]) or row["coverage_pct"]<=0)) or
            (n<=1 and row["confidence"]!="Düşük")):
        raise ValueError("publication score bounds")
    reasons=row["reasons"]
    if not isinstance(reasons,list) or not reasons or any(type(r) is not str or r not in REASONS for r in reasons):
        raise ValueError("publication reason allowlist")
    if n==0 and not set(reasons)-{"scored","single_component_list_only"}:
        raise ValueError("unexplained missing score")

def public_row(symbol,result,reasons):
    # Projection, not recursive serialization of the model: components,
    # operands, bases, source responses and exception strings are inaccessible
    # to the publication sink.
    n=0 if result is None else result["observed_component_count"]
    result=result or {"total_score":None,"confidence":"low","data_coverage_pct":0,
                      "score_status":"no_observable_core_component"}
    row={"symbol":symbol,"score":None if result["total_score"] is None else float(result["total_score"]),
         "confidence":CONF[result["confidence"]],"coverage_pct":float(result["data_coverage_pct"]),
         "component_count":n,"very_low":n==1,"ranking_eligible":n>=2,"decision_eligible":False,
         "reasons":sorted(set([result["score_status"],*reasons]))}
    validate_row(row,{symbol})
    return row

def frozen_members(now):
    scores=load_score_input(SCORES)
    if scores["manifest_sha256"]!=V1_SCORE_SHA or sha256(UNIVERSE.read_bytes()).hexdigest()!=V1_UNIVERSE_SHA:
        raise ValueError("frozen input changed")
    universe=load_universe(UNIVERSE,scores["manifest_sha256"],scores["scores"],at=now)
    members=universe["members"]
    if universe["version"]!=1 or len(members)!=667 or members["SPY"]["issuer_id"] is not None:
        raise ValueError("frozen universe mismatch")
    result={m["issuer_id"]:s for s,m in members.items() if s!="SPY"}
    if len(result)!=666:
        raise ValueError("issuer census mismatch")
    return result

def restore_state(members,today):
    # Last successful main workflow only. If a prior state expired, stop
    # instead of silently starting again at the first issuers.
    from scripts.rotation_day_gate import last_production
    prior=last_production(datetime.now(timezone.utc))
    if prior is None:return {}
    run=prior["id"]
    if type(run) is not int or run<=0:
        raise ValueError("invalid prior run")
    with TemporaryDirectory() as temp:
        subprocess.run(["gh","run","download",str(run),"--repo",REPO,
                        "--name",STATE_ARTIFACT,"--dir",temp],
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=60)
        path=Path(temp)/"state.json"
        if not path.is_file() or path.stat().st_size>150000:
            raise ValueError("prior state missing")
        state=validate_state(json.loads(path.read_bytes()),members,today)
        if state and not any("market_retry" in row for row in state.values()):
            subprocess.run(["gh","run","download",str(run),"--repo",REPO,
                            "--name","rotating-preliminary-v3-derived","--dir",temp],
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=60)
            report_path=Path(temp)/"results.json"
            if not report_path.is_file() or report_path.stat().st_size>2_000_000:
                raise ValueError("legacy report missing")
            report=json.loads(report_path.read_bytes())
            by_symbol={s:c for c,s in members.items()}
            symbols={r["symbol"] for r in report["rows"]}
            if not symbols<=set(by_symbol) or len(symbols)!=BATCH_SIZE:
                raise ValueError("legacy report identities")
            validate_report(report,symbols)
            for row in report["rows"]:
                cik=by_symbol[row["symbol"]]
                if cik not in state:raise ValueError("legacy state binding")
                state[cik]["market_retry"]=bool(set(row["reasons"])&MARKET_RETRY_REASONS)
        return validate_state(state,members,today)

class SecBudget:
    def __init__(self,ua,deadline):
        self.count=0
        self.deadline=deadline
        self.stop=None if ua else "sec_missing_agent"
        self.transports={}
        if ua:
            limiter=RateLimiter(SEC_INTERVAL)
            for accept in ("application/json","text/html"):
                self.transports[accept]=HttpTransport(user_agent=ua,
                    allowed_hosts={"data.sec.gov","www.sec.gov"},timeout=6,budget=6,
                    max_attempts=1,max_bytes=32_000_000,limiter=limiter,accept=accept)
    def get(self,url,accept="application/json"):
        if self.stop:
            return None,self.stop
        if self.count>=MAX_SEC_GET or monotonic()+7>=self.deadline:
            return None,"sec_budget"
        self.count+=1
        try:
            return self.transports[accept].get(url),None
        except ProviderFailure as error:
            code=getattr(error,"http_status",None)
            if code in (401,403,429):
                self.stop="sec_rate_limited" if code==429 else "sec_access_denied"
                return None,self.stop
            return None,"sec_unavailable"
        except (ValueError,OSError,TypeError):
            return None,"sec_invalid"

def compact(fact):
    return {k:getattr(fact,k) for k in ("issuer_id","value","period_start","period_end",
                "currency","accounting_definition","filing_accession","filed_on")}

def financial_inputs(response,cik,symbol,now):
    _,payload=SecCompanyFacts._parse(response,cik)
    taxonomy=payload["facts"].get("us-gaap")
    if not isinstance(taxonomy,dict):
        return None,None,["annual_period_missing"]
    def rows(field):
        v=taxonomy.get(SPECS[field].tag,{}).get("units",{}).get("USD",[])
        return v if isinstance(v,list) else []
    periods=Counter()
    for field in FIELDS:
        if SPECS[field].instant:
            continue
        found=set()
        for x in rows(field):
            try:
                if x.get("form") not in ("10-K","10-K/A"):
                    continue
                s,e,f=map(date.fromisoformat,(x["start"],x["end"],x["filed"]))
                if 350<=(e-s).days<=380 and 0<=(now.date()-e).days<=460 and datetime.combine(f+timedelta(days=1),time(5),timezone.utc)<=now:
                    found.add((s,e))
            except (KeyError,ValueError,TypeError,AttributeError):
                continue
        periods.update(found)
    if not periods:
        return None,None,["annual_period_missing"]
    end=max(e for s,e in periods)
    start,end=max((p for p in periods if p[1]==end),key=lambda p:(periods[p],p[0]))
    def get(field,s,e):
        spec=SPECS[field]
        try:
            req=FactRequest(cik,field,None if spec.instant else s,e,"USD","currency",spec.accounting_definition,now)
            fact=SecCompanyFacts(None)._extract(req,spec.tag,response,payload)
            return compact(fact) if fact else None
        except (ProviderFailure,ValueError,ArithmeticError):
            return None
    facts={k:v for k in FIELDS if (v:=get(k,start,end)) is not None}
    peer=None
    cur=facts.get("revenue")
    if cur and cur["value"]>0:
        prev=set()
        for x in rows("revenue"):
            try:
                if x.get("form") not in ("10-K","10-K/A"):continue
                s,e=map(date.fromisoformat,(x["start"],x["end"]))
                if 350<=(e-s).days<=380 and 350<=(end-e).days<=380 and 1<=(start-e).days<=15:
                    prev.add((s,e))
            except (KeyError,ValueError,TypeError,AttributeError):continue
        if len(prev)==1:
            old=get("revenue",*next(iter(prev)))
            if old and old["value"]>0:
                peer={"symbol":symbol,"status":"review_required","calculations":[
                    {"field":"revenue","value":(cur["value"]-old["value"])/old["value"],"inputs":[cur,old]}]}
    company={"issuer_id":cik,"symbol":symbol,"scope_status":"research_candidate",
             "financial_assessment":{"unresolved_checks":["full_financial_risk_review_not_run"]},
             "fields":[{"query":{"field":k},"state":"collected","fact":v} for k,v in facts.items()]}
    return company,peer,[] if len(facts)==len(FIELDS) else ["annual_fact_missing"]

def market_now():
    return datetime.now(timezone.utc)


def delayed_end(session, now):
    """Freeze the historical SIP boundary once for all pages and splits.
    The same buffer as forward_alpaca.collect_bars protects the delayed feed.
    """
    cutoff = utc(now) - timedelta(minutes=16)
    close = close_for(session)
    if close is None or cutoff < close:
        return None
    day_end = datetime.combine(session, time(23, 59, 59), NY).astimezone(timezone.utc)
    return min(day_end, cutoff)


def market_pages(symbols,session,adjustment,credentials,deadline):
    key,secret=credentials
    if not key or not secret:
        return {},{s:"market_missing_credentials" for s in symbols}
    headers={"APCA-API-KEY-ID":key,"APCA-API-SECRET-KEY":secret,"Accept":"application/json"}
    end = delayed_end(session, market_now())
    if end is None:
        return {}, dict.fromkeys(symbols, "market_unavailable")
    start=session-timedelta(days=365)
    output,errors={},{}
    for i in range(0,len(symbols),25):
        batch=symbols[i:i+25]
        staged={s:{} for s in batch}; volume={s:{} for s in batch}; seen=set()
        query={"symbols":",".join(batch),"timeframe":"1Day","feed":"sip","adjustment":adjustment,
               "start":datetime.combine(start,time.min,NY).isoformat(),
               "end":end.isoformat(),
               "limit":10000,"sort":"asc","asof":session.isoformat(),"currency":"USD"}
        try:
            for _ in range(4):
                if monotonic()+21>=deadline:raise TimeoutError()
                payload=alpaca_fetch(query,headers,20)
                page,token=validate_page(payload,batch,staged,seen,start,session)
                for symbol,series in (payload.get("bars") or {}).items():
                    for bar in series:
                        v=bar["v"]
                        if type(v) is not int or not 0<=v<=10**20:raise ValueError("volume")
                        d=utc(bar["t"]).astimezone(NY).date().isoformat()
                        volume[symbol][d]=v
                for s,series in page.items():staged[s].update(series)
                sleep(0.6)
                if token is None:
                    output.update({s:{d:(Decimal(str(p)),volume[s][d]) for d,p in staged[s].items()} for s in batch})
                    break
                seen.add(token);query["page_token"]=token
            else:raise ValueError("page limit")
        except (HTTPError,URLError,OSError,ValueError,TypeError,KeyError,ArithmeticError) as error:
            for s in batch:errors[s]="runtime_budget" if monotonic()+21>=deadline else "market_unavailable"
            if isinstance(error,HTTPError):
                code=error.code;error.close()
                if code in (401,403,429):
                    errors.update({s:"market_unavailable" for s in symbols[i+25:]})
                    break
    return output,errors

# Rotation-only recovery. Keep market_pages unchanged for learning-v2.
MARKET_RETRY_REASONS=frozenset({"market_unavailable","market_short_history","market_reference_missing","market_missing_credentials"})
RECEIPT_CODES=frozenset({"ok","invalid_bar","invalid_volume","invalid_page","page_limit","transport",
                          "budget","http_error","auth_or_rate_limit","missing_credentials"})
RECEIPT_FIELDS={"adjustment","batch_index","symbols","split_depth","page_index","http_status","error_code"}

def validate_market_receipts(receipts):
    if not isinstance(receipts,list) or len(receipts)>180:
        raise ValueError("receipt count")
    for r in receipts:
        if (not isinstance(r,dict) or set(r)!=RECEIPT_FIELDS or r["adjustment"] not in ("raw","all","split")
                or type(r["batch_index"]) is not int or not 1<=r["batch_index"]<=6
                or type(r["split_depth"]) is not int or not 0<=r["split_depth"]<=5
                or type(r["page_index"]) is not int or not 1<=r["page_index"]<=4
                or (r["http_status"] is not None and (type(r["http_status"]) is not int or not 100<=r["http_status"]<=599))
                or r["error_code"] not in RECEIPT_CODES
                or not isinstance(r["symbols"],list) or not 1<=len(r["symbols"])<=25
                or len(set(r["symbols"]))!=len(r["symbols"])
                or any(not isinstance(x,str) or not SYMBOL.fullmatch(x) for x in r["symbols"])):
            raise ValueError("receipt schema")

def rotation_market_pages(symbols,session,adjustment,credentials,deadline,request=None):
    request=request or alpaca_fetch
    key,secret=credentials
    if not key or not secret:
        return {},dict.fromkeys(symbols,"market_missing_credentials"),[]
    headers={"APCA-API-KEY-ID":key,"APCA-API-SECRET-KEY":secret,"Accept":"application/json"}
    end = delayed_end(session, market_now())
    if end is None:
        return {}, dict.fromkeys(symbols, "market_unavailable"), []
    start=session-timedelta(days=365)
    output,errors,receipts={},{},[]
    attempts=0;blocked=False
    def receipt(batch,index,depth,page,status,code):
        receipts.append({"adjustment":adjustment,"batch_index":index,"symbols":list(batch),
                         "split_depth":depth,"page_index":page,"http_status":status,"error_code":code})
    def scan(batch,index,depth=0):
        nonlocal attempts,blocked
        if blocked:
            errors.update(dict.fromkeys(batch,"market_unavailable"));return
        if attempts>=60 or monotonic()+21>=deadline:
            errors.update(dict.fromkeys(batch,"runtime_budget"));return
        staged={s:{} for s in batch};volume={s:{} for s in batch};seen=set()
        query={"symbols":",".join(batch),"timeframe":"1Day","feed":"sip","adjustment":adjustment,
               "start":datetime.combine(start,time.min,NY).isoformat(),
               "end":end.isoformat(),
               "limit":10000,"sort":"asc","asof":session.isoformat(),"currency":"USD"}
        for page_index in range(1,5):
            if attempts>=60 or monotonic()+21>=deadline:
                errors.update(dict.fromkeys(batch,"runtime_budget"));return
            attempts+=1;status=None;code="transport"
            try:
                payload=request(query,headers,min(20,deadline-monotonic()))
                status=200;code="invalid_page"
                page,token=validate_page(payload,batch,staged,seen,start,session)
                for symbol,series in (payload.get("bars") or {}).items():
                    for bar in series:
                        code="invalid_volume"
                        v=bar["v"]
                        if type(v) is not int or not 0<=v<=10**20:raise ValueError("volume")
                        d=utc(bar["t"]).astimezone(NY).date().isoformat()
                        volume[symbol][d]=v
                for symbol,series in page.items():staged[symbol].update(series)
                if token is None:
                    complete={s:{d:(Decimal(str(p)),volume[s][d]) for d,p in staged[s].items()} for s in batch}
                    receipt(batch,index,depth,page_index,200,"ok")
                    output.update(complete);sleep(0.6);return
                if page_index==4:
                    code="page_limit";raise ValueError("page limit")
                receipt(batch,index,depth,page_index,200,"ok")
                seen.add(token);query["page_token"]=token;sleep(0.6);continue
            except HTTPError as error:
                status=error.code;error.close()
                blocked=status in (401,403,429)
                code="auth_or_rate_limit" if blocked else "http_error"
            except InvalidResponse:
                code="invalid_bar" if code=="invalid_page" else code
            except (URLError,OSError,ValueError,TypeError,KeyError,ArithmeticError,AttributeError):
                pass
            receipt(batch,index,depth,page_index,status,code);sleep(0.6)
            if not blocked and len(batch)>1 and depth<5 and attempts<60 and monotonic()+21<deadline:
                mid=len(batch)//2
                scan(batch[:mid],index,depth+1);scan(batch[mid:],index,depth+1)
            else:
                errors.update(dict.fromkeys(batch,"runtime_budget" if attempts>=60 or monotonic()+21>=deadline else "market_unavailable"))
            return
    for i in range(0,len(symbols),25):
        scan(symbols[i:i+25],i//25+1)
    validate_market_receipts(receipts)
    return output,errors,receipts

def market_history(raw,adjusted,reference,session):
    target=session.isoformat()
    if target not in reference or len(reference)<201 or target!=max(reference):
        return None
    dates=sorted(d for d in reference if d<target)
    if len(dates)<200 or (session-date.fromisoformat(dates[0])).days<300:
        return None
    if target not in raw or target not in adjusted or not set(dates)<=set(raw) or not set(dates)<=set(adjusted):
        return None
    with localcontext() as ctx:
        ctx.prec=80
        returns=[adjusted[b][0]/adjusted[a][0]-1 for a,b in zip(dates,dates[1:])]
        mean=sum(returns)/len(returns)
        variance=sum((x-mean)**2 for x in returns)/(len(returns)-1)
        return {"status":"valid","annualized_sample_volatility":(Decimal(252)*variance).sqrt(),
                "median_63_session_close_times_volume":median([raw[d][0]*raw[d][1] for d in dates[-63:]]),
                "source_url":"https://data.alpaca.markets/v2/stocks/bars"}

def valuation_operand(sec,response,cik,symbol,session,raw,split,reference):
    target=session.isoformat()
    if target not in raw or target not in split:
        return None,"valuation_unverified"
    try:
        shares=disclosed_shares(response,cik=cik,as_of=datetime.now(timezone.utc))
        if shares is None or shares["available_at"]>close_for(session):
            return None,"share_class_unverified"
        start=shares["end"].isoformat()
        if not reference or min(reference)>start:
            return None,"split_basis_unverified"
        dates=[d for d in reference if d>=start]
        if not dates or not all(d in raw and d in split and raw[d][0]==split[d][0] for d in dates):
            return None,"split_basis_unverified"
        metadata,err=sec.get(submissions_url(cik))
        if err:return None,err
        recent=strict_json(metadata.body)["filings"]["recent"]
        indexes=[i for i,a in enumerate(recent["accessionNumber"]) if a==shares["accession"]]
        if len(indexes)!=1:return None,"share_class_unverified"
        doc=recent["primaryDocument"][indexes[0]]
        if not isinstance(doc,str) or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*",doc) or ".." in doc:
            return None,"share_class_unverified"
        url=f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{shares['accession'].replace('-','')}/{doc}"
        filing,err=sec.get(url,"text/html")
        if err:return None,err
        proof=verify_share_class(shares,metadata,filing,symbol=symbol,as_of=datetime.now(timezone.utc))
        return {"price":{"value":raw[target][0],"source":"alpaca_sip_daily"},
                "disclosed_shares":{"value":proof["value"],"source":"sec_edgar"}},None
    except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError,AttributeError,OSError):
        return None,"share_class_unverified"

def run(now,deadline):
    members=frozen_members(now)
    state=restore_state(members,now.date())
    batch=select(members,state)
    symbols=sorted([members[c] for c in batch]+["SPY"])
    session,_=completed_session(now-timedelta(minutes=16))
    credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
    market_deadline=min(deadline-60,monotonic()+480)
    raw,raw_errors,raw_receipts=rotation_market_pages(symbols,session,"raw",credentials,market_deadline)
    adj,adj_errors,adj_receipts=rotation_market_pages(symbols,session,"all",credentials,market_deadline)
    split,split_errors,split_receipts=rotation_market_pages(symbols,session,"split",credentials,market_deadline)
    receipts=raw_receipts+adj_receipts+split_receipts
    validate_market_receipts(receipts)
    print(json.dumps({"rotation_market_receipts":receipts},sort_keys=True,allow_nan=False))
    reference=raw.get("SPY",{})
    ref_valid=bool(reference) and set(reference)==set(adj.get("SPY",{})) and session.isoformat()==max(reference)
    if not ref_valid:reference={}
    sec=SecBudget(os.getenv("SEC_USER_AGENT"),deadline)
    rows=[]
    for cik in batch:
        symbol=members[cik]; reasons=["financial_review_pending"]
        company={"issuer_id":cik,"symbol":symbol,"fields":[],
                 "scope_status":"research_candidate","financial_assessment":{"unresolved_checks":["review_pending"]}}
        peer=None; valuation={}; map_receipts=[]
        if monotonic()+7<deadline:
            response,error=sec.get(companyfacts_url(cik))
            if error:reasons.append(error)
            else:
                try:
                    data,peer,missing,map_receipts=input_map.mapped_inputs(response,cik,symbol,datetime.now(timezone.utc))
                    if data:company=data
                    reasons.extend(missing)
                    val,err=valuation_operand(sec,response,cik,symbol,session,raw.get(symbol,{}),split.get(symbol,{}),reference)
                    if val:valuation["valuation"]=val
                    if err:reasons.append(err)
                except (ProviderFailure,ValueError,KeyError,TypeError,ArithmeticError,AttributeError):
                    reasons.append("sec_invalid")
        else:reasons.append("runtime_budget")
        for errors in (raw_errors,adj_errors,split_errors):
            if symbol in errors:reasons.append(errors[symbol])
        history=market_history(raw.get(symbol,{}),adj.get(symbol,{}),reference,session)
        if history:valuation["history_check"]={"evidence":history}
        else:reasons.append("market_short_history" if reference else "market_reference_missing")
        try:
            result=preliminary_score(company,peer,valuation,model_version=PRELIMINARY_MODEL_VERSION)
            reasons.extend(k+"_missing" for k,v in result["components"].items() if v["score"] is None)
            row=public_row(symbol,result,reasons)
        except (ValueError,TypeError,KeyError,ArithmeticError):
            row=public_row(symbol,None,[*reasons,"sec_invalid"])
        rows.append(input_map.decorate(row,map_receipts))
        prior=state.get(cik,{}).get("score_date")
        state[cik]={"attempt_date":now.date().isoformat(),
                    "score_date":now.date().isoformat() if row["score"] is not None else prior,
                     "market_retry":bool(set(row["reasons"])&MARKET_RETRY_REASONS or any(symbol in e for e in (raw_errors,adj_errors,split_errors)))}
    validate_state(state,members,now.date())
    for row in rows:validate_row(row,set(symbols)-{"SPY"})
    if len(rows)!=len(batch) or {r["symbol"] for r in rows}!={members[c] for c in batch}:
        raise ValueError("row census")
    return rows,state,sec.count,session.isoformat(),ref_valid

REPORT_KEYS=frozenset({"schema","model","session","universe_symbols","equity_issuers",
    "attempted","scored","coverage_pct","sec_get_count","runtime_seconds",
    "benchmark_session_verified","unscored_with_reason","rows"})

def make_report(rows,count,session,reference_ok,elapsed):
    scored=sum(r["score"] is not None for r in rows)
    return {"schema":"rotating-preliminary-v3-derived","model":PRELIMINARY_MODEL_VERSION,
            "session":session,"universe_symbols":667,"equity_issuers":666,"attempted":len(rows),
            "scored":scored,"coverage_pct":round(100*scored/len(rows),2),
            "sec_get_count":count,"runtime_seconds":elapsed,"benchmark_session_verified":reference_ok,
            "unscored_with_reason":sum(r["score"] is None and bool(r["reasons"]) for r in rows),
            "rows":rows}

def validate_report(report,symbols):
    if not isinstance(report,dict) or set(report)!=REPORT_KEYS:
        raise ValueError("report schema")
    rows=report["rows"]
    if (report["schema"]!="rotating-preliminary-v3-derived" or report["model"]!=PRELIMINARY_MODEL_VERSION
            or report["universe_symbols"]!=667 or report["equity_issuers"]!=666
            or not isinstance(rows,list) or not 1<=len(rows)<=BATCH_SIZE
            or not isinstance(report["session"],str) or day(report["session"]).weekday()>4
            or type(report["sec_get_count"]) is not int or not 0<=report["sec_get_count"]<=MAX_SEC_GET
            or type(report["runtime_seconds"]) not in (int,float)
            or not math.isfinite(report["runtime_seconds"]) or not 0<=report["runtime_seconds"]<=RUNTIME_SECONDS
            or type(report["benchmark_session_verified"]) is not bool):
        raise ValueError("report types")
    for row in rows:
        validate_row(row,symbols)
    if len(rows)!=len(symbols) or {r["symbol"] for r in rows}!=symbols:
        raise ValueError("report census")
    if report!=make_report(rows,report["sec_get_count"],report["session"],
                          report["benchmark_session_verified"],report["runtime_seconds"]):
        raise ValueError("report derived fields")

def main():
    started=monotonic()
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main":
        print("L3 blocked: repository or branch");return 1
    try:
        now=datetime.now(timezone.utc)
        rows,state,count,session,reference_ok=run(now,started+RUNTIME_SECONDS)
        elapsed=round(monotonic()-started,3)
        report=make_report(rows,count,session,reference_ok,elapsed)
        symbols={r["symbol"] for r in rows}
        validate_report(report,symbols)
        if len(symbols)!=BATCH_SIZE:
            raise ValueError("production batch census")
        # Exact safe projection is the only artifact content. State has dates/CIKs only.
        root=Path(os.environ["RUNNER_TEMP"])/"rotating-v3"
        root.mkdir(exist_ok=False)
        for filename,value in (("results.json",report),("state.json",state)):
            with (root/filename).open("x",encoding="utf-8") as out:
                json.dump(value,out,ensure_ascii=False,allow_nan=False,sort_keys=True)
        validate_report(json.loads((root/"results.json").read_bytes()),symbols)
        validate_state(json.loads((root/"state.json").read_bytes()),frozen_members(now),now.date())
        print(json.dumps({k:report[k] for k in ("attempted","scored","coverage_pct","sec_get_count",
              "runtime_seconds","unscored_with_reason","benchmark_session_verified")},allow_nan=False))
        return 0
    except Exception:
        # No exception strings, URLs, response snippets or operands.
        print("L3 blocked: input, state, provider or publication validation failed")
        return 1

if __name__=="__main__":
    raise SystemExit(main())
