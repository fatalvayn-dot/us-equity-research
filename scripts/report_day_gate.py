"""Read-only report trigger. Trust only exact successful ledger job and report publication proof."""
from datetime import datetime,timezone
import json,os,re,subprocess
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from scripts.rotation_day_gate import api,stamp,REPO
from scripts.score_ledger import read_batches,HEX,GENESIS,RECEIPT_SCHEMA,RECEIPT_ARTIFACT,loads,positive
from scripts.rotating_preliminary_v3 import frozen_members
LEDGER_ID=451194897
REPORT_ID=451975754
SUMMARY_KEYS={"appended_runs","archived_runs","head_hash","missing_run_ids","records","status","verified_skip_runs"}

def ledger_summary(log):
    found=[]
    for line in log.splitlines():
        match=re.search(r'\{.*\}$',line)
        if not match:continue
        try:obj=json.loads(match[0])
        except ValueError:continue
        if isinstance(obj,dict) and set(obj)==SUMMARY_KEYS:found.append(obj)
    if len(found)!=1:raise ValueError("ledger receipt census")
    return validate_summary(found[0])

def validate_summary(obj):
    if not isinstance(obj,dict) or set(obj)!=SUMMARY_KEYS:raise ValueError("ledger receipt schema")
    if (obj["status"]!="verified" or obj["missing_run_ids"]!=[] or
        not isinstance(obj["head_hash"],str) or not HEX.fullmatch(obj["head_hash"]) or
        any(type(obj[k]) is not int or obj[k]<0 for k in ("appended_runs","archived_runs","records","verified_skip_runs")) or
        obj["records"]!=134*obj["archived_runs"] or obj["appended_runs"]>obj["archived_runs"]):
        raise ValueError("ledger receipt schema")
    return obj

def identity(run,workflow):
    if (run["workflow_id"]!=workflow or run["head_branch"]!="main" or
        run["head_repository"]["full_name"]!=REPO or run["status"]!="completed" or run["conclusion"]!="success" or
        run["event"] not in ("workflow_dispatch","schedule","workflow_run")):
        raise ValueError("workflow identity")
    stamp(run["run_started_at"])

def jobs(run):
    return api(f"repos/{REPO}/actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100")

def report_produced(obj):
    jj=obj["jobs"]
    if obj["total_count"]!=1 or len(jj)!=1 or jj[0]["name"]!="report" or jj[0]["conclusion"]!="success":raise ValueError("report job proof")
    steps={s["name"]:s["conclusion"] for s in jj[0]["steps"]}
    published=steps.get("Publish daily research report",steps.get("Run actions/upload-artifact@v4"))
    if published=="success":return True
    if published=="skipped":return False
    raise ValueError("report publication unknown")

def decode_receipt(data,digest,run_id,attempt):
    if len(data)>65536 or not isinstance(digest,str) or not HEX.fullmatch(digest) or sha256(data).hexdigest()!=digest:
        raise ValueError("ledger receipt digest")
    with ZipFile(BytesIO(data)) as archive:
        info=archive.infolist()
        if len(info)!=1 or info[0].filename!="ledger-receipt.json" or info[0].file_size>8192:
            raise ValueError("ledger receipt layout")
        receipt=loads(archive.read(info[0]))
    if not isinstance(receipt,dict) or set(receipt)!={"schema","ledger_run_id","ledger_run_attempt","prior_head_hash","summary"}:
        raise ValueError("ledger receipt envelope")
    if (receipt["schema"]!=RECEIPT_SCHEMA or not positive(receipt["ledger_run_id"]) or
        not positive(receipt["ledger_run_attempt"]) or receipt["ledger_run_id"]!=run_id or
        receipt["ledger_run_attempt"]!=attempt or not isinstance(receipt["prior_head_hash"],str) or
        not HEX.fullmatch(receipt["prior_head_hash"])):
        raise ValueError("ledger receipt run binding")
    validate_summary(receipt["summary"])
    return receipt

def verify_receipt_checkout(receipt,batches):
    # read_batches verifies schema, source identities, sequence and every row hash.
    summary=validate_summary(receipt["summary"])
    n=summary["archived_runs"];before=n-summary["appended_runs"]
    if n>len(batches):raise ValueError("ledger receipt not in checkout")
    def prefix_hash(count):
        return batches[count-1]["rows"][-1]["hash"] if count else GENESIS
    if prefix_hash(n)!=summary["head_hash"] or prefix_hash(before)!=receipt["prior_head_hash"]:
        raise ValueError("ledger receipt prefix mismatch")
    return summary

def ledger_receipt(event):
    identity(event,LEDGER_ID)
    actual=api(f"repos/{REPO}/actions/runs/{event['id']}")
    identity(actual,LEDGER_ID)
    if actual["id"]!=event["id"] or actual["run_attempt"]!=event["run_attempt"]:raise ValueError("source attempt changed")
    jj=jobs(actual)
    if jj["total_count"]!=1 or len(jj["jobs"])!=1:raise ValueError("archive job census")
    job=jj["jobs"][0]
    if job["name"]!="archive" or job["conclusion"]!="success" or not any(s["name"]=="Reconcile all successful rotation runs" and s["conclusion"]=="success" for s in job["steps"]):
        raise ValueError("archive step proof")
    if not any(s["name"]=="Publish verified ledger receipt" and s["conclusion"]=="success" for s in job["steps"]):
        raise ValueError("ledger receipt publication proof")
    obj=api(f"repos/{REPO}/actions/runs/{actual['id']}/artifacts?per_page=100")
    artifacts=obj["artifacts"]
    if obj["total_count"]!=len(artifacts) or len({a["id"] for a in artifacts})!=len(artifacts):
        raise ValueError("ledger receipt artifact census")
    name=RECEIPT_ARTIFACT+"-"+str(actual["run_attempt"])
    matches=[a for a in artifacts if a["name"]==name]
    if len(matches)!=1:raise ValueError("ledger receipt artifact unavailable")
    a=matches[0];digest=a.get("digest")
    if (a["expired"] is not False or not positive(a["id"]) or not isinstance(digest,str) or
        not digest.startswith("sha256:") or not HEX.fullmatch(digest[7:])):
        raise ValueError("ledger receipt artifact proof")
    p=subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],capture_output=True,check=True,timeout=60)
    return decode_receipt(p.stdout,digest[7:],actual["id"],actual["run_attempt"])

def already_reported(now,current):
    obj=api(f"repos/{REPO}/actions/workflows/{REPORT_ID}/runs?branch=main&status=success&per_page=100")
    runs=obj["workflow_runs"]
    if len(runs)!=min(obj["total_count"],100) or len({r["id"] for r in runs})!=len(runs):raise ValueError("report census")
    for run in runs:
        identity(run,REPORT_ID)
        if run["id"]!=current and stamp(run["run_started_at"]).date()==now.date() and report_produced(jobs(run)):return True
    if len(runs)==100 and all(stamp(run["run_started_at"]).date()>=now.date() for run in runs):raise ValueError("day census incomplete")
    attempt=int(os.environ.get("GITHUB_RUN_ATTEMPT","1"))
    for n in range(attempt-1,0,-1):
        prior=api(f"repos/{REPO}/actions/runs/{current}/attempts/{n}")
        if prior["conclusion"]=="success":
            identity(prior,REPORT_ID)
            if stamp(prior["run_started_at"]).date()==now.date() and report_produced(jobs(prior)):return True
    return False

def safe_gh_failure(exc):
    # Only recognized endpoint templates and allowlisted first-line diagnostics.
    # Never print command arguments, response payload, URLs or credentials.
    cmd=exc.cmd
    path=cmd[2] if isinstance(cmd,(list,tuple)) and len(cmd)==3 and cmd[:2]==["gh","api"] else ""
    endpoint="unknown"
    for pattern,template in (
        (r"actions/runs/\d+","actions/runs/{run_id}"),
        (r"actions/runs/\d+/attempts/\d+/jobs\?per_page=100","actions/runs/{run_id}/attempts/{attempt}/jobs"),
        (r"actions/jobs/\d+/logs","actions/jobs/{job_id}/logs"),
        (r"actions/runs/\d+/artifacts\?per_page=100","actions/runs/{run_id}/artifacts"),
        (r"actions/artifacts/\d+/zip","actions/artifacts/{artifact_id}/zip"),
        (r"actions/workflows/\d+/runs\?branch=main&status=success&per_page=100","actions/workflows/{workflow_id}/runs"),
        (r"actions/runs/\d+/attempts/\d+","actions/runs/{run_id}/attempts/{attempt}"),
    ):
        if isinstance(path,str) and re.fullmatch(r"repos/"+re.escape(REPO)+"/"+pattern,path):
            endpoint="repos/{repo}/"+template
            break
    err=exc.stderr or ""
    if isinstance(err,bytes):err=err.decode("utf-8",errors="replace")
    first=err.splitlines()[0].strip() if err.splitlines() else ""
    status=re.search(r"\bHTTP\s+([1-5][0-9]{2})\b",first,re.I)
    messages=("Resource not accessible by integration","Not Found","Bad credentials",
              "API rate limit exceeded","Forbidden","Unauthorized","Requires authentication",
              "Server Error","Service Unavailable","Gateway Timeout","Bad Gateway")
    safe="redacted" if first else "unavailable"
    for msg in messages:
        if re.fullmatch(r"gh:\s*"+re.escape(msg)+r"(?:\s*\(HTTP [1-5][0-9]{2}\))?",first,re.I):
            safe="gh: "+msg
            break
    if status:safe+=" (HTTP "+status[1]+")"
    return endpoint,safe

def main():
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main":return 1
    stage="initialize"
    try:
        now=datetime.now(timezone.utc);reason="publish";source=None;batches=None
        if os.getenv("K2_STAGE")=="report":
            stage="ledger_receipt"
            source_run=int(os.environ["K2_SOURCE_RUN"])
            event=api(f"repos/{REPO}/actions/runs/{source_run}")
            if event["id"]!=source_run:raise ValueError("ledger run binding")
            receipt=ledger_receipt(event)
            stage="read_batches"
            batches=read_batches(Path("_score_ledger"),frozen_members(now))
            stage="ledger_checkout"
            source=verify_receipt_checkout(receipt,batches)
            session=os.environ["K2_SESSION"]
            # An exact verified no-append receipt can recover a failed report slot,
            # but only when the requested session is already in the verified prefix.
            if not any(b["rows"] and {x["session"] for x in b["rows"]}=={session}
                       for b in batches[:source["archived_runs"]]):
                raise ValueError("requested session absent from ledger receipt")
        elif os.getenv("GITHUB_EVENT_NAME")=="workflow_run":
            stage="event"
            event=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())["workflow_run"]
            stage="ledger_receipt"
            receipt=ledger_receipt(event)
            stage="read_batches"
            batches=read_batches(Path("_score_ledger"),frozen_members(now))
            stage="ledger_checkout"
            source=verify_receipt_checkout(receipt,batches)
            if source["appended_runs"]==0:reason="ledger_no_append"
        stage="already_reported"
        if reason=="publish" and already_reported(now,int(os.environ["GITHUB_RUN_ID"])):reason="daily_report_exists"
        if reason=="publish":
            stage="read_batches"
            if batches is None:batches=read_batches(Path("_score_ledger"),frozen_members(now))
            stage="utc_score"
            # Cron fallback cannot consume the daily slot before new data arrives.
            if not any(stamp(b["meta"]["run_started_at"]).date()==now.date() for b in batches):reason="no_current_utc_score"
        stage="github_output"
        with Path(os.environ["GITHUB_OUTPUT"]).open("a",encoding="utf-8") as f:
            f.write("publish="+("true" if reason=="publish" else "false")+"\n")
        print(json.dumps({"utc_day":now.date().isoformat(),"report_gate":reason}))
        return 0
    except subprocess.CalledProcessError as exc:
        endpoint,first=safe_gh_failure(exc)
        print(f"stage={stage} CalledProcessError endpoint={endpoint} first_line={first}");return 1
    except Exception as exc:
        print(f"stage={stage} {type(exc).__name__}");return 1

if __name__=="__main__":raise SystemExit(main())
