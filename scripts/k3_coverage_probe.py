"""K3 coverage-only probe. Raw provider responses exist only in process memory.

This is not a backtest, source-operand audit, account-plan detector, or
authorization to trade or calculate historical V1 performance.
"""
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

from equity_research.transport import strict_json

ROOT=Path(__file__).resolve().parents[1]
START=date(2019,1,1)
END=date(2026,12,16)
NY=ZoneInfo("America/New_York")
UTC=timezone.utc
ROSTER_PATH=ROOT/"data/analyst/us-forward-universe-history.json"
ROSTER_SHA="84cb7a7078655db6c35282c9d87655597a40fc91849ffd8eec78e3c46451a978"
SCORE_SHA="975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be"
DRAFT_SHA="fd7e8552bfa7bad878c9474d69276e078fb830f06c58a32982ad749cadebd78b"
MARKET_URL="https://data.alpaca.markets/v2/stocks/bars"
SEC_URL="https://data.sec.gov/submissions/"
SYMBOL=re.compile(r"[A-Z0-9][A-Z0-9.-]{0,14}")
CIK=re.compile(r"[0-9]{10}")
ACCESSION=re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")
CODES=frozenset(("access_denied","request_rejected","rate_limited","transport_error",
    "invalid_metadata","pagination_incomplete","budget_exhausted","missing_secret","delay_window"))
MAX_DAYS=(END-START).days+1
MAX_SEC_ROWS=100000
MAX_BODY=16_000_000

class ProbeError(Exception):
    def __init__(self,code):
        self.code=code if code in CODES else "invalid_metadata"
        super().__init__(self.code)

def check(condition,code="invalid_metadata"):
    if not condition:raise ProbeError(code)

def is_count(n,max_value):
    return type(n) is int and 0<=n<=max_value

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")

def as_day(value):
    check(isinstance(value,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",value))
    try:return date.fromisoformat(value)
    except ValueError:raise ProbeError("invalid_metadata") from None

def timestamp(value):
    if not isinstance(value,str) or "T" not in value or len(value)>50:return None
    try:
        dt=datetime.fromisoformat(value.replace("Z","+00:00"))
        return dt if dt.tzinfo is not None and dt.utcoffset() is not None else None
    except (ValueError,OverflowError):return None

def load_roster():
    raw=ROSTER_PATH.read_bytes()
    check(sha256(raw).hexdigest()==ROSTER_SHA)
    history=json.loads(raw)
    versions=history["versions"]
    check(history["schema"]=="us-forward-universe-history-v1" and len(versions)==1)
    v=versions[0]
    check(v["version"]==1 and v["manifest_sha256"]==SCORE_SHA and not v["removed"])
    roster={}
    for row in v["added"]:
        check(isinstance(row,list) and len(row) in (2,3))
        s,c=row[:2]
        check(isinstance(s,str) and SYMBOL.fullmatch(s) and s not in roster)
        check((s=="SPY" and c is None) or
              (s!="SPY" and isinstance(c,str) and CIK.fullmatch(c) and int(c)>0))
        roster[s]=c
    check(len(roster)==667 and roster.get("SPY","missing") is None and
          len({c for c in roster.values() if c is not None})==666)
    return roster

def approved_calendar():
    doc=(ROOT/"docs/operations/K3_PRE_RUN_RECEIPT_DRAFT.md").read_text(encoding="utf-8")
    receipt=json.loads(doc.split("\x60\x60\x60json\n",1)[1].split("\n\x60\x60\x60",1)[0])
    declared=receipt.pop("receipt_sha256")
    check(declared==DRAFT_SHA and sha256(canonical(receipt)).hexdigest()==DRAFT_SHA)
    check(receipt["real_run_authorized"] is False and receipt["source_scope"]["feed"]=="sip"
          and receipt["source_scope"]["probe_start"]==START.isoformat()
          and receipt["source_scope"]["probe_end"]==END.isoformat()
          and receipt["universe_sha256"]==ROSTER_SHA)
    c=receipt["calendar"]
    excluded=set(c["excluded_weekdays"])
    cal=[d.isoformat() for i in range(MAX_DAYS) if
         (d:=START+timedelta(days=i)).weekday()<5 and d.isoformat() not in excluded]
    check(len(cal)==c["session_count"] and sha256(canonical(cal)).hexdigest()==c["calendar_sha256"])
    return frozenset(cal)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def urlopen_safe(url,headers,timeout):
    return build_opener(NoRedirect()).open(Request(url,headers=headers,method="GET"),timeout=timeout)

class MemoryClient:
    """Bounded GET; never surface body, headers, URL, token or exception prose."""
    def __init__(self,provider,headers,deadline):
        check(provider in ("alpaca","sec"))
        self.provider=provider
        self.headers={**headers,"Accept":"application/json","Accept-Encoding":"identity"}
        self.deadline=deadline
        self.next_at=0.
        self.interval=.6 if provider=="alpaca" else .3
    def wait(self,seconds):
        remaining=self.deadline-monotonic()
        if remaining<=seconds:raise ProbeError("budget_exhausted")
        if seconds>0:sleep(seconds)
    def __call__(self,url):
        try:
            p=urlsplit(url)
            check(p.scheme=="https" and p.port in (None,443) and not p.username and not p.password and not p.fragment)
            check((self.provider=="alpaca" and p.hostname=="data.alpaca.markets" and p.path=="/v2/stocks/bars") or
                  (self.provider=="sec" and p.hostname=="data.sec.gov" and
                   re.fullmatch(r"/submissions/CIK[0-9]{10}(?:-submissions-[0-9]+)?\.json",p.path) and not p.query))
        except (ValueError,TypeError):raise ProbeError("invalid_metadata") from None
        for attempt in range(3):
            self.wait(max(0.,self.next_at-monotonic()))
            self.next_at=monotonic()+self.interval
            remaining=self.deadline-monotonic()
            if remaining<=0:raise ProbeError("budget_exhausted")
            delay=float(2**attempt)
            try:
                with urlopen_safe(url,self.headers,min(15.,remaining)) as response:
                    check(response.status==200 and response.geturl()==url)
                    check(response.headers.get("Content-Encoding","identity").lower()=="identity")
                    length=response.headers.get("Content-Length")
                    if length is not None:check(length.isascii() and length.isdigit() and int(length)<=MAX_BODY)
                    chunks=[];size=0
                    while True:
                        if monotonic()>=self.deadline:raise ProbeError("budget_exhausted")
                        chunk=response.read1(min(65536,MAX_BODY-size+1))
                        if not chunk:break
                        size+=len(chunk);check(size<=MAX_BODY)
                        chunks.append(chunk)
                    if length is not None:check(size==int(length))
                    try:return strict_json(b"".join(chunks))
                    except Exception:raise ProbeError("invalid_metadata") from None
            except ProbeError:raise
            except HTTPError as exc:
                status=exc.code
                retry=exc.headers.get("Retry-After") if exc.headers else None
                exc.close()
                if status in (401,403):raise ProbeError("access_denied") from None
                if status in (400,404,422):raise ProbeError("request_rejected") from None
                if status not in (408,429,500,502,503,504):raise ProbeError("transport_error") from None
                code="rate_limited" if status==429 else "transport_error"
                if retry:
                    try:
                        seconds=float(int(retry)) if retry.isascii() and retry.isdigit() else (
                            parsedate_to_datetime(retry)-datetime.now(UTC)).total_seconds()
                        delay=max(delay,seconds)
                    except (ValueError,TypeError,OverflowError):pass
            except (URLError,OSError,TimeoutError,HTTPException):
                code="transport_error"
            except Exception:raise ProbeError("transport_error") from None
            if attempt==2:raise ProbeError(code) from None
            self.wait(delay)
        raise ProbeError("transport_error")

def market_query(symbols,token):
    check(isinstance(symbols,(tuple,list)) and 1<=len(symbols)<=20 and
          all(isinstance(s,str) and SYMBOL.fullmatch(s) for s in symbols) and len(set(symbols))==len(symbols))
    begin=datetime.combine(START,time.min,NY).astimezone(UTC)
    finish=datetime.combine(END+timedelta(days=1),time.min,NY).astimezone(UTC)-timedelta(seconds=1)
    q={"symbols":",".join(symbols),"timeframe":"1Day","feed":"sip","adjustment":"raw",
       "start":begin.isoformat(),"end":finish.isoformat(),"limit":10000}
    if token is not None:q["page_token"]=token
    return q

def market_failure(code):
    check(code in CODES)
    return {"status":"unmeasured","bar_count":None,"first_session":None,"last_session":None,"error_code":code}

def market_batch(symbols,request,calendar=None):
    market_query(symbols,None)
    dates={s:set() for s in symbols};seen=set();token=None
    for _ in range(200):
        payload=request(market_query(symbols,token))
        check(isinstance(payload,dict) and isinstance(payload.get("bars"),dict) and
              "next_page_token" in payload and "error" not in payload)
        bars=payload["bars"]
        check(set(bars)<=set(dates))
        for s,series in bars.items():
            check(isinstance(series,list))
            for bar in series:
                check(isinstance(bar,dict))
                stamp=timestamp(bar.get("t"));check(stamp is not None)
                local=stamp.astimezone(NY);d=local.date();key=d.isoformat()
                check(local.time()==time.min and START<=d<=END and d.weekday()<5 and
                      (calendar is None or key in calendar) and key not in dates[s])
                dates[s].add(key)
        token=payload["next_page_token"]
        # No market operands retained between page requests.
        del payload,bars
        if token is None:
            return {s:{"status":"complete","bar_count":len(ds),
                       "first_session":min(ds) if ds else None,"last_session":max(ds) if ds else None,
                       "error_code":None} for s,ds in dates.items()}
        check(isinstance(token,str) and 0<len(token)<=4096 and token not in seen,"pagination_incomplete")
        seen.add(token)
    raise ProbeError("pagination_incomplete")

def sec_failure(code):
    check(code is None or code in CODES)
    return {"status":"not_applicable" if code is None else "unmeasured","filing_count":None,
            "annual_count":None,"quarterly_count":None,"amendment_count":None,
            "acceptance_count":None,"acceptance_pct":None,"error_code":code}

def percentage(n,d):
    return round(100*n/d,6) if d else None

def read_filing_columns(columns,seen):
    check(isinstance(columns,dict))
    fields=("accessionNumber","form","filingDate")
    check(all(isinstance(columns.get(k),list) for k in fields))
    n=len(columns[fields[0]])
    check(n<=MAX_SEC_ROWS and all(len(columns[k])==n for k in fields))
    accepted=columns.get("acceptanceDateTime")
    if accepted is None:accepted=[None]*n
    check(isinstance(accepted,list) and len(accepted)==n)
    for i in range(n):
        accession,form,filed=(columns[k][i] for k in fields)
        check(isinstance(form,str))
        if form not in ("10-K","10-Q","10-K/A","10-Q/A"):continue
        day=as_day(filed)
        if not START<=day<=END:continue
        check(isinstance(accession,str) and ACCESSION.fullmatch(accession))
        dt=timestamp(accepted[i])
        # Count valid timezone-aware timestamp presence, not its PIT usability.
        record=(form,day.isoformat(),dt.astimezone(UTC).isoformat() if dt is not None else None)
        check(accession not in seen or seen[accession]==record)
        seen[accession]=record
        check(len(seen)<=MAX_SEC_ROWS)

def sec_issuer(cik,request):
    check(isinstance(cik,str) and CIK.fullmatch(cik) and int(cik)>0)
    p=request("CIK"+cik+".json")
    check(isinstance(p,dict))
    raw_cik=p.get("cik")
    check(type(raw_cik) in (str,int) and re.fullmatch(r"[0-9]{1,10}",str(raw_cik)) and str(raw_cik).zfill(10)==cik)
    filings=p.get("filings");check(isinstance(filings,dict))
    older=filings.get("files");check(isinstance(older,list) and len(older)<=200)
    seen={};read_filing_columns(filings.get("recent"),seen)
    names=set();selected=[]
    for row in older:
        check(isinstance(row,dict));name=row.get("name")
        check(isinstance(name,str) and re.fullmatch(r"CIK"+cik+r"-submissions-[0-9]+\.json",name)
              and name not in names)
        names.add(name)
        first=as_day(row.get("filingFrom"));last=as_day(row.get("filingTo"))
        check(first<=last)
        if first<=END and last>=START:selected.append(name)
    del p,filings,older
    for name in selected:
        # Older submission pages expose the same columnar arrays at the root.
        read_filing_columns(request(name),seen)
    annual=sum(f=="10-K" for f,d,t in seen.values())
    quarterly=sum(f=="10-Q" for f,d,t in seen.values())
    amendments=sum(f.endswith("/A") for f,d,t in seen.values())
    acceptance=sum(f in ("10-K","10-Q") and t is not None for f,d,t in seen.values())
    total=annual+quarterly
    return {"status":"complete","filing_count":total,"annual_count":annual,
            "quarterly_count":quarterly,"amendment_count":amendments,
            "acceptance_count":acceptance,"acceptance_pct":percentage(acceptance,total),"error_code":None}

def validate_market(row):
    check(isinstance(row,dict) and set(row)=={"status","bar_count","first_session","last_session","error_code"})
    if row["status"]=="unmeasured":
        check(row["error_code"] in CODES and row==market_failure(row["error_code"]))
        return
    check(row["status"]=="complete" and row["error_code"] is None and is_count(row["bar_count"],MAX_DAYS))
    if row["bar_count"]==0:
        check(row["first_session"] is None and row["last_session"] is None)
    else:
        a=as_day(row["first_session"]);b=as_day(row["last_session"])
        check(START<=a<=b<=END and a.weekday()<5 and b.weekday()<5 and
              row["bar_count"]<=(b-a).days+1 and (row["bar_count"]!=1 or a==b))

def validate_sec(row,applicable):
    check(isinstance(row,dict) and set(row)==set(sec_failure(None)))
    if not applicable:
        check(row==sec_failure(None));return
    if row["status"]=="unmeasured":
        check(row["error_code"] in CODES and row==sec_failure(row["error_code"]));return
    check(row["status"]=="complete" and row["error_code"] is None)
    check(all(is_count(row[k],MAX_SEC_ROWS) for k in
        ("filing_count","annual_count","quarterly_count","amendment_count","acceptance_count")))
    check(row["annual_count"]+row["quarterly_count"]==row["filing_count"] and
          row["acceptance_count"]<=row["filing_count"])
    expected=percentage(row["acceptance_count"],row["filing_count"])
    check((expected is None and row["acceptance_pct"] is None) or
          (type(row["acceptance_pct"]) in (int,float) and row["acceptance_pct"]==expected))

def build_report(roster,market,sec):
    check(set(roster)==set(market)==set(sec) and 1<=len(roster)<=667 and "SPY" in roster and roster["SPY"] is None)
    rows=[]
    for s in sorted(roster):
        check(isinstance(s,str) and SYMBOL.fullmatch(s))
        validate_market(market[s]);validate_sec(sec[s],s!="SPY")
        rows.append({"symbol":s,"market":market[s],"sec":sec[s]})
    mc=[r["market"] for r in rows if r["market"]["status"]=="complete"]
    sc=[r["sec"] for r in rows if r["sec"]["status"]=="complete"]
    issuer_count=len(roster)-1
    filings=sum(x["filing_count"] for x in sc)
    acceptance=sum(x["acceptance_count"] for x in sc)
    days=[x for x in mc if x["bar_count"]]
    return {"schema":"k3-coverage-counts-v1","feed":"sip","scope_start":START.isoformat(),
            "scope_end":END.isoformat(),"receipt_sha256":DRAFT_SHA,"universe_sha256":ROSTER_SHA,
            "real_run_authorized":False,"rows":rows,
            "summary":{"symbol_count":len(roster),"issuer_count":issuer_count,
               "market_complete_count":len(mc),"market_unmeasured_count":len(roster)-len(mc),
               "market_complete_pct":percentage(len(mc),len(roster)),
               "market_nonempty_count":len(days),
               "observed_bar_count":sum(x["bar_count"] for x in mc),
               "first_observed_session":min((x["first_session"] for x in days),default=None),
               "last_observed_session":max((x["last_session"] for x in days),default=None),
               "sec_complete_count":len(sc),"sec_unmeasured_count":issuer_count-len(sc),
               "sec_complete_pct":percentage(len(sc),issuer_count),
               "sec_observed_filing_count":filings,"sec_observed_acceptance_count":acceptance,
               "sec_observed_annual_count":sum(x["annual_count"] for x in sc),
               "sec_observed_quarterly_count":sum(x["quarterly_count"] for x in sc),
               "sec_observed_amendment_count":sum(x["amendment_count"] for x in sc),
               "sec_acceptance_pct":percentage(acceptance,filings)}}

def serialize_report(report,roster):
    # Exact schema and value-domain checks; recompute the aggregate from the
    # complete roster. No pass-through unknown nested fields or free text.
    check(isinstance(report,dict) and isinstance(report.get("rows"),list))
    market={};sec={}
    for row in report["rows"]:
        check(isinstance(row,dict) and set(row)=={"symbol","market","sec"})
        s=row["symbol"];check(isinstance(s,str) and s in roster and s not in market)
        market[s]=row["market"];sec[s]=row["sec"]
    expected=build_report(roster,market,sec)
    check(canonical(report)==canonical(expected))
    return canonical(expected).decode("utf-8")+"\n"

def collect_market(roster,calendar,request,initial_error=None):
    out={}
    global_error=initial_error
    def batch(symbols):
        nonlocal global_error
        if global_error:
            out.update({s:market_failure(global_error) for s in symbols});return
        try:out.update(market_batch(symbols,request,calendar))
        except ProbeError as e:
            if e.code=="request_rejected" and len(symbols)>1:
                middle=len(symbols)//2
                batch(symbols[:middle]);batch(symbols[middle:]);return
            if e.code in ("access_denied","budget_exhausted","rate_limited"):global_error=e.code
            out.update({s:market_failure(e.code) for s in symbols})
    symbols=sorted(roster)
    for i in range(0,len(symbols),20):batch(symbols[i:i+20])
    return out

def collect_sec(roster,request,initial_error=None):
    out={};global_error=initial_error
    for s,cik in sorted(roster.items()):
        if cik is None:out[s]=sec_failure(None);continue
        if global_error:out[s]=sec_failure(global_error);continue
        try:out[s]=sec_issuer(cik,request)
        except ProbeError as e:
            if e.code in ("access_denied","budget_exhausted","rate_limited"):global_error=e.code
            out[s]=sec_failure(e.code)
    return out

def main():
    try:
        # No CLI flags, alternate feeds, date overrides or execution paths.
        check(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_EVENT_NAME")=="workflow_dispatch"
              and os.getenv("GITHUB_REF")=="refs/heads/main" and
              os.getenv("GITHUB_REPOSITORY")=="fatalvayn-dot/us-equity-research" and
              os.getenv("GITHUB_WORKFLOW")=="K3 coverage probe (counts only)" and
              os.getenv("K3_COVERAGE_APPROVAL")=="coverage_only")
        roster=load_roster();cal=approved_calendar()
        runner=Path(os.environ["RUNNER_TEMP"])
        check(runner.is_absolute() and runner.is_dir())
        output=runner/"k3-coverage-counts.json"
        check(not output.exists())
        key=os.getenv("ALPACA_API_KEY_ID");secret=os.getenv("ALPACA_API_SECRET_KEY")
        market_error=None if key and secret else "missing_secret"
        # Explicitly honor historical SIP delay even for an unknown account tier.
        finish=datetime.combine(END+timedelta(days=1),time.min,NY).astimezone(UTC)-timedelta(seconds=1)
        if finish>datetime.now(UTC)-timedelta(minutes=16):market_error="delay_window"
        alpaca=MemoryClient("alpaca",{"User-Agent":"K3-Coverage-Only","APCA-API-KEY-ID":key or "",
                                   "APCA-API-SECRET-KEY":secret or ""},monotonic()+2400)
        market=collect_market(roster,cal,lambda q:alpaca(MARKET_URL+"?"+urlencode(q)),market_error)
        agent=os.getenv("SEC_USER_AGENT")
        sec_error=None if agent and all(32<=ord(c)<=126 for c in agent) else "missing_secret"
        sec_client=MemoryClient("sec",{"User-Agent":agent or "unconfigured"},monotonic()+2400)
        sec=collect_sec(roster,lambda name:sec_client(SEC_URL+name),sec_error)
        report=build_report(roster,market,sec)
        encoded=serialize_report(report,roster)
        # Only a fully validated derived projection may reach this file.
        with output.open("x",encoding="utf-8",newline="\n") as f:f.write(encoded)
        print("K3 coverage counts validated; no backtest authorized.")
        return 0
    except Exception:
        # No traceback, request data, provider body, or secret may reach logs.
        print("K3 coverage probe stopped: fixed safety gate or internal error.")
        return 1

if __name__=="__main__":raise SystemExit(main())
