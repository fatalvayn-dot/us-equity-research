"""Append-only permanent derived score batches, independent of all other ledgers."""
from datetime import date, datetime, timezone, timedelta
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.rotating_preliminary_v3 import (
    frozen_members, validate_report, validate_row, PRELIMINARY_MODEL_VERSION,
    BATCH_SIZE, ROW_KEYS, REPO,
)

from scripts.annual_input_map import EXTRA as MAP_EXTRA

BRANCH = "us-score-ledger"
SOURCE_ID = 451014319
SOURCE_ARTIFACT = "rotating-preliminary-v3-derived"
FIRST_DAY = date(2026, 12, 12)
GENESIS = "0"*64
SCHEMA = "us-score-ledger-v1"
RECEIPT_SCHEMA = "us-score-ledger-receipt-v1"
RECEIPT_ARTIFACT = "us-score-ledger-receipt"
META_KEYS = {"run_id","run_attempt","run_started_at","artifact_id","artifact_sha256"}
EXTRA_KEYS = {"issuer_id","model","session","run_id","run_started_at","previous_hash","hash"}
BATCH_KEYS = {"schema","sequence","meta","rows"}
HEX = re.compile(r"[0-9a-f]{64}")
FILE = re.compile(r"([0-9]{12})-([1-9][0-9]{0,19})\.json")

def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)

def digest(obj):
    return sha256(canonical(obj).encode()).hexdigest()

def loads(raw):
    def pairs(items):
        obj={}
        for k,v in items:
            if k in obj:raise ValueError("duplicate JSON key")
            obj[k]=v
        return obj
    def invalid(_):
        raise ValueError("nonfinite JSON")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)

def stamp(s):
    if not isinstance(s,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|\+00:00)",s):
        raise ValueError("UTC timestamp")
    return datetime.fromisoformat(s.replace("Z","+00:00"))

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:
        raise ValueError("session date")
    return date.fromisoformat(s)

def positive(x):
    return type(x) is int and 0<x<10**20

def validate_meta(meta):
    if not isinstance(meta,dict) or set(meta)!=META_KEYS:
        raise ValueError("run metadata schema")
    if not all(positive(meta[k]) for k in ("run_id","run_attempt","artifact_id")):
        raise ValueError("run identifiers")
    if not isinstance(meta["artifact_sha256"],str) or not HEX.fullmatch(meta["artifact_sha256"]):
        raise ValueError("artifact digest")
    if stamp(meta["run_started_at"]).date()<FIRST_DAY:
        raise ValueError("run before ledger epoch")

def validate_batch(batch,members,sequence,previous):
    if not isinstance(batch,dict) or set(batch)!=BATCH_KEYS or batch["schema"]!=SCHEMA or type(batch["sequence"]) is not int or batch["sequence"]!=sequence:
        raise ValueError("batch sequence")
    meta=batch["meta"];validate_meta(meta)
    rows=batch["rows"]
    if not isinstance(rows,list) or len(rows)!=BATCH_SIZE:
        raise ValueError("batch census")
    symbols=set(members.values());seen=set();session=None
    for row in rows:
        if not isinstance(row,dict) or set(row) not in (ROW_KEYS|EXTRA_KEYS,ROW_KEYS|EXTRA_KEYS|MAP_EXTRA):
            raise ValueError("persistent row schema")
        validate_row({k:row[k] for k in row if k in ROW_KEYS|MAP_EXTRA},symbols)
        cik=row["issuer_id"]
        if not isinstance(cik,str) or not re.fullmatch(r"[0-9]{10}",cik) or members.get(cik)!=row["symbol"] or cik in seen:
            raise ValueError("issuer identity")
        seen.add(cik)
        if row["model"]!=PRELIMINARY_MODEL_VERSION or row["run_id"]!=meta["run_id"] or type(row["run_id"]) is not int or row["run_started_at"]!=meta["run_started_at"]:
            raise ValueError("run binding")
        d=day(row["session"])
        if d.weekday()>4 or d>stamp(meta["run_started_at"]).date() or (session is not None and d!=session):
            raise ValueError("session binding")
        session=d
        if row["previous_hash"]!=previous or row["hash"]!=digest({"sequence":sequence,"meta":meta,"row":{k:v for k,v in row.items() if k!="hash"}}):
            raise ValueError("chain integrity")
        previous=row["hash"]
    return previous

def verify(batches,members):
    previous=GENESIS;ids=set();artifacts=set()
    for sequence,batch in enumerate(batches,1):
        previous=validate_batch(batch,members,sequence,previous)
        meta=batch["meta"]
        if meta["run_id"] in ids or meta["artifact_id"] in artifacts:
            raise ValueError("duplicate source")
        ids.add(meta["run_id"]);artifacts.add(meta["artifact_id"])
    return previous

def append_batch(batches,report,meta,members):
    previous=verify(batches,members)
    validate_meta(meta)
    if any(b["meta"]["run_id"]==meta["run_id"] for b in batches):
        return None
    if any(b["meta"]["artifact_id"]==meta["artifact_id"] for b in batches):
        raise ValueError("duplicate artifact")
    if not isinstance(report,dict) or not isinstance(report.get("rows"),list) or len(report["rows"])!=BATCH_SIZE:
        raise ValueError("source census")
    symbols={r["symbol"] for r in report["rows"]}
    if not symbols<=set(members.values()) or len(symbols)!=BATCH_SIZE:
        raise ValueError("source issuer binding")
    validate_report(report,symbols)
    for k in ("attempted","scored","unscored_with_reason","equity_issuers","universe_symbols"):
        if type(report[k]) is not int:raise ValueError("report counter type")
    if type(report["coverage_pct"]) not in (int,float):raise ValueError("report percentage type")
    by_symbol={s:c for c,s in members.items()}
    sequence=len(batches)+1;rows=[]
    for source in report["rows"]:
        row={**{k:source[k] for k in source if k in ROW_KEYS|MAP_EXTRA},"issuer_id":by_symbol[source["symbol"]],
             "model":PRELIMINARY_MODEL_VERSION,"session":report["session"],
             "run_id":meta["run_id"],"run_started_at":meta["run_started_at"],"previous_hash":previous}
        row["hash"]=digest({"sequence":sequence,"meta":meta,"row":row})
        previous=row["hash"];rows.append(row)
    batch={"schema":SCHEMA,"sequence":sequence,"meta":dict(meta),"rows":rows}
    validate_batch(batch,members,sequence,rows[0]["previous_hash"])
    return batch

def source_ok(run):
    try:
        return (type(run["workflow_id"]) is int and run["workflow_id"]==SOURCE_ID
                and positive(run["id"]) and positive(run["run_attempt"])
                and stamp(run["run_started_at"]).date()>=FIRST_DAY
                and run["head_branch"]=="main" and run["head_repository"]["full_name"]==REPO
                and run["status"]=="completed" and run["conclusion"]=="success"
                and run["event"] in ("schedule","workflow_dispatch"))
    except (KeyError,TypeError,ValueError,AttributeError):
        return False

def decode_artifact(data,expected_sha):
    if len(data)>2_000_000 or not HEX.fullmatch(expected_sha) or sha256(data).hexdigest()!=expected_sha:
        raise ValueError("artifact digest mismatch")
    with ZipFile(BytesIO(data)) as archive:
        info=archive.infolist()
        if len(info)!=1 or info[0].filename!="results.json" or info[0].file_size>2_000_000:
            raise ValueError("artifact layout")
        return loads(archive.read(info[0]))

def command(args, cwd=None, timeout=90, check=True):
    p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if check and p.returncode!=0:raise ValueError("command failed")
    return p

def api(path,paginate=False):
    args=["gh","api"]
    if paginate:args+=["--paginate","--slurp"]
    return command(args+[path]).stdout

def successful_runs(now):
    # Reconcile all history since the first accepted L3 run, not just the
    # newest artifact. Monthly windows avoid GitHub's filtered 1000-run cap.
    runs={};start=FIRST_DAY
    while start<=now.date():
        end=min(now.date(),start+timedelta(days=29))
        pages=loads(api(f"repos/{REPO}/actions/workflows/{SOURCE_ID}/runs?branch=main&status=success&created={start.isoformat()}..{end.isoformat()}&per_page=100",True))
        if not isinstance(pages,list) or not pages:
            raise ValueError("run listing")
        items=[r for page in pages for r in page["workflow_runs"]]
        totals={page["total_count"] for page in pages}
        if len(totals)!=1 or len(items)!=next(iter(totals)) or len(items)>=1000 or len({r["id"] for r in items})!=len(items):
            raise ValueError("incomplete run listing")
        for run in items:
            if not source_ok(run):raise ValueError("unexpected source run")
            if run["id"] in runs:raise ValueError("duplicate run in listing")
            runs[run["id"]]=run
        start=end+timedelta(days=1)
    return sorted(runs.values(),key=lambda r:(stamp(r["run_started_at"]),r["id"]))

def source_report(run):
    # Validate exact successful workflow run again before trusting its artifact.
    current=loads(api(f"repos/{REPO}/actions/runs/{run['id']}"))
    if not source_ok(current) or current["id"]!=run["id"] or current["run_attempt"]!=run["run_attempt"]:
        raise ValueError("source run changed")
    pages=loads(api(f"repos/{REPO}/actions/runs/{run['id']}/artifacts?per_page=100",True))
    items=[a for page in pages for a in page["artifacts"]]
    totals={page["total_count"] for page in pages}
    if len(totals)!=1 or len(items)!=next(iter(totals)) or len({a["id"] for a in items})!=len(items):
        raise ValueError("artifact listing")
    matches=[a for a in items if a["name"]==SOURCE_ARTIFACT]
    if len(matches)!=1 or matches[0]["expired"] is not False:
        raise ValueError("source artifact unavailable")
    a=matches[0];h=a.get("digest")
    if not positive(a["id"]) or not isinstance(h,str) or not h.startswith("sha256:") or not HEX.fullmatch(h[7:]):
        raise ValueError("source artifact proof")
    data=api(f"repos/{REPO}/actions/artifacts/{a['id']}/zip")
    report=decode_artifact(data,h[7:])
    return report,{"run_id":run["id"],"run_attempt":run["run_attempt"],"run_started_at":run["run_started_at"],
                   "artifact_id":a["id"],"artifact_sha256":h[7:]}

def read_batches(root,members):
    entries=sorted(root.iterdir(),key=lambda p:p.name)
    batches=[]
    for p in entries:
        if p.name==".git":continue
        match=FILE.fullmatch(p.name)
        if not match or p.is_symlink() or not p.is_file() or p.stat().st_size>2_000_000:
            raise ValueError("unexpected ledger path")
        batch=loads(p.read_bytes())
        if int(match[1])!=len(batches)+1 or int(match[2])!=batch["meta"]["run_id"]:
            raise ValueError("ledger filename binding")
        batches.append(batch)
    verify(batches,members)
    return batches

def git(*args,cwd=None,check=True):
    return command(["git",*args],cwd=cwd,check=check).stdout.decode().strip()

def remote_head():
    text=git("ls-remote","--heads","origin","refs/heads/"+BRANCH)
    if not text:return None
    parts=text.split()
    if len(parts)!=2 or not re.fullmatch(r"[0-9a-f]{40}",parts[0]) or parts[1]!="refs/heads/"+BRANCH:
        raise ValueError("unexpected ledger ref")
    return parts[0]

def proven_skip(run,batches,classify=None):
    from scripts.rotation_day_gate import run_kind
    classify=classify or run_kind
    if not any(b["meta"]["run_id"]!=run["id"] and
               stamp(b["meta"]["run_started_at"]).date()==stamp(run["run_started_at"]).date() and
               stamp(b["meta"]["run_started_at"])<=stamp(run["run_started_at"]) for b in batches):
        return False
    return classify(run)=="skip"

def make_receipt(summary,prior_hash,run_id,run_attempt):
    if not positive(run_id) or not positive(run_attempt) or not HEX.fullmatch(prior_hash):
        raise ValueError("ledger receipt identity")
    if summary["status"]!="verified" or summary["missing_run_ids"]!=[]:
        raise ValueError("unverified ledger receipt")
    return {"schema":RECEIPT_SCHEMA,"ledger_run_id":run_id,"ledger_run_attempt":run_attempt,
            "prior_head_hash":prior_hash,"summary":summary}

def reconcile(now,members):
    runs=successful_runs(now)
    old=remote_head()
    with TemporaryDirectory() as temp:
        root=Path(temp)/"ledger"
        if old:
            git("fetch","--no-tags","--depth=1","origin","refs/heads/"+BRANCH)
            if git("rev-parse","FETCH_HEAD")!=old:raise ValueError("ledger ref changed")
            git("worktree","add","--detach",str(root),old)
        else:
            git("worktree","add","--detach",str(root),"HEAD")
        try:
            if not old:
                git("switch","--orphan",BRANCH,cwd=root)
            batches=read_batches(root,members)
            prior_hash=verify(batches,members)
            known={b["meta"]["run_id"] for b in batches};added=0;missing=[];skips=0
            for run in runs:
                if run["id"] in known:continue
                try:
                    if proven_skip(run,batches):
                        skips+=1;continue
                    report,meta=source_report(run)
                    batch=append_batch(batches,report,meta,members)
                except (ValueError,KeyError,TypeError,AttributeError,OSError,subprocess.SubprocessError):
                    missing.append(run["id"]);continue
                if batch is None:raise ValueError("unexpected duplicate")
                name=f"{batch['sequence']:012d}-{run['id']}.json"
                with (root/name).open("x",encoding="utf-8") as out:
                    out.write(canonical(batch)+"\n")
                git("add","--",name,cwd=root)
                batches.append(batch);known.add(run["id"]);added+=1
            # Validate every prior and new row again from serialized files.
            readback=read_batches(root,members)
            if readback!=batches:raise ValueError("ledger readback")
            if added:
                git("-c","user.name=score-ledger[bot]","-c","user.email=score-ledger@users.noreply.github.com",
                    "commit","-m","Append verified derived score runs",cwd=root)
                head=git("rev-parse","HEAD",cwd=root)
                if remote_head()!=old:raise ValueError("ledger changed before push")
                # Normal, non-force push to this exact branch only.
                git("push","origin","HEAD:refs/heads/"+BRANCH,cwd=root)
                if remote_head()!=head:raise ValueError("remote readback")
            summary={"status":"missing_source_runs" if missing else "verified",
                     "archived_runs":len(batches),"appended_runs":added,
                     "records":len(batches)*BATCH_SIZE,"missing_run_ids":missing,"verified_skip_runs":skips,
                     "head_hash":verify(batches,members)}
            if not missing:
                path=Path(os.environ["SCORE_LEDGER_RECEIPT_PATH"])
                receipt=make_receipt(summary,prior_hash,int(os.environ["GITHUB_RUN_ID"]),
                                     int(os.environ["GITHUB_RUN_ATTEMPT"]))
                with path.open("x",encoding="utf-8") as out:
                    out.write(canonical(receipt)+"\n")
            print(canonical(summary))
            return 2 if missing else 0
        finally:
            git("worktree","remove","--force",str(root),check=False)

def main():
    if (os.getenv("GITHUB_REPOSITORY")!=REPO or os.getenv("GITHUB_REF")!="refs/heads/main"
            or os.getenv("GITHUB_WORKFLOW_REF")!=REPO+"/.github/workflows/us-score-ledger.yml@refs/heads/main"
            or os.getenv("GITHUB_EVENT_NAME") not in ("workflow_run","workflow_dispatch","schedule")):
        print("Score ledger blocked: workflow boundary");return 1
    try:
        now=datetime.now(timezone.utc)
        if os.getenv("GITHUB_EVENT_NAME")=="workflow_run":
            event=loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
            if not source_ok(event["workflow_run"]):raise ValueError("source event")
        return reconcile(now,frozen_members(now))
    except Exception:
        print("Score ledger blocked: validation, access or persistence failure");return 1

if __name__=="__main__":raise SystemExit(main())
