"""K2: one automatic owner, exact child run proofs, append-only stage recovery."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json, os, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from scripts import rotation_day_gate as rotation_gate
from scripts import score_ledger as score
from scripts import report_day_gate as report_gate
from scripts import research_candidate_ledger as candidate
from scripts import rotating_preliminary_v3 as rotating

REPO=score.REPO
WORKFLOW=".github/workflows/k2-orchestrator.yml"
STAGES=("rotation","ledger","report","registration","maturity")
FILES={"rotation":"rotating-preliminary-v3.yml","ledger":"us-score-ledger.yml",
       "report":"daily-research-r.yml","registration":"research-candidate-ledger.yml",
       "maturity":"research-candidate-ledger.yml"}
RESULTS={"verified","reused","verified_no_append","verified_no_pending","verified_pending"}
TIMEOUT={"rotation":75*60,"ledger":40*60,"report":105*60,"registration":45*60,"maturity":45*60}

def now():
    return datetime.now(timezone.utc)

def reference_session(when):
    return rotating.completed_session(when-timedelta(minutes=16))[0].isoformat()

def check_session(session):
    score.day(session)
    if reference_session(now())!=session:
        raise ValueError("reference session changed")

def api(path):
    return rotation_gate.api(f"repos/{REPO}/"+path)

def run_id(value):
    if not score.positive(value):raise ValueError("run identifier")
    return value

def stage_title(parent,attempt,stage,session,source):
    return f"K2 {parent}:{attempt} {stage} {session} {source}"

def check_stage(name,row):
    if (not isinstance(row,dict) or set(row)!={"stage","run_id","scope","result"} or
        row["stage"]!=name or row["result"] not in RESULTS or type(row["scope"]) is not int or row["scope"]<0):
        raise ValueError("stage receipt")
    if row["run_id"] is None:
        if row["result"] not in ("reused","verified_no_pending"):raise ValueError("missing stage run")
    else:run_id(row["run_id"])
    return row

def stage_record(name,run,scope,result):
    return check_stage(name,{"stage":name,"run_id":run,"scope":scope,"result":result})

def execute(backend,receipt):
    previous=None
    for stage in STAGES:
        receipt["stage"]=stage
        method=getattr(backend,stage)
        result=method() if previous is None else method(previous)
        previous=check_stage(stage,result)
        receipt["stages"].append(previous)
    receipt["result"]="verified"

def session_batch(batches,session):
    found=[]
    for b in batches:
        dates={x["session"] for x in b["rows"]}
        if len(dates)!=1:raise ValueError("mixed session batch")
        d=next(iter(dates))
        if d>session:raise ValueError("future score batch")
        if d==session:found.append(b)
    return found[-1] if found else None

def registration_event(events,report_id,report_hash):
    found=[x for x in events if x["kind"]=="registration" and x["report"]["run_id"]==report_id]
    if len(found)>1 or (found and found[0]["report"]["report_sha256"]!=report_hash):
        raise ValueError("registration report binding")
    return found[0] if found else None

def workflow_id(file):
    obj=api("actions/workflows/"+file)
    if obj["path"]!=".github/workflows/"+file or obj["state"]!="active":
        raise ValueError("workflow identity")
    return run_id(obj["id"])

def check_child_identity(run,expected_id,expected_workflow,expected_sha,expected_title):
    if (run["id"]!=expected_id or run["workflow_id"]!=expected_workflow or
        run["head_repository"]["full_name"]!=REPO or run["head_branch"]!="main" or
        run["head_sha"]!=expected_sha or run["event"]!="workflow_dispatch" or
        run["display_title"]!=expected_title or run["run_attempt"]!=1):
        raise ValueError("child run binding")

def active_children():
    for file in sorted(set(FILES.values())):
        wid=workflow_id(file)
        # Query by status rather than assume first page of historical runs is complete.
        for status in ("queued","in_progress","waiting","requested","pending"):
            obj=api(f"actions/workflows/{wid}/runs?branch=main&status={status}&per_page=1")
            if type(obj["total_count"]) is not int or obj["total_count"]<0:
                raise ValueError("active run census")
            if obj["total_count"]:return True
    return False

def guard():
    stage=os.environ["K2_STAGE"]
    session=os.environ["K2_SESSION"]
    parent=run_id(int(os.environ["K2_PARENT"]));attempt=run_id(int(os.environ["K2_ATTEMPT"]))
    source_run=int(os.environ["K2_SOURCE_RUN"])
    if stage not in STAGES or (stage=="rotation" and source_run!=0) or (stage!="rotation" and not score.positive(source_run)):
        raise ValueError("stage input")
    if (os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main" or
        os.getenv("GITHUB_EVENT_NAME")!="workflow_dispatch" or
        os.getenv("GITHUB_WORKFLOW_REF")!=REPO+"/.github/workflows/"+FILES[stage]+"@refs/heads/main" or
        os.getenv("GITHUB_RUN_ATTEMPT")!="1"):
        raise ValueError("child boundary")
    check_session(session)
    sha=os.environ["GITHUB_SHA"]
    parent_run=api(f"actions/runs/{parent}")
    if (parent_run["id"]!=parent or parent_run["run_attempt"]!=attempt or
        parent_run["workflow_id"]!=workflow_id("k2-orchestrator.yml") or
        parent_run["head_repository"]["full_name"]!=REPO or parent_run["head_branch"]!="main" or
        parent_run["head_sha"]!=sha or parent_run["status"]!="in_progress" or
        parent_run["event"] not in ("workflow_dispatch","schedule")):
        raise ValueError("parent run proof")
    child=run_id(int(os.environ["GITHUB_RUN_ID"]))
    title=stage_title(parent,attempt,stage,session,source_run)
    actual=api(f"actions/runs/{child}")
    check_child_identity(actual,child,workflow_id(FILES[stage]),sha,title)
    if score.git("rev-parse","HEAD")!=sha:raise ValueError("checkout commit mismatch")
    # A repeated manual dispatch using the same live parent is not permitted.
    obj=api(f"actions/workflows/{actual['workflow_id']}/runs?branch=main&per_page=100")
    rows=obj["workflow_runs"]
    if len(rows)!=min(obj["total_count"],100) or len({x["id"] for x in rows})!=len(rows):
        raise ValueError("child census")
    if any(x["id"]!=child and x.get("display_title")==title for x in rows):
        raise ValueError("duplicate child dispatch")

@contextmanager
def remote_checkout(branch,remote_head,allow_empty=False):
    old=remote_head()
    if old is None:
        if allow_empty:
            yield None
            return
        raise ValueError("ledger absent")
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/"ledger"
        score.git("fetch","--no-tags","--depth=1","origin","refs/heads/"+branch)
        if score.git("rev-parse","FETCH_HEAD")!=old:raise ValueError("ledger ref changed")
        score.git("worktree","add","--detach",str(root),old)
        try:
            yield root
            if remote_head()!=old:raise ValueError("ledger changed during proof")
        finally:
            score.git("worktree","remove","--force",str(root),check=False)

class Backend:
    def __init__(self,session,parent,attempt,sha,members):
        self.session=session;self.parent=parent;self.attempt=attempt;self.sha=sha;self.members=members
        self.report_input=None;self.report_id=None

    def batches(self):
        with remote_checkout(score.BRANCH,score.remote_head,True) as root:
            return [] if root is None else score.read_batches(root,self.members)

    def events(self):
        with remote_checkout(candidate.BRANCH,candidate.remote_head,True) as root:
            return [] if root is None else candidate.read_events(root,self.members)

    def dispatch(self,stage,source_run):
        check_session(self.session)
        if active_children():raise ValueError("other child workflow active")
        file=FILES[stage];wid=workflow_id(file)
        inputs={"parent_run":str(self.parent),"parent_attempt":str(self.attempt),"session":self.session,
                "stage":stage,"source_run":str(source_run)}
        payload=json.dumps({"ref":"main","inputs":inputs,"return_run_details":True}).encode()
        # Do not retry POST on ambiguous failure. A later parent must recheck active
        # children and persisted records before proceeding.
        p=subprocess.run(["gh","api","-X","POST","-H","X-GitHub-Api-Version: 2026-03-10",
                          f"repos/{REPO}/actions/workflows/{wid}/dispatches","--input","-"],
                         input=payload,capture_output=True,check=True,timeout=45)
        child=run_id(score.loads(p.stdout)["workflow_run_id"])
        title=stage_title(self.parent,self.attempt,stage,self.session,source_run)
        deadline=monotonic()+TIMEOUT[stage]
        while monotonic()<deadline:
            actual=api(f"actions/runs/{child}")
            check_child_identity(actual,child,wid,self.sha,title)
            if actual["status"]=="completed":
                if actual["conclusion"]!="success":raise ValueError("child not successful")
                return actual
            sleep(15)
        raise TimeoutError("child completion unproven")

    def verify_rotation(self,run):
        if rotation_gate.run_kind(run)!="production":raise ValueError("rotation production absent")
        report,meta=score.source_report(run)
        if report["session"]!=self.session:raise ValueError("rotation session mismatch")
        batch=score.append_batch([],report,meta,self.members)
        if batch is None or len(batch["rows"])!=score.BATCH_SIZE:raise ValueError("rotation record proof")
        return stage_record("rotation",run["id"],len(batch["rows"]),"verified")

    def rotation(self):
        check_session(self.session)
        prior=session_batch(self.batches(),self.session)
        if prior is not None:
            return stage_record("rotation",prior["meta"]["run_id"],len(prior["rows"]),"reused")
        # Recover an already produced slice if the earlier parent failed before ledger.
        runs=rotation_gate.recent_success()
        for run in sorted(runs,key=lambda x:(score.stamp(x["run_started_at"]),x["id"]),reverse=True):
            if score.stamp(run["run_started_at"]).date()<score.day(self.session):break
            if reference_session(score.stamp(run["run_started_at"]))!=self.session:continue
            if rotation_gate.run_kind(run)=="production":
                proof=self.verify_rotation(run);proof["result"]="reused";return proof
        if len(runs)>=100 and all(score.stamp(x["run_started_at"]).date()>=score.day(self.session) for x in runs):
            raise ValueError("rotation census incomplete")
        return self.verify_rotation(self.dispatch("rotation",0))

    def ledger_proof(self,run,batches,rotation):
        receipt=report_gate.ledger_receipt(run)
        proof=report_gate.verify_receipt_checkout(receipt,batches)
        matches=[b for b in batches[:proof["archived_runs"]] if b["meta"]["run_id"]==rotation["run_id"]]
        if len(matches)!=1 or {x["session"] for x in matches[0]["rows"]}!={self.session}:
            raise ValueError("rotation not archived by ledger receipt")
        return proof

    def prior_ledger(self,batches,rotation):
        known={b["meta"]["run_id"] for b in batches}
        if rotation["run_id"] not in known:return None
        # Reconcile or verify every successful source before reusing a receipt.
        # Never assume a matching head proves there were no newer source runs.
        for run in score.successful_runs(now()):
            if run["id"] not in known and not score.proven_skip(run,batches):return None
        obj=api(f"actions/workflows/{report_gate.LEDGER_ID}/runs?branch=main&status=success&per_page=100")
        runs=obj["workflow_runs"]
        if len(runs)!=min(obj["total_count"],100) or len({x["id"] for x in runs})!=len(runs):
            raise ValueError("ledger receipt census")
        for run in sorted(runs,key=lambda x:(score.stamp(x["run_started_at"]),x["id"]),reverse=True):
            if score.stamp(run["run_started_at"]).date()<score.day(self.session):break
            try:
                proof=self.ledger_proof(run,batches,rotation)
            except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError):
                # Old or expired receipt: an actual ledger reconciliation is
                # required, not a claimed successful reuse.
                continue
            if proof["archived_runs"]==len(batches):
                return stage_record("ledger",run["id"],proof["records"],"reused")
        return None

    def ledger(self,rotation):
        check_session(self.session)
        prior=self.prior_ledger(self.batches(),rotation)
        if prior is not None:return prior
        actual=self.dispatch("ledger",rotation["run_id"])
        proof=self.ledger_proof(actual,self.batches(),rotation)
        return stage_record("ledger",actual["id"],proof["records"],"verified" if proof["appended_runs"] else "verified_no_append")

    def verify_report(self,run):
        report_gate.identity(run,report_gate.REPORT_ID)
        if not report_gate.report_produced(report_gate.jobs(run)):return None
        obj=candidate.read_input(run,self.members)
        if obj is None or obj["reference_session"]!=self.session:return None
        generated=score.stamp(obj["generated_at"])
        if generated<score.stamp(run["run_started_at"]) or generated>now():raise ValueError("report time binding")
        return obj

    def report(self,ledger):
        check_session(self.session)
        obj=api(f"actions/workflows/{report_gate.REPORT_ID}/runs?branch=main&status=success&per_page=100")
        runs=obj["workflow_runs"]
        if len(runs)!=min(obj["total_count"],100) or len({x["id"] for x in runs})!=len(runs):
            raise ValueError("report census")
        events=self.events();choices=[]
        for run in sorted(runs,key=lambda x:(score.stamp(x["run_started_at"]),x["id"]),reverse=True):
            if score.stamp(run["run_started_at"]).date()<score.day(self.session):break
            if reference_session(score.stamp(run["run_started_at"]))!=self.session:continue
            proof=self.verify_report(run)
            if proof is not None:choices.append((run,proof))
        if choices:
            # Prefer a report with an already verified registration. Never create a
            # second registration merely because the backup runs on another UTC day.
            pair=next((x for x in choices if registration_event(events,x[0]["id"],x[1]["report_sha256"])),choices[0])
            run,proof=pair;result="reused"
        else:
            if len(runs)>=100 and all(score.stamp(x["run_started_at"]).date()>=score.day(self.session) for x in runs):
                raise ValueError("report census incomplete")
            run=self.dispatch("report",ledger["run_id"]);proof=self.verify_report(run);result="verified"
            if proof is None:raise ValueError("report record absent")
        self.report_input=proof;self.report_id=run["id"]
        return stage_record("report",run["id"],len(proof["ranked"]),result)

    def registration(self,report):
        check_session(self.session)
        if report["run_id"]!=self.report_id or self.report_input is None:raise ValueError("registration input")
        obj=self.report_input
        events=self.events()
        event=registration_event(events,self.report_id,obj["report_sha256"])
        if event is not None:
            return stage_record("registration",None,len(event["rows"]),"reused")
        if score.stamp(obj["generated_at"]).date()!=now().date():
            raise ValueError("registration cannot backfill expired report day")
        # Existing registration with the same reference session is never duplicated.
        if any(e["kind"]=="registration" and any(x["reference_session"]==self.session for x in e["rows"]) for e in events):
            raise ValueError("registration session already bound to another report")
        run=self.dispatch("registration",self.report_id)
        events=self.events();event=registration_event(events,self.report_id,obj["report_sha256"])
        if event is None:raise ValueError("candidate registration absent")
        return stage_record("registration",run["id"],len(event["rows"]),"verified")

    def pending_maturities(self,events,when):
        records,results,_=candidate.verify(events,self.members)
        done={x["decision_hash"] for x in results}
        return [x for x in records if x["hash"] not in done and
                when>=rotating.close_for(score.day(x["due_session"]))+timedelta(minutes=16)]

    def maturity(self,registration):
        check_session(self.session)
        before=self.events()
        if not self.pending_maturities(before,now()):
            return stage_record("maturity",None,0,"verified_no_pending")
        run=self.dispatch("maturity",self.report_id)
        after=self.events()
        if after[:len(before)]!=before:raise ValueError("candidate ledger history changed")
        pending=self.pending_maturities(after,now())
        return stage_record("maturity",run["id"],len(pending),"verified_pending" if pending else "verified")

def main():
    if len(sys.argv)>1 and sys.argv[1]=="guard":
        try:guard();return 0
        except Exception as exc:
            print("K2 child guard: "+type(exc).__name__);return 1
    if (os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main" or
        os.getenv("GITHUB_WORKFLOW_REF")!=REPO+"/"+WORKFLOW+"@refs/heads/main" or
        os.getenv("GITHUB_EVENT_NAME") not in ("workflow_dispatch","schedule")):
        return 1
    receipt={"schema":"k2-session-receipt-v1","run_id":None,"attempt":None,
             "trigger":"unknown","session":None,"stage":"preflight","stages":[],"result":"failed"}
    code=1
    try:
        parent=run_id(int(os.environ["GITHUB_RUN_ID"]));attempt=run_id(int(os.environ["GITHUB_RUN_ATTEMPT"]))
        trigger="github-cron" if os.environ["GITHUB_EVENT_NAME"]=="schedule" else os.getenv("K2_TRIGGER","dispatch")
        if trigger not in ("github-cron","dispatch","manual","cloudflare"):raise ValueError("trigger input")
        session=reference_session(now())
        receipt.update(run_id=parent,attempt=attempt,trigger=trigger,session=session)
        if active_children():raise ValueError("previous or independent child active")
        backend=Backend(session,parent,attempt,os.environ["GITHUB_SHA"],rotating.frozen_members(now()))
        execute(backend,receipt);code=0
    except Exception as exc:
        receipt["error_class"]=type(exc).__name__
        print("K2 stage="+receipt["stage"]+" "+type(exc).__name__)
    try:
        with (Path(os.environ["RUNNER_TEMP"])/"k2-receipt.json").open("x",encoding="utf-8") as out:
            out.write(score.canonical(receipt)+"\n")
        print(score.canonical(receipt))
    except Exception:
        return 1
    return code

if __name__=="__main__":raise SystemExit(main())
