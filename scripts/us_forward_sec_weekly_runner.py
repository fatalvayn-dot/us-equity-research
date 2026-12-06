"""Read-only GitHub worker; separate preregistration from evidence retrieval."""
import argparse
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from equity_research.providers import ProviderFailure
from equity_research.transport import HttpTransport, RateLimiter
from scripts.us_forward_sec_risk import check_company
from scripts.us_forward_sec_weekly import WEEKLY, build_receipt, cumulative, monday, verify


REQUEST_ROOT = WEEKLY / "requests"
DETECTOR_PATHS = (
    "scripts/us_forward_sec_risk.py", "src/equity_research/forward_sec_risk.py",
    "src/equity_research/concept_diagnostics.py", "src/equity_research/forward_valuation.py",
    "src/equity_research/cyclical_risk.py", "src/equity_research/fields.py",
    "src/equity_research/sector_policy.py", "src/equity_research/companyfacts.py",
    "src/equity_research/submissions.py", "src/equity_research/transport.py",
    "src/equity_research/models.py", "src/equity_research/providers.py",
)


def git(*args):
    return subprocess.run(["git",*args],capture_output=True,check=True).stdout


def load_request(head):
    if not re.fullmatch(r"[0-9a-f]{40}",head):
        raise ValueError("expected exact checked-out commit")
    if git("rev-parse","HEAD").decode().strip()!=head:
        raise ValueError("checked-out scanner commit mismatch")
    candidates=[]
    for path in git("diff-tree","--no-commit-id","--diff-filter=A","--name-only","-r",head).decode().splitlines():
        m=re.fullmatch(re.escape(REQUEST_ROOT.as_posix())+r"/(\d{4}-\d{2}-\d{2})\.json",path)
        if m:
            candidates.append((path,m.group(1)))
    if len(candidates)!=1:
        raise ValueError("one new weekly request required; never rerun an old week")
    path,week=candidates[0]
    record=json.loads(git("show",f"{head}:{path}"))
    monday(week)
    if record.get("week")!=week or record.get("schema")!="sec-risk-weekly-request-v1":
        raise ValueError("weekly request subject mismatch")
    if (WEEKLY/week/"receipt.json").exists():
        raise ValueError("weekly receipt already exists")
    return week,record["seal_commit"]


def scan_issuer_rows(identity_rows, as_of, sec, html):
    result={}
    for identity in identity_rows:
        try:
            checks,_,_=check_company(identity,sec,html,as_of=as_of)
        except (ValueError,KeyError,TypeError,AttributeError,ProviderFailure):
            checks={}
        result[identity["symbol"]]=checks
    return result


def run(head, out):
    week,seal=load_request(head)
    ref,ref_sha=verify(week,seal,head)  # Check against prior commit before contacting SEC.
    identities=[{k:r[k] for k in ("issuer_id","symbol")} for r in ref["rows"]]
    # Commit files from the parser and its direct SEC/evidence dependencies, not
    # unrelated broad-score/document edits, into the measurement version.
    index=git("ls-tree",head,*DETECTOR_PATHS)
    if len(index.splitlines())!=len(DETECTOR_PATHS) or index!=git("ls-tree",seal,*DETECTOR_PATHS):
        raise ValueError("detector source proof incomplete")
    code=sha256(index).hexdigest()
    as_of=date.fromisoformat(ref["risk_as_of"])
    limiter=RateLimiter(interval=.35)
    ua=os.environ["SEC_USER_AGENT"]
    sec=HttpTransport(user_agent=ua,allowed_hosts={"data.sec.gov"},limiter=limiter,
                      max_bytes=30_000_000,max_attempts=2)
    html=HttpTransport(user_agent=ua,allowed_hosts={"www.sec.gov"},accept="text/html",
                       limiter=limiter,max_bytes=30_000_000,max_attempts=2)
    observations=scan_issuer_rows(identities,as_of,sec,html)
    if sum(bool(x) and x.get("late_filing",{}).get("state") in {"clear","flagged"}
           for x in observations.values()) != len(identities):
        raise ValueError("SEC access or scope incomplete for the sample; no valid weekly performance receipt")
    receipt=build_receipt(week,seal,head,code,observations)
    if receipt["reference_sha256"]!=ref_sha:
        raise ValueError("reference changed during scan")
    older=[json.loads(p.read_bytes()) for p in sorted(WEEKLY.glob("*/receipt.json"))]
    results=cumulative([*older,receipt])
    out.mkdir(parents=True,exist_ok=True)
    for name,value in (("weekly-receipt.json",receipt),("weekly-cumulative.json",results),
                       ("weekly-observations.json",observations)):
        (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
    return receipt


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--head",required=True)
    p.add_argument("--out",type=Path,default=Path("sec-risk-weekly-out"))
    a=p.parse_args()
    r=run(a.head,a.out)
    print(f"{r['week']}: {len(r['issuer_ids'])} independent issuers and a sealed reference.")
