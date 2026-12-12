"""Independent 100-issuer paper experiment; only hash-bound derived records persist."""
import base64
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import json
import math
import os
import re
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from scripts import learning_v2_model as model
from scripts.rotating_preliminary_v3 import frozen_members, market_pages
from scripts.us_market_data_probe import completed_session
from equity_research.forward_closing import close_for, NY

REPO = "fatalvayn-dot/us-equity-research"
BRANCH = "us-learning-v2-ledger"
EXPERIMENT = "us-learning-v2-100"
SEED = "abd-paper-open-chain-20261212-v2"
COUNT = 100
RULE = "first_close_strictly_after_publication_plus_21_sessions_return_ge_5pct"
COMPARISON = "sonradan tanımlanan karşılaştırma; özgün deneyin parçası değil"
GENESIS = "0"*64
FIELDS = {"symbol","decision","model","reference_session","entry_session","published_at",
          "target_rule","due","reference_available","previous_hash","hash"}
MANIFEST_KEYS = {"experiment","seed","algorithm","published_at","reference_session",
                 "entry_session","due","model","rows","head_hash"}
RESULT_KEYS = {"symbol","due","return_pct","target_pct","result","reason","source",
               "verification","comparison_spy_difference_pct","comparison_label"}
REASONS = {"none","reference_missing","reference_original_missing","entry_or_due_missing",
           "invalid_observation","review_pending","maturity_pending"}
ALGORITHM = "SHA256(seed:symbol:CIK), ascending, symbol tie-break; skip zero observed components and definite exclusions"

def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,
                             allow_nan=False).encode()).hexdigest()

def order(roster):
    return model.sample(roster,len(roster),SEED)

def choose(roster,assess,expected=COUNT):
    selected=[]
    for symbol,cik in roster:
        data=assess(symbol,cik)
        if data is not None:
            selected.append((symbol,*data))
            if len(selected)==expected:return selected
    raise ValueError("insufficient verified preliminary cohort")

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:raise ValueError("invalid day")
    return date.fromisoformat(s)

def build_manifest(selected,published,reference_session,expected=COUNT):
    if published.tzinfo is None:raise ValueError("publication timezone")
    sessions=model.next_sessions(published,22)
    manifest={"experiment":EXPERIMENT,"seed":SEED,"algorithm":ALGORITHM,
              "published_at":published.isoformat(),"reference_session":reference_session,
              "entry_session":sessions[0],"due":sessions[-1],"model":model.VERSION,"rows":[]}
    prev=GENESIS
    for symbol,decision,available in selected:
        row={"symbol":symbol,"decision":decision,"model":model.VERSION,"reference_session":reference_session,
             "entry_session":sessions[0],"published_at":published.isoformat(),"target_rule":RULE,
             "due":sessions[-1],"reference_available":available,"previous_hash":prev}
        row["hash"]=digest(row);prev=row["hash"];manifest["rows"].append(row)
    manifest["head_hash"]=prev
    validate_manifest(manifest,expected=expected)
    return manifest

def validate_manifest(obj,expected=COUNT,members=None):
    if not isinstance(obj,dict) or set(obj)!=MANIFEST_KEYS or obj["experiment"]!=EXPERIMENT or obj["seed"]!=SEED or obj["algorithm"]!=ALGORITHM or obj["model"]!=model.VERSION:
        raise ValueError("manifest schema")
    published=datetime.fromisoformat(obj["published_at"])
    if published.tzinfo is None:raise ValueError("publication")
    sessions=model.next_sessions(published,22)
    if (obj["entry_session"],obj["due"])!=(sessions[0],sessions[-1]) or close_for(day(obj["reference_session"])) is None or close_for(day(obj["reference_session"]))>published:
        raise ValueError("manifest chronology")
    rows=obj["rows"]
    if not isinstance(rows,list) or len(rows)!=expected:raise ValueError("manifest count")
    prev=GENESIS;symbols=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!=FIELDS or row["previous_hash"]!=prev:
            raise ValueError("chain fields")
        if (not isinstance(row["symbol"],str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}",row["symbol"]) or row["symbol"]=="SPY"
                or row["decision"] not in ("İZLE","BEKLE") or type(row["reference_available"]) is not bool or row["target_rule"]!=RULE):
            raise ValueError("decision schema")
        if any(row[k]!=obj[k] for k in ("model","reference_session","entry_session","published_at","due")):
            raise ValueError("decision binding")
        if row["hash"]!=digest({k:v for k,v in row.items() if k!="hash"}):raise ValueError("chain hash")
        prev=row["hash"];symbols.append(row["symbol"])
    if len(set(symbols))!=expected or obj["head_hash"]!=prev:raise ValueError("chain head")
    if members is not None:
        ranked=[s for s,c in order([(s,c) for c,s in members.items()])]
        if not set(symbols)<=set(ranked) or symbols!=sorted(symbols,key=ranked.index):
            raise ValueError("frozen cohort binding")
    return obj

def valid_number(v):
    return isinstance(v,Decimal) and v.is_finite() and v>0

def evaluate_result(row,raw,split,now,spy_return):
    result={"symbol":row["symbol"],"due":row["due"],"return_pct":None,"target_pct":5,
            "result":"BEKLEME","reason":"maturity_pending","source":"alpaca_sip_daily",
            "verification":"BEKLEME","comparison_spy_difference_pct":None,"comparison_label":COMPARISON}
    if now<close_for(day(row["due"]))+timedelta(minutes=16):return result
    if not row["reference_available"]:
        result["reason"]="reference_original_missing";return result
    reference=raw.get(row["reference_session"])
    if not valid_number(reference):
        result["reason"]="reference_missing";return result
    entry,end=split.get(row["entry_session"]),split.get(row["due"])
    if not valid_number(entry) or not valid_number(end):
        result["reason"]="entry_or_due_missing";return result
    # The original function does not use the old raw reference as the entry.
    # Its target_price field is a non-null reference marker; the hit hurdle
    # is actually the first post-publication adjusted close times 1.05.
    legacy={"target_check_date":row["due"],"entry_session":row["entry_session"],
            "date":row["published_at"],"target_price":str(reference*Decimal("1.05"))}
    observations={k:{"session":d,"value":str(v),"source":"alpaca_sip_daily",
                    "basis":"same_split_adjusted_basis"} for k,d,v in
                  (("entry",row["entry_session"],entry),("target",row["due"],end))}
    checked=model.evaluate(legacy,observations,now)
    if checked.get("status")!="vade_kontrol_edildi":
        result["reason"]="invalid_observation";return result
    ret=(end/entry-1)*100
    result.update(return_pct=round(float(ret),6),result="DOĞRU" if checked["hit"] else "YANLIŞ",
                  reason="none" if checked["hit"] else "review_pending",verification="DOĞRULANDI",
                  comparison_spy_difference_pct=round(float(ret-spy_return),6) if spy_return is not None else None)
    return result

def validate_result(row,symbols):
    if not isinstance(row,dict) or set(row)!=RESULT_KEYS or row["symbol"] not in symbols or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}",row["symbol"]):
        raise ValueError("result schema")
    day(row["due"])
    if (type(row["target_pct"]) is not int or row["target_pct"]!=5 or row["source"]!="alpaca_sip_daily"
            or row["comparison_label"]!=COMPARISON or row["reason"] not in REASONS
            or row["result"] not in ("DOĞRU","YANLIŞ","BEKLEME") or row["verification"] not in ("DOĞRULANDI","BEKLEME")):
        raise ValueError("result values")
    for k in ("return_pct","comparison_spy_difference_pct"):
        v=row[k]
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v)):raise ValueError("derived percent")
    if row["result"]=="BEKLEME":
        if row["return_pct"] is not None or row["comparison_spy_difference_pct"] is not None or row["verification"]!="BEKLEME" or row["reason"] in ("none","review_pending"):
            raise ValueError("unverified outcome")
    else:
        if row["return_pct"] is None or row["return_pct"] < -100 or row["verification"]!="DOĞRULANDI":
            raise ValueError("verified outcome")
        if row["reason"]!=("none" if row["result"]=="DOĞRU" else "review_pending"):raise ValueError("result reason")
        if (row["result"]=="DOĞRU" and row["return_pct"]<5) or (row["result"]=="YANLIŞ" and row["return_pct"]>5):
            raise ValueError("target mismatch")
    return row

def can_finalize(existing,complete,deadline):
    return not existing and (complete or deadline)

class Ledger:
    """Only fixed derived JSON paths on an independent branch; create-only results."""
    def __init__(self,token):
        if not token:raise ValueError("missing ledger token")
        self.headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
                      "X-GitHub-Api-Version":"2022-11-28","User-Agent":"us-learning-v2"}
    def api(self,path,method="GET",payload=None,missing=False):
        req=Request("https://api.github.com/repos/"+REPO+path,method=method,
                    headers={**self.headers,"Content-Type":"application/json"},
                    data=None if payload is None else json.dumps(payload,allow_nan=False).encode())
        try:
            with build_opener(model.NoRedirect()).open(req,timeout=20) as r:
                b=r.read(2_000_001)
                if len(b)>2_000_000:raise ValueError("ledger response size")
                return json.loads(b)
        except HTTPError as e:
            status=e.code;e.close()
            if status==404 and missing:return None
            raise ValueError("ledger HTTP failure") from None
    def read(self,name):
        if name not in ("manifest","results"):raise ValueError("path")
        obj=self.api("/contents/learning-v2/"+name+".json?ref="+BRANCH,missing=True)
        if obj is None:return None
        if obj.get("encoding")!="base64":raise ValueError("ledger encoding")
        return json.loads(base64.b64decode(obj["content"]))
    def ensure_branch(self):
        if self.api("/git/ref/heads/"+BRANCH,missing=True) is None:
            sha=os.getenv("GITHUB_SHA","")
            if not re.fullmatch(r"[0-9a-f]{40}",sha):raise ValueError("base commit")
            self.api("/git/refs","POST",{"ref":"refs/heads/"+BRANCH,"sha":sha})
    def write_once(self,name,obj):
        if name not in ("manifest","results"):raise ValueError("path")
        # No SHA passed: GitHub refuses overwriting an existing file even if a
        # second runner raced. Concurrency serializes the workflow as well.
        if self.read(name) is not None:raise ValueError("immutable ledger entry")
        content=base64.b64encode(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).decode()
        self.api("/contents/learning-v2/"+name+".json","PUT",
                 {"branch":BRANCH,"message":"Record derived learning v2 "+name,"content":content})
        if self.read(name)!=obj:raise ValueError("ledger readback mismatch")

def start(ledger,now,deadline):
    if ledger.read("manifest") is not None or ledger.read("results") is not None:
        print("Learning v2 already started");return
    members=frozen_members(now);roster=order([(s,c) for c,s in members.items()])
    session,_=completed_session(now-timedelta(minutes=16));reference=session.isoformat()
    ua=os.getenv("SEC_USER_AGENT")
    if not ua:raise ValueError("SEC identity missing")
    prices={};errors=Counter();selected=[]
    original_sec=model.sec;budget=0;stopped=False
    def bounded(url,headers):
        nonlocal budget,stopped
        if stopped or budget+2>501 or monotonic()+30>=deadline:
            return None,"sec_budget",model.stamp()
        budget+=2 # conservative bound: original helper may retry once
        j,e,t=original_sec(url,headers)
        if e in ("HTTP_401","HTTP_403","HTTP_429"):stopped=True
        return j,e,t
    model.sec=bounded
    try:
        for off in range(0,len(roster),25):
            if monotonic()+30>=deadline or stopped or budget+2>501:break
            block=roster[off:off+25]
            prices,market_error=model.market([s for s,c in block],reference)
            for symbol,cik in block:
                if monotonic()+30>=deadline or stopped or budget+2>501:break
                cells,err,excluded,_=model.fiscal(cik,symbol,reference,{"User-Agent":ua})
                if excluded:errors["definite_exclusion"]+=1;continue
                if symbol in prices:cells["price"]=prices[symbol]
                score=model.score(cells,symbol)
                if score["observed_components"]==0:
                    errors["no_observed_component"]+=1;continue
                # The decision function is reused without retaining its price fields.
                p=datetime.now(timezone.utc);sessions=model.next_sessions(p,22)
                decision=model.decision(symbol,cells,score,p,sessions[0],sessions[-1])
                selected.append((symbol,decision["suggestion"],decision["price"] is not None))
                if len(selected)==COUNT:break
            if len(selected)==COUNT:break
    finally:model.sec=original_sec
    if len(selected)!=COUNT:
        print(json.dumps({"selected_count":len(selected),"skipped":dict(errors),"status":"insufficient_cohort"}))
        raise ValueError("selection incomplete")
    published=datetime.now(timezone.utc)
    manifest=build_manifest(selected,published,reference)
    validate_manifest(manifest,members=members)
    if close_for(day(manifest["entry_session"]))-published<timedelta(minutes=5):raise ValueError("publication near close")
    ledger.ensure_branch()
    ledger.write_once("manifest",manifest)
    print(json.dumps({"status":"started","decisions":len(selected),"due":manifest["due"],
                      "entry_session":manifest["entry_session"],"head_hash":manifest["head_hash"],
                      "skipped":dict(errors)},ensure_ascii=False))

def finalize(ledger,now,deadline):
    manifest=ledger.read("manifest")
    if manifest is None:print("Learning v2 has not started");return
    validate_manifest(manifest,members=frozen_members(now))
    if ledger.read("results") is not None:print("Learning v2 already finalized");return
    due=day(manifest["due"])
    if now<close_for(due)+timedelta(minutes=16):print("Learning v2 maturity pending");return
    symbols=sorted([r["symbol"] for r in manifest["rows"]]+["SPY"])
    credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
    raw={}
    for i in range(0,len(symbols),25):
        if monotonic()+20>=deadline:break
        bars,_=model.market(symbols[i:i+25],manifest["reference_session"])
        for s,b in bars.items():raw[s]={manifest["reference_session"]:Decimal(b["value"])}
    adjusted,_=market_pages(symbols,due,"split",credentials,min(deadline-30,monotonic()+480))
    split={s:{d:p for d,(p,v) in series.items()} for s,series in adjusted.items()}
    spy=split.get("SPY",{});entry=spy.get(manifest["entry_session"]);end=spy.get(manifest["due"])
    spy_return=(end/entry-1)*100 if valid_number(entry) and valid_number(end) else None
    rows=[evaluate_result(r,raw.get(r["symbol"],{}),split.get(r["symbol"],{}),now,spy_return) for r in manifest["rows"]]
    allowed=set(symbols)-{"SPY"}
    for row in rows:validate_result(row,allowed)
    if {r["symbol"] for r in rows}!=allowed or len(rows)!=COUNT:raise ValueError("result census")
    missing=Counter(r["reason"] for r in rows if r["verification"]!="DOĞRULANDI")
    final=can_finalize(False,not missing and spy_return is not None,now.date()>=due+timedelta(days=7))
    if not final:
        print(json.dumps({"status":"retry_pending","missing":dict(missing),"benchmark_verified":spy_return is not None}));return
    result={"experiment":EXPERIMENT,"decision_head_hash":manifest["head_hash"],
            "rows":rows,"comparison_label":COMPARISON}
    ledger.write_once("results",result)
    print(json.dumps({"status":"finalized","rows":len(rows),"missing":dict(missing),
                      "benchmark_verified":spy_return is not None}))

def main():
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main":
        print("Learning v2 blocked: repository or branch");return 1
    op=os.getenv("LEARNING_OPERATION")
    try:
        now=datetime.now(timezone.utc);deadline=monotonic()+3300
        ledger=Ledger(os.getenv("GH_TOKEN"))
        if op=="start" and os.getenv("GITHUB_EVENT_NAME")=="workflow_dispatch":start(ledger,now,deadline)
        elif op=="check":finalize(ledger,now,deadline)
        else:raise ValueError("operation")
        return 0
    except Exception:
        print("Learning v2 blocked: validation, budget or provider failure")
        return 1

if __name__=="__main__":raise SystemExit(main())
