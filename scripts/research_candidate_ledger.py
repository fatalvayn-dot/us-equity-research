"""Independent prospective candidate/control experiment. Derived data only."""
from collections import Counter
from datetime import datetime,date,timedelta,timezone
from decimal import Decimal,localcontext
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile
import json,math,os,re

from scripts import rotating_preliminary_v3 as r
from scripts import learning_v2_model as model
from scripts import score_ledger as source
from scripts import report_day_gate as gate
from equity_research.sector_policy import definite_primary_activity_exclusion

BRANCH="us-research-candidate-ledger"
WORKFLOW=".github/workflows/research-candidate-ledger.yml"
INPUT_SCHEMA="research-candidate-input-v1"
SCHEMA="research-candidate-ledger-v1"
POLICY="candidate-control-21-spy-v1"
SEED="research-candidate-control-v1"
TYPES=("aday","kontrol")
PARTICIPATION={"UYGUNSUZ","ÖN UYGUN","BELİRSİZ"}
SCOPES={"daily","full","daily_incomplete","full_incomplete"}
MAPS={"literal-v3-legacy","sec-annual-input-map-v1"}
GENESIS="0"*64
POOL_KEYS={"symbol","issuer_id","score","confidence","coverage_pct","fcf_percentile","participation","model","map_version","score_session"}
INPUT_KEYS={"schema","generated_at","report_sha256","reference_session","percentile_scope","scored_universe","daily_scored","ranked","pool"}
RECORD_KEYS=POOL_KEYS|{"record_type","decision","daily_sequence","record_day","scored_universe","daily_scored","reference_session","entry_session","due_session","published_at","report_generated_at","report_sha256","report_run_id","percentile_scope","policy","previous_hash","hash"}
RESULT_KEYS={"symbol","issuer_id","record_type","decision_hash","due_session","evaluated_at","absolute_return_pct","relative_return_pct","primary_hit","secondary_hit","reason","verification"}
EVENT_KEYS={"schema","sequence","kind","created_at","report","previous_hash","rows","hash"}
RESULT_REASONS={"verified","entry_or_due_missing","benchmark_missing","invalid_observation"}
EVENT_FILE=re.compile(r"([0-9]{12})\.json")
HEX=source.HEX
day=source.day
stamp=source.stamp
digest=source.digest

def number(value,low=0,high=100):
    return type(value) in (int,float) and math.isfinite(value) and low<=value<=high

def validate_pool(row,members):
    if set(row)!=POOL_KEYS or not isinstance(row["symbol"],str) or not r.SYMBOL.fullmatch(row["symbol"]) or members.get(row["issuer_id"])!=row["symbol"]:
        raise ValueError("pool identity")
    if not number(row["score"]) or not number(row["coverage_pct"]) or row["confidence"] not in ("Düşük","Orta","Yüksek") or row["participation"] not in PARTICIPATION:
        raise ValueError("pool score")
    if row["fcf_percentile"] is not None and not number(row["fcf_percentile"]):raise ValueError("percentile")
    if row["model"]!=r.PRELIMINARY_MODEL_VERSION or row["map_version"] not in MAPS:raise ValueError("model version")
    day(row["score_session"])

def validate_input(obj,members):
    if set(obj)!=INPUT_KEYS or obj["schema"]!=INPUT_SCHEMA or not HEX.fullmatch(obj["report_sha256"]) or obj["percentile_scope"] not in SCOPES:
        raise ValueError("input schema")
    now=stamp(obj["generated_at"])
    if day(obj["reference_session"])>now.date():raise ValueError("reference session")
    pool=obj["pool"];ranked=obj["ranked"]
    if (not isinstance(pool,list) or type(obj["scored_universe"]) is not int or len(pool)!=obj["scored_universe"] or
        not 0<=len(pool)<=666 or type(obj["daily_scored"]) is not int or not 0<=obj["daily_scored"]<=len(pool) or
        not isinstance(ranked,list) or len(ranked)>20 or len(set(ranked))!=len(ranked)):
        raise ValueError("input census")
    by={}
    for row in pool:
        validate_pool(row,members)
        cik=row["issuer_id"]
        if cik in by or day(row["score_session"])>day(obj["reference_session"]):raise ValueError("pool duplicate or date")
        if obj["percentile_scope"].endswith("incomplete") and row["fcf_percentile"] is not None:raise ValueError("incomplete percentile")
        by[cik]=row
    if set(ranked)-set(by):raise ValueError("ranked census")
    return by

def snapshot(report,data,ranks,scope,screening,md,now,members):
    """A frozen, derived representation of the actual published ranking and universe."""
    top={x["issuer_id"]:x for x in report["candidates"]}
    part={x["issuer_id"]:x["status"] for x in screening}
    pool=[]
    for cik,x in sorted(data.items()):
        if x["score"] is None:continue
        pool.append({"symbol":x["symbol"],"issuer_id":cik,"score":x["score"],
                     "confidence":top[cik]["confidence"] if cik in top else x["confidence"],
                     "coverage_pct":x["coverage_pct"],"fcf_percentile":ranks.get(x["symbol"]),
                     "participation":part.get(cik,"BELİRSİZ"),"model":x["model"],
                     "map_version":x.get("input_map_version","literal-v3-legacy"),"score_session":x["session"]})
    ref,_=r.completed_session(now-timedelta(minutes=16))
    obj={"schema":INPUT_SCHEMA,"generated_at":report["generated_at"],"report_sha256":sha256(md.encode("utf-8")).hexdigest(),
         "reference_session":ref.isoformat(),"percentile_scope":scope,"scored_universe":len(pool),
         "daily_scored":sum(x["score"] is not None and stamp(x["run_started_at"]).date()==now.date() for x in data.values()),
         "ranked":[x["issuer_id"] for x in report["candidates"]],"pool":pool}
    validate_input(obj,members)
    return obj

def write_snapshot(report,data,ranks,scope,screening,md,now,members):
    obj=snapshot(report,data,ranks,scope,screening,md,now,members)
    with (Path(os.environ["RUNNER_TEMP"])/"candidate-input.json").open("x",encoding="utf-8") as f:f.write(source.canonical(obj)+"\n")

def sessions(now):
    dates=model.next_sessions(now,22)
    return dates[0],dates[-1]

def select(obj,now,records,allowed):
    entry,_=sessions(now)
    used={x["issuer_id"] for x in records if x["due_session"]>=entry}
    pool={x["issuer_id"]:x for x in obj["pool"]}
    out={"aday":[],"kontrol":[]}
    def take(ciks,kind):
        for cik in ciks:
            if len(out[kind])==5:break
            row=pool[cik]
            if cik in used or row["participation"]=="UYGUNSUZ" or not allowed(row):continue
            out[kind].append(row);used.add(cik)
    take(obj["ranked"],"aday")
    seed=f"{SEED}:{stamp(obj['generated_at']).date().isoformat()}:{obj['report_sha256']}"
    order=sorted(pool,key=lambda cik:(sha256(f"{seed}:{cik}:{pool[cik]['symbol']}".encode()).digest(),cik))
    take(order,"kontrol")
    return out

def record_digest(row,sequence,kind):
    return digest({"sequence":sequence,"kind":kind,"row":{k:v for k,v in row.items() if k!="hash"}})

def append_event(events,kind,now,report,rows,members):
    _,_,head=verify(events,members)
    seq=len(events)+1
    obj={"schema":SCHEMA,"sequence":seq,"kind":kind,"created_at":now.isoformat(),"report":report,
         "previous_hash":head,"rows":[]}
    previous=head
    for row in rows:
        x={**row,"previous_hash":previous}
        x["hash"]=record_digest(x,seq,kind);previous=x["hash"];obj["rows"].append(x)
    obj["hash"]=digest(obj)
    verify([*events,obj],members)
    events.append(obj)
    return obj

def append_registration(events,obj,run_id,now,allowed,members):
    validate_input(obj,members);records,_,_=verify(events,members)
    report_day=stamp(obj["generated_at"]).date().isoformat()
    if report_day!=now.date().isoformat() or stamp(obj["generated_at"])>now:raise ValueError("stale or future report")
    if any(e["kind"]=="registration" and (e["report"]["run_id"]==run_id or e["report"]["report_sha256"]==obj["report_sha256"] or e["report"]["day"]==report_day) for e in events):return False
    entry,due=sessions(now)
    if r.close_for(day(entry))-now<timedelta(minutes=5):raise ValueError("registration too close to entry close")
    selected=select(obj,now,records,allowed)
    rows=[]
    for kind in TYPES:
        for x in selected[kind]:
            rows.append({**x,"record_type":kind,"decision":"ARAŞTIRMA ADAYI" if kind=="aday" else "RASTGELE KONTROL",
                         "daily_sequence":len(rows)+1,"record_day":report_day,"scored_universe":obj["scored_universe"],
                         "daily_scored":obj["daily_scored"],"reference_session":obj["reference_session"],
                         "entry_session":entry,"due_session":due,"published_at":now.isoformat(),
                         "report_generated_at":obj["generated_at"],"report_sha256":obj["report_sha256"],
                         "report_run_id":run_id,"percentile_scope":obj["percentile_scope"],"policy":POLICY})
    meta={"run_id":run_id,"report_sha256":obj["report_sha256"],"day":report_day,"generated_at":obj["generated_at"],
          "scored_universe":obj["scored_universe"],"daily_scored":obj["daily_scored"],"percentile_scope":obj["percentile_scope"]}
    append_event(events,"registration",now,meta,rows,members);return True

def validate_record(row,members,event):
    if set(row)!=RECORD_KEYS or row["policy"]!=POLICY or row["record_type"] not in TYPES:
        raise ValueError("record schema")
    validate_pool({k:row[k] for k in POOL_KEYS},members)
    kind=row["record_type"];meta=event["report"]
    if (row["decision"]!=("ARAŞTIRMA ADAYI" if kind=="aday" else "RASTGELE KONTROL") or row["participation"]=="UYGUNSUZ" or
        row["published_at"]!=event["created_at"] or row["report_run_id"]!=meta["run_id"] or
        row["record_day"]!=meta["day"] or row["report_generated_at"]!=meta["generated_at"] or
        any(row[k]!=meta[k] for k in ("report_sha256","scored_universe","daily_scored","percentile_scope")) or
        row["percentile_scope"] not in SCOPES or (row["percentile_scope"].endswith("incomplete") and row["fcf_percentile"] is not None)):
        raise ValueError("record source binding")
    now=stamp(row["published_at"])
    if now.date()!=day(row["record_day"]) or stamp(row["report_generated_at"])>now or day(row["reference_session"])>now.date():
        raise ValueError("record date")
    entry,due=sessions(now)
    if (row["entry_session"],row["due_session"])!=(entry,due) or r.close_for(day(entry))-now<timedelta(minutes=5):
        raise ValueError("session binding")

def decimal_pct(value):
    if not isinstance(value,str) or len(value)>100 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?",value):raise ValueError("percentage type")
    x=Decimal(value)
    if not x.is_finite() or x<=-100 or x>Decimal("1e12"):raise ValueError("percentage bound")
    return x

def validate_result(row,record,event=None):
    if set(row)!=RESULT_KEYS or any(row[k]!=record[k] for k in ("symbol","issuer_id","record_type","due_session")) or row["decision_hash"]!=record["hash"] or row["reason"] not in RESULT_REASONS:
        raise ValueError("result binding")
    now=stamp(row["evaluated_at"])
    if now<r.close_for(day(row["due_session"]))+timedelta(minutes=16):raise ValueError("premature result")
    if event is not None and now>stamp(event["created_at"]):raise ValueError("future result")
    if row["verification"]=="DOĞRULANDI":
        a=decimal_pct(row["absolute_return_pct"]);b=decimal_pct(row["relative_return_pct"])
        if row["reason"]!="verified" or type(row["primary_hit"]) is not bool or type(row["secondary_hit"]) is not bool or row["primary_hit"]!=(b>0) or row["secondary_hit"]!=(a>=5):
            raise ValueError("result metrics")
    elif row["verification"]=="EKSİK":
        if row["reason"]=="verified" or any(row[k] is not None for k in ("absolute_return_pct","relative_return_pct","primary_hit","secondary_hit")):
            raise ValueError("missing result")
        if event is not None and now.date()<day(row["due_session"])+timedelta(days=7):raise ValueError("retry window not expired")
    else:raise ValueError("verification status")

def verify(events,members):
    previous=GENESIS;records=[];results=[];by_hash={};finished=set();days=set();runs=set();reports=set();last={};last_time=None
    for seq,event in enumerate(events,1):
        if set(event)!=EVENT_KEYS or event["schema"]!=SCHEMA or event["sequence"]!=seq or type(event["sequence"]) is not int or event["kind"] not in ("registration","maturity") or event["previous_hash"]!=previous or event["hash"]!=digest({k:v for k,v in event.items() if k!="hash"}):
            raise ValueError("event chain")
        created=stamp(event["created_at"])
        if last_time is not None and created<last_time:raise ValueError("event chronology")
        last_time=created;kind=event["kind"];meta=event["report"];rows=event["rows"]
        if not isinstance(rows,list):raise ValueError("rows")
        if kind=="registration":
            if not isinstance(meta,dict) or set(meta)!={"run_id","report_sha256","day","generated_at","scored_universe","daily_scored","percentile_scope"} or not source.positive(meta["run_id"]) or not HEX.fullmatch(meta["report_sha256"]) or meta["percentile_scope"] not in SCOPES or len(rows)>10:
                raise ValueError("registration header")
            if day(meta["day"])!=created.date() or stamp(meta["generated_at"]).date()!=created.date() or stamp(meta["generated_at"])>created or meta["day"] in days or meta["run_id"] in runs or meta["report_sha256"] in reports or type(meta["scored_universe"]) is not int or type(meta["daily_scored"]) is not int or not 0<=meta["daily_scored"]<=meta["scored_universe"]<=666 or len(rows)>meta["scored_universe"]:
                raise ValueError("duplicate or invalid registration")
            days.add(meta["day"]);runs.add(meta["run_id"]);reports.add(meta["report_sha256"])
            counts=Counter();group_order=0
        elif meta is not None or not rows or len(rows)>6660:raise ValueError("maturity header")
        row_prev=previous
        for i,row in enumerate(rows,1):
            if row["previous_hash"]!=row_prev or row["hash"]!=record_digest(row,seq,kind):raise ValueError("row chain")
            row_prev=row["hash"]
            if kind=="registration":
                validate_record(row,members,event);cik=row["issuer_id"];t=row["record_type"]
                counts[t]+=1
                if row["daily_sequence"]!=i or type(row["daily_sequence"]) is not int or counts[t]>5 or (t=="aday" and group_order==1) or (cik in last and last[cik]>=row["entry_session"]):
                    raise ValueError("duplicate or group selection")
                if t=="kontrol":group_order=1
                last[cik]=row["due_session"];by_hash[row["hash"]]=row;records.append(row)
            else:
                bare={k:v for k,v in row.items() if k not in ("hash","previous_hash")}
                key=bare["decision_hash"]
                if key not in by_hash or key in finished:raise ValueError("unknown or repeated outcome")
                validate_result(bare,by_hash[key],event);finished.add(key);results.append(bare)
        previous=event["hash"]
    return records,results,previous

def valid_px(v):
    try:return type(v) in (int,float,Decimal) and Decimal(str(v)).is_finite() and Decimal(str(v))>0
    except (TypeError,ValueError,ArithmeticError):return False

def evaluate(row,stock,spy,now):
    e,d=row["entry_session"],row["due_session"]
    if now<r.close_for(day(d))+timedelta(minutes=16):return None
    obj={k:row[k] for k in ("symbol","issuer_id","record_type","due_session")}
    obj.update(decision_hash=row["hash"],evaluated_at=now.isoformat(),absolute_return_pct=None,relative_return_pct=None,
               primary_hit=None,secondary_hit=None,reason="entry_or_due_missing",verification="EKSİK")
    if e not in stock or d not in stock:return obj
    if e not in spy or d not in spy:return {**obj,"reason":"benchmark_missing"}
    if not all(valid_px(v) for v in (stock[e],stock[d],spy[e],spy[d])):return {**obj,"reason":"invalid_observation"}
    try:
        with localcontext() as ctx:
            ctx.prec=60
            se,sd,be,bd=map(lambda v:Decimal(str(v)),(stock[e],stock[d],spy[e],spy[d]))
            # Reuse the old experiment's first-post-publication close validation
            # and split-adjusted +5% hurdle; all operands are ephemeral.
            old={"date":row["published_at"],"entry_session":e,"target_check_date":d,"target_price":str(se*Decimal("1.05"))}
            obs={"entry":{"session":e,"value":str(se),"basis":"same_split_adjusted_basis","source":"alpaca_sip_daily"},
                 "target":{"session":d,"value":str(sd),"basis":"same_split_adjusted_basis","source":"alpaca_sip_daily"}}
            checked=model.evaluate(old,obs,now)
            if checked.get("status")!="vade_kontrol_edildi":return {**obj,"reason":"invalid_observation"}
            a=(sd-se)/se*100
            b=(sd*be-se*bd)/(se*bd)*100
            obj.update(absolute_return_pct=format(a,"f"),relative_return_pct=format(b,"f"),
                       primary_hit=sd*be>se*bd,secondary_hit=sd*100>=se*105,reason="verified",verification="DOĞRULANDI")
            if checked["hit"]!=obj["secondary_hit"]:raise ValueError("legacy hurdle mismatch")
            validate_result(obj,row)
            return obj
    except (ValueError,TypeError,ArithmeticError,KeyError):return {**obj,"reason":"invalid_observation","absolute_return_pct":None,"relative_return_pct":None,"primary_hit":None,"secondary_hit":None,"verification":"EKSİK"}

def summary(records,results):
    out={}
    for kind in TYPES:
        n=sum(x["record_type"]==kind for x in records)
        finished=[x for x in results if x["record_type"]==kind]
        valid=[x for x in finished if x["verification"]=="DOĞRULANDI"]
        count=len(valid)
        out[kind]={"registered":n,"verified":count,"missing":len(finished)-count,"pending":n-len(finished),
                   "mean_relative_pct":round(float(sum(Decimal(x["relative_return_pct"]) for x in valid)/count),6) if count else None,
                   "primary_success_pct":round(100*sum(x["primary_hit"] for x in valid)/count,6) if count else None,
                   "secondary_success_pct":round(100*sum(x.get("secondary_hit",False) for x in valid)/count,6) if count else None}
    out["interpretation"]="anlamlı değil" if min(out[k]["verified"] for k in TYPES)<200 else "betimsel karşılaştırma; bağımlılık ve sektör etkisi ayrıca test edilmeli"
    return out

def read_events(root,members):
    out=[]
    for p in sorted(root.iterdir()):
        if p.name==".git":continue
        match=EVENT_FILE.fullmatch(p.name)
        if not match or int(match[1])!=len(out)+1 or not p.is_file() or p.is_symlink() or p.stat().st_size>8_000_000:raise ValueError("ledger filename")
        out.append(source.loads(p.read_bytes()))
    verify(out,members);return out

def report_run(now):
    event=os.getenv("GITHUB_EVENT_NAME")
    if os.getenv("K2_STAGE")=="registration":
        requested=int(os.environ["K2_SOURCE_RUN"])
        actual=gate.api(f"repos/{r.REPO}/actions/runs/{requested}")
        gate.identity(actual,gate.REPORT_ID)
        if actual["id"]!=requested or not gate.report_produced(gate.jobs(actual)):
            raise ValueError("exact K2 report proof")
        return actual
    if event=="workflow_run":
        run=source.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())["workflow_run"]
        gate.identity(run,gate.REPORT_ID)
        actual=gate.api(f"repos/{r.REPO}/actions/runs/{run['id']}")
        gate.identity(actual,gate.REPORT_ID)
        if actual["run_attempt"]!=run["run_attempt"]:raise ValueError("report attempt changed")
        if not gate.report_produced(gate.jobs(actual)):return None
        return actual
    obj=gate.api(f"repos/{r.REPO}/actions/workflows/{gate.REPORT_ID}/runs?branch=main&status=success&per_page=100")
    runs=obj["workflow_runs"]
    if len(runs)!=min(obj["total_count"],100) or len({x["id"] for x in runs})!=len(runs):raise ValueError("report listing")
    for run in sorted(runs,key=lambda x:(stamp(x["run_started_at"]),x["id"]),reverse=True):
        gate.identity(run,gate.REPORT_ID)
        if stamp(run["run_started_at"]).date()!=now.date():continue
        if gate.report_produced(gate.jobs(run)):return run
    return None

def read_input(run,members):
    obj=gate.api(f"repos/{r.REPO}/actions/runs/{run['id']}/artifacts?per_page=100")
    items=obj["artifacts"]
    if len(items)!=obj["total_count"]:raise ValueError("artifact census")
    matches=[x for x in items if x["name"]=="phase-r-daily-research" and x["expired"] is False]
    if len(matches)!=1:raise ValueError("report artifact unavailable")
    a=matches[0];h=a["digest"]
    if not isinstance(h,str) or not h.startswith("sha256:") or not HEX.fullmatch(h[7:]):raise ValueError("artifact digest")
    data=source.api(f"repos/{r.REPO}/actions/artifacts/{a['id']}/zip")
    if len(data)>12_000_000 or sha256(data).hexdigest()!=h[7:]:raise ValueError("artifact digest mismatch")
    with ZipFile(BytesIO(data)) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or any(x.file_size>10_000_000 for x in z.infolist()):raise ValueError("artifact layout")
        if "candidate-input.json" not in names:
            # Older reports predate this experiment. Never reconstruct their
            # selection universe retrospectively.
            return None
        if set(names)!={"daily-research-r.md","p7-participation.json","candidate-input.json"}:raise ValueError("report layout")
        obj=source.loads(z.read("candidate-input.json"))
        if sha256(z.read("daily-research-r.md")).hexdigest()!=obj["report_sha256"]:raise ValueError("report hash")
        validate_input(obj,members);return obj

def maturity(events,now,members):
    records,results,_=verify(events,members);done={x["decision_hash"] for x in results}
    pending=[x for x in records if x["hash"] not in done and now>=r.close_for(day(x["due_session"]))+timedelta(minutes=16)]
    if not pending:return 0
    # Group by exact due session; never substitute a later close.
    deadline=monotonic()+900;out=[]
    credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
    for due in sorted({x["due_session"] for x in pending}):
        if monotonic()+25>=deadline:break
        group=[x for x in pending if x["due_session"]==due]
        series,_,_=r.rotation_market_pages(sorted({x["symbol"] for x in group}|{"SPY"}),day(due),"split",credentials,deadline)
        for row in group:
            stock={d:p for d,(p,v) in series.get(row["symbol"],{}).items()}
            spy={d:p for d,(p,v) in series.get("SPY",{}).items()}
            result=evaluate(row,stock,spy,now)
            if result is not None and (result["verification"]=="DOĞRULANDI" or now.date()>=day(due)+timedelta(days=7)):
                out.append(result)
    if out:append_event(events,"maturity",datetime.now(timezone.utc),None,out,members)
    return len(out)

def remote_head():
    text=source.git("ls-remote","--heads","origin","refs/heads/"+BRANCH)
    if not text:return None
    parts=text.split()
    if len(parts)!=2 or not re.fullmatch(r"[0-9a-f]{40}",parts[0]) or parts[1]!="refs/heads/"+BRANCH:raise ValueError("ref")
    return parts[0]

def reconcile(now,members,mode="both"):
    if mode not in ("both","registration","maturity"):raise ValueError("candidate stage")
    from scripts.sp_shariah_screen import registry
    old=remote_head()
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/"ledger"
        if old:
            source.git("fetch","--no-tags","--depth=1","origin","refs/heads/"+BRANCH)
            if source.git("rev-parse","FETCH_HEAD")!=old:raise ValueError("ref changed")
            source.git("worktree","add","--detach",str(root),old)
        else:
            source.git("worktree","add","--detach",str(root),"HEAD")
        try:
            if not old:source.git("switch","--orphan",BRANCH,cwd=root)
            events=read_events(root,members);initial=len(events)
            n=maturity(events,now,members) if mode in ("both","maturity") else 0
            current=datetime.now(timezone.utc)
            registered=any(e["kind"]=="registration" and e["report"]["day"]==current.date().isoformat() for e in events)
            reason="maturity_only" if mode=="maturity" else "already_registered" if registered else "no_report"
            if mode in ("both","registration") and not registered:
                run=report_run(current)
                if run:
                    obj=read_input(run,members)
                    if obj and mode=="registration" and obj["reference_session"]!=os.environ["K2_SESSION"]:
                        raise ValueError("K2 report session mismatch")
                    if obj and stamp(obj["generated_at"]).date()==current.date():
                        rec,_,_=verify(events,members);ex=registry();cache={}
                        sec=r.SecBudget(os.getenv("SEC_USER_AGENT"),monotonic()+240)
                        def allowed(row):
                            cik=row["issuer_id"]
                            if cik in ex:return False
                            if cik not in cache:
                                resp,err=sec.get(r.submissions_url(cik))
                                ok=False
                                if resp and not err:
                                    try:
                                        x=r.strict_json(resp.body);sic=str(x.get("sic") or "")
                                        ok=(str(x["cik"]).zfill(10)==cik and bool(re.fullmatch(r"[0-9]{4}",sic)) and definite_primary_activity_exclusion(sic) is None)
                                    except Exception:pass
                                cache[cik]=ok
                            return cache[cik]
                        select(obj,current,rec,allowed)
                        published=datetime.now(timezone.utc)
                        # No additional network calls after timestamp chosen.
                        if published.date()==current.date() and append_registration(events,obj,run["id"],published,lambda x:cache.get(x["issuer_id"],False),members):
                            reason="registered"
                        else:reason="day_changed"
                    elif obj is None:reason="pre_experiment_report"
            for event in events[initial:]:
                name=f"{event['sequence']:012d}.json"
                with (root/name).open("x",encoding="utf-8") as f:f.write(source.canonical(event)+"\n")
                source.git("add","--",name,cwd=root)
            if read_events(root,members)!=events:raise ValueError("ledger readback")
            if len(events)>initial:
                # Never persist a decision whose first entry close has already passed.
                for event in events[initial:]:
                    if event["kind"]=="registration" and event["rows"] and datetime.now(timezone.utc)>=r.close_for(day(event["rows"][0]["entry_session"]))-timedelta(minutes=1):raise ValueError("publication too late")
                source.git("-c","user.name=research-candidates[bot]","-c","user.email=research-candidates@users.noreply.github.com","commit","-m","Append prospective research records and derived outcomes",cwd=root)
                head=source.git("rev-parse","HEAD",cwd=root)
                if remote_head()!=old:raise ValueError("ref changed before push")
                source.git("push","origin","HEAD:refs/heads/"+BRANCH,cwd=root)
                if remote_head()!=head:raise ValueError("remote readback")
            records,results,head=verify(events,members)
            stats=summary(records,results)
            print(source.canonical({"status":reason,"appended_events":len(events)-initial,"new_outcomes":n,"records":len(records),"results":len(results),"head_hash":head,"comparison":stats}))
            with (Path(os.environ["RUNNER_TEMP"])/"research-candidate-summary.json").open("x",encoding="utf-8") as f:
                f.write(source.canonical({"schema":SCHEMA,"policy":POLICY,"comparison":stats,"head_hash":head,"records":len(records),"results":len(results)})+"\n")
            return 0
        finally:source.git("worktree","remove","--force",str(root),check=False)

def main():
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF")!="refs/heads/main" or os.getenv("GITHUB_WORKFLOW_REF")!=r.REPO+"/"+WORKFLOW+"@refs/heads/main" or os.getenv("GITHUB_EVENT_NAME") not in ("workflow_run","workflow_dispatch","schedule"):return 1
    try:
        now=datetime.now(timezone.utc);mode=os.getenv("K2_STAGE","both")
        return reconcile(now,r.frozen_members(now),mode)
    except Exception:
        print("Research candidate ledger: source, chain or persistence validation blocked");return 1

if __name__=="__main__":raise SystemExit(main())
