"""Read-only UTC day guard. Successful no-op jobs are not score sources."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess

REPO="fatalvayn-dot/us-equity-research"
SOURCE_ID=451014319
SKIP_STEP="Skip: existing successful UTC rotation"
RESULT_STEP="Publish derived results only"
STATE_STEP="Publish rotation dates and CIKs only"

def api(path):
    p=subprocess.run(["gh","api",path],capture_output=True,check=True,timeout=45)
    return json.loads(p.stdout)

def stamp(s):
    t=datetime.fromisoformat(s.replace("Z","+00:00"))
    if t.tzinfo is None:raise ValueError("timestamp")
    return t.astimezone(timezone.utc)

def kind(obj):
    jobs=obj["jobs"]
    if obj["total_count"]!=1 or len(jobs)!=1 or jobs[0]["name"]!="research" or jobs[0]["conclusion"]!="success":
        raise ValueError("rotation job proof")
    steps=jobs[0]["steps"]
    d={s["name"]:s["conclusion"] for s in steps}
    if len(d)!=len(steps):raise ValueError("duplicate steps")
    if d.get(RESULT_STEP)==d.get(STATE_STEP)=="success" and d.get(SKIP_STEP) in (None,"skipped"):return "production"
    if d.get(RESULT_STEP)==d.get(STATE_STEP)=="skipped" and d.get(SKIP_STEP)=="success":return "skip"
    raise ValueError("rotation completion proof")

def run_kind(run):
    return kind(api(f"repos/{REPO}/actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100"))

def recent_success():
    obj=api(f"repos/{REPO}/actions/workflows/{SOURCE_ID}/runs?branch=main&status=success&per_page=100")
    runs=obj["workflow_runs"]
    if len(runs)!=min(obj["total_count"],100) or len({r["id"] for r in runs})!=len(runs):raise ValueError("run census")
    for r in runs:
        if r["workflow_id"]!=SOURCE_ID or r["head_branch"]!="main" or r["head_repository"]["full_name"]!=REPO or r["status"]!="completed" or r["conclusion"]!="success" or r["event"] not in ("schedule","workflow_dispatch"):
            raise ValueError("source identity")
        stamp(r["run_started_at"])
    return runs

def prior_actual(runs,classify,now,today_only):
    for run in sorted(runs,key=lambda r:(stamp(r["run_started_at"]),r["id"]),reverse=True):
        if today_only and stamp(run["run_started_at"]).date()!=now.date():continue
        category=classify(run)
        if category=="production":return run
        if category!="skip":raise ValueError("unknown run kind")
    return None

def last_production(now):
    runs=recent_success()
    result=prior_actual(runs,run_kind,now,False)
    if runs and result is None:raise ValueError("no proven production")
    return result

def main():
    if os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main":
        return 1
    try:
        now=datetime.now(timezone.utc);runs=recent_success()
        current=int(os.environ["GITHUB_RUN_ID"])
        runs=[r for r in runs if r["id"]!=current]
        prior=prior_actual(runs,run_kind,now,True)
        # Rerunning an already successful attempt must not rotate a second slice.
        attempt=int(os.environ["GITHUB_RUN_ATTEMPT"])
        if prior is None and attempt>1:
            for i in range(attempt-1,0,-1):
                old=api(f"repos/{REPO}/actions/runs/{current}/attempts/{i}")
                if old["conclusion"]=="success" and stamp(old["run_started_at"]).date()==now.date() and run_kind(old)=="production":
                    prior=old;break
        if prior is None and len(runs)>=100 and all(stamp(x["run_started_at"]).date()>=now.date() for x in runs):
            raise ValueError("day census incomplete")
        with Path(os.environ["GITHUB_OUTPUT"]).open("a",encoding="utf-8") as out:
            out.write("skip="+("true" if prior else "false")+"\n")
        print(json.dumps({"utc_day":now.date().isoformat(),"skip":bool(prior),"prior_run_id":prior["id"] if prior else None}))
        return 0
    except Exception:
        print("Rotation day gate: proof unavailable");return 1

if __name__=="__main__":raise SystemExit(main())
