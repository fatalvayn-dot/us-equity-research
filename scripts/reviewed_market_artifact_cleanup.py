"""List exact known market-data artifacts; delete only explicitly reviewed IDs."""
import argparse
from datetime import datetime
import json
import os
import re
import subprocess
from pathlib import Path

REPO="fatalvayn-dot/us-equity-research"
ALLOWED=frozenset({
    "valuation-source-state", "first-live-score-evidence", "valuation-cohort-rebuild-proof",
    "fresh100-first-live-financial-valuation-evidence",
    "fresh100-archived-score-replay", "adaptive-analyst-daily-evidence",
    "market-radar-pilot", "unified-aapl-proof", "us-five-evidence",
})
# Explicitly referenced original evidence and recent score baseline. Protect
# these until an independently reviewed evidence migration is approved.
PINNED=frozenset({13664443650,14825474340,15471737256,15700838071,
                  16481961953,16592823655,16481678369,16593745004})

def valid_id(value):
    return type(value) is int and 0<value<10**20

def inventory(items):
    if not isinstance(items,list):
        raise ValueError("incomplete artifact inventory")
    matches=[]
    seen=set()
    for x in items:
        if not isinstance(x,dict) or x.get("name") not in ALLOWED:
            continue
        i=x.get("id")
        if not valid_id(i) or i in seen:
            raise ValueError("invalid or duplicate artifact id")
        seen.add(i)
        when=datetime.fromisoformat(x["created_at"].replace("Z","+00:00"))
        if when.tzinfo is None or when.utcoffset() is None:
            raise ValueError("invalid creation time")
        size=x.get("size_in_bytes")
        if type(size) is not int or size<0:
            raise ValueError("invalid artifact size")
        run=x.get("workflow_run") or {}
        if not valid_id(run.get("id")):
            raise ValueError("artifact run missing")
        matches.append(dict(id=i,name=x["name"],created_at=when.isoformat(),size_in_bytes=size,
            expired=x.get("expired") is not False,run_id=run["id"],protected_reason="pinned_evidence" if i in PINNED else None))
    checkpoints=[x for x in matches if x["name"]=="valuation-source-state" and not x["expired"]]
    if checkpoints:
        newest=max(checkpoints,key=lambda x:(datetime.fromisoformat(x["created_at"]),x["id"]))
        newest["protected_reason"]=newest["protected_reason"] or "latest_continuation"
    return sorted(matches,key=lambda x:x["id"])

def selected_ids(raw):
    if not isinstance(raw,str) or not re.fullmatch(r"[1-9][0-9]{0,19}(?:\s*,\s*[1-9][0-9]{0,19})*",raw.strip()):
        raise ValueError("delete requires explicit comma-separated artifact IDs")
    ids=[int(x) for x in raw.strip().split(",")]
    if len(ids)>100 or len(set(ids))!=len(ids):
        raise ValueError("duplicate or excessive artifact selection")
    return ids

def execute(items,do_delete,raw_ids,*,get,delete):
    rows=inventory(items)
    result={"schema":"reviewed-market-artifact-cleanup-v1","inventory":rows,
            "mode":"delete" if do_delete is True else "list","deleted":[]}
    if do_delete is not True:
        return result
    ids=selected_ids(raw_ids)
    by_id={x["id"]:x for x in rows}
    for i in ids:
        x=by_id.get(i)
        if x is None or x["expired"] or x["protected_reason"]:
            raise ValueError("selection includes protected or nonallowlisted artifact")
    # Validate EVERY selected remote object's identity before the first DELETE.
    for i in ids:
        current=get(i)
        expected=by_id[i]
        if (not isinstance(current,dict) or current.get("id")!=i
                or current.get("name")!=expected["name"]
                or current.get("expired") is not False
                or (current.get("workflow_run") or {}).get("id")!=expected["run_id"]
                or i in PINNED):
            raise ValueError("artifact metadata changed")
    for i in ids:
        delete(i)
        result["deleted"].append(i)
        print(f"Deleted reviewed artifact ID {i}")
    return result

def api(*args):
    out=subprocess.run(["gh","api",*args],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                       check=True,timeout=90)
    return out.stdout

def list_all():
    pages=json.loads(api("--paginate","--slurp",f"repos/{REPO}/actions/artifacts?per_page=100"))
    if not isinstance(pages,list) or not pages or any(not isinstance(p.get("artifacts"),list) for p in pages):
        raise ValueError("incomplete artifact pages")
    rows=[x for page in pages for x in page["artifacts"]]
    if any(p.get("total_count")!=len(rows) for p in pages) or len({x.get("id") for x in rows})!=len(rows):
        raise ValueError("artifact listing changed during pagination")
    return rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--delete",action="store_true")
    args=parser.parse_args()
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":
        raise SystemExit("only authorized main repository")
    if args.delete and os.environ.get("DELETE_APPROVED")!="true":
        raise SystemExit("delete input is not true")
    result=execute(list_all(),args.delete,os.environ.get("ARTIFACT_IDS",""),
        get=lambda i:json.loads(api(f"repos/{REPO}/actions/artifacts/{i}")),
        delete=lambda i:api("--method","DELETE",f"repos/{REPO}/actions/artifacts/{i}"))
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a",encoding="utf-8") as out:
        out.write("## Reviewed market artifacts\n\n| ID | Name | Run | Bytes | Protection |\n|---|---|---|---|---|\n")
        for row in result["inventory"]:
            out.write(f"| {row['id']} | {row['name']} | {row['run_id']} | {row['size_in_bytes']} | {row['protected_reason'] or ('expired' if row['expired'] else 'review required')} |\n")
        out.write(f"\nMode: {result['mode']}; deleted IDs: {result['deleted']}\n")
    print(json.dumps(result,ensure_ascii=True))

if __name__=="__main__":
    main()
