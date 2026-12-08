"""Read-only weekly SEC validation. No network, live ledger, or scoring changes.

Stage 1: plan from pinned scored/classification files; commit new plan on v2.
Stage 2: another reviewer writes source-linked reference.json matching the plan;
         commit it with reference.sha256 before any scanner execution.
Stage 3: verify checks both files and their Git ancestry; send ONLY identities and
         cutoff to the scanner, then make a receipt with compare().
Stage 4: report aggregates nonoverlapping, proven receipts; retain prior versions.
A missing stage is pending, never a completed validation.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import gzip
import json
from math import sqrt
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse

V1 = Path("data/analyst/us-forward-scored-input.json")
CLASS = Path("data/analyst/us-forward-classifications.json.gz")
EVIDENCE = Path("docs/evidence")
WEEKLY = EVIDENCE / "us-forward-sec-weekly"
R17 = EVIDENCE / "us-forward-sec-holdout-reference-round17.json"
A = EVIDENCE / "us-forward-a-numeric-proof-round16.json"
B = Path("data/analyst/us-forward-theme-review-queue.json")
CHECKS = ("late_filing","auditor_or_restatement","going_concern","internal_controls",
          "trading_halt","hard_exclusion_suspicion","customer_concentration","cycle_peak",
          "material_acquisition","nonrecurring_items","share_classes")
CRITICAL = set(CHECKS[:6])
CIK = re.compile(r"[0-9]{10}")
SHA = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
STATE = {"flagged","clear","unknown"}


def digest(raw):
    return sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def canonical(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()


def sealed_write(path, obj):
    raw=canonical(obj)
    path.parent.mkdir(parents=True,exist_ok=True)
    try:
        with path.open("xb") as f:
            f.write(raw)
    except FileExistsError:
        if path.read_bytes()!=raw:
            raise ValueError(f"existing sealed record differs: {path}")


def monday(week):
    day=date.fromisoformat(week)
    if day.isoformat()!=week or day.weekday()!=0:
        raise ValueError("use an ISO Monday as validation week")
    return day


def pair(row):
    p=(row.get("issuer_id"),row.get("symbol"))
    if (not isinstance(p[0],str) or not CIK.fullmatch(p[0]) or p[0]=="0000000000"
            or not isinstance(p[1],str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,11}",p[1])):
        raise ValueError("invalid issuer/ticker pair")
    return p


def pick(week, cutoff, scored, classified, excluded, *, size=20):
    if date.fromisoformat(cutoff)>monday(week):
        raise ValueError("risk cutoff may not be later than the sample week start")
    eligible={pair(row) for row in scored}
    by_issuer={}
    seed=f"sec-holdout-weekly-v1:{week}"
    h=lambda x:digest(f"{seed}:{x}".encode())
    for row in sorted(classified,key=lambda r:h(":".join(pair(r)))):
        cik,ticker=pair(row)
        sector=row.get("sector")
        if (cik not in excluded and cik not in by_issuer and (cik,ticker) in eligible
                and isinstance(sector,str) and sector and sector!="unclassified"):
            by_issuer[cik]={"issuer_id":cik,"symbol":ticker,"sector":sector}
    strata=defaultdict(list)
    for row in by_issuer.values():
        strata[row["sector"]].append(row)
    if len(by_issuer)<size:
        raise ValueError(f"fresh sample exhausted: {len(by_issuer)}/{size}")
    if len(strata)<min(8,size):
        raise ValueError("insufficient sector coverage for a new independent sample")
    order=sorted(strata,key=lambda s:h(f"sector:{s}"))
    chosen=[]
    for i in range(size):
        for sector in order:
            bucket=strata[sector]
            if i<len(bucket):
                chosen.append(bucket[i])
                if len(chosen)==size:
                    return dict(schema="sec-risk-weekly-plan-v1",week=week,risk_as_of=cutoff,seed=seed,
                                eligible_issuers=len(by_issuer),excluded_issuers=len(excluded),rows=chosen)
    raise AssertionError("eligible pool did not fill")


def is_scored(row):
    try:
        value=Decimal(str(row.get("score")))
        return row.get("score_type")!="unscored" and value.is_finite() and 0<=value<=100
    except InvalidOperation:
        return False


def enroll(week,cutoff,score_path,class_path,additional_seen):
    # All ever planned samples (even failed or cancelled) leave the eligible pool.
    # Round-17 exclusions encode known A-v1 and individual development/probe issuers.
    history=load(R17)
    score=score_path.read_bytes()
    classifications=gzip.decompress(class_path.read_bytes())
    classes=json.loads(classifications)["records"]
    extra={r["issuer_id"] for r in classes if r["symbol"] in history["selection"]["excluded_symbols"]}
    sources=[R17,A,B,*additional_seen,*(p for p in sorted(WEEKLY.glob("*/plan.json")) if p.parent.name!=week)]
    for p in sources:
        document=load(p)
        rows=document["members"] if p==B else document["rows"]
        extra.update(pair(row)[0] for row in rows)
    plan=pick(week,cutoff,[row for row in json.loads(score)["scores"] if is_scored(row)],classes,extra)
    plan["input_sha256"]={str(score_path):digest(score),str(class_path):digest(classifications)}
    plan["seen_source_sha256"]={str(p):digest(p.read_bytes()) for p in sources}
    return plan


def evidence_url(url):
    p=urlparse(url)
    return p.scheme=="https" and p.netloc in {"sec.gov","www.sec.gov","data.sec.gov"} and bool(p.path)


def verify_data(plan, raw_ref, expected_hash):
    if not SHA.fullmatch(expected_hash) or digest(raw_ref)!=expected_hash:
        raise ValueError("manual reference SHA-256 mismatch")
    ref=json.loads(raw_ref)
    if (plan["week"]!=ref.get("week") or plan["risk_as_of"]!=ref.get("risk_as_of")
            or ref.get("schema")!="sec-risk-weekly-reference-v1"):
        raise ValueError("manual reference scope mismatch")
    planned=[pair(x) for x in plan["rows"]]
    given=[pair(x) for x in ref["rows"]]
    if len(planned)!=20 or any(len({p[i] for p in planned})!=20 for i in (0,1)) or sorted(planned)!=sorted(given):
        raise ValueError("reference must label the exact fresh 20 issuers")
    adjudicated=0
    for r in ref["rows"]:
        if set(r["checks"])!=set(CHECKS):
            raise ValueError("reference requires all checks; use explicit unknown if necessary")
        for item in r["checks"].values():
            if item.get("state") not in STATE or not str(item.get("note") or "").strip():
                raise ValueError("invalid status or missing independent rationale")
            if item["state"]!="unknown":
                if not any(isinstance(u,str) and evidence_url(u) for u in item.get("sources",[])):
                    raise ValueError("adjudicated reference requires a primary SEC source")
                adjudicated+=1
    if not adjudicated:
        raise ValueError("all-unknown reference is not ready for a validation run")
    return ref


def git(*args):
    return subprocess.run(["git",*args],check=True,capture_output=True).stdout


def verify(week, seal_commit, run_commit):
    if (not COMMIT.fullmatch(seal_commit) or not COMMIT.fullmatch(run_commit) or seal_commit==run_commit):
        raise ValueError("a distinct prior full reference commit is required")
    monday(week)
    folder=WEEKLY/week
    for name in ("plan.json","reference.json","reference.sha256"):
        path=folder/name
        committed=git("show",f"{seal_commit}:{path.as_posix()}")
        if committed!=path.read_bytes() or committed!=git("show",f"{run_commit}:{path.as_posix()}"):
            raise ValueError(f"precommitted bytes do not match scanner input: {path}")
    git("merge-base","--is-ancestor",seal_commit,run_commit)
    # Hash file consists of one checksum (or sha256sum format).
    fields=(folder/"reference.sha256").read_bytes().split()
    if not fields:
        raise ValueError("reference SHA-256 file is empty")
    expected_hash=fields[0].decode("ascii")
    plan=load(folder/"plan.json")
    ref=verify_data(plan,(folder/"reference.json").read_bytes(),expected_hash)
    return ref,expected_hash


def compare(ref, observations):
    if set(observations)!={r["symbol"] for r in ref["rows"]}:
        raise ValueError("scanner evidence must enumerate the exact 20 planned symbols")
    counts={"critical":Counter(),"info":Counter()}
    differences=[]
    for row in ref["rows"]:
        for key in CHECKS:
            target=row["checks"][key]["state"]
            got=observations[row["symbol"]].get(key,{}).get("state","unknown")
            if got in {"human_review","review","insan incelemesi"}:
                got="unknown"
            if got not in STATE:
                raise ValueError("unknown detector state")
            c=counts["critical" if key in CRITICAL else "info"]
            if target=="flagged":
                kind="caught" if got=="flagged" else "missed"
            elif target=="clear":
                kind={"flagged":"false_positive","clear":"true_negative","unknown":"unresolved_negative"}[got]
            else:
                kind="unverified_ref_flags" if got=="flagged" else "unverified_reference"
            c[kind]+=1
            if kind in {"missed","false_positive","unresolved_negative","unverified_ref_flags"}:
                differences.append(dict(symbol=row["symbol"],check=key,classification=kind,observed=got,expected=target))
    return counts,differences


def wilson95(count,total):
    if not isinstance(count,int) or not isinstance(total,int) or not 0<=count<=total:
        raise ValueError("invalid Wilson denominator")
    if not total:
        return None
    z=1.959963984540054
    p=count/total
    scale=1+z*z/total
    mid=(p+z*z/(2*total))/scale
    half=z*sqrt(p*(1-p)/total+z*z/(4*total*total))/scale
    return [max(0,mid-half),min(1,mid+half)]


def metrics(counts):
    c=Counter(counts)
    c.update({k:0 for k in ("caught","missed","false_positive","true_negative",
                            "unresolved_negative","unverified_ref_flags","unverified_reference") if k not in c})
    positives=c["caught"]+c["missed"]
    negatives=c["true_negative"]+c["false_positive"]
    def m(n,d):
        return dict(numerator=n,denominator=d,rate=n/d if d else None,wilson95=wilson95(n,d))
    return dict(counts=dict(c),reference_positives=positives,reference_negatives=negatives+c["unresolved_negative"],
                recall=m(c["caught"],positives),miss=m(c["missed"],positives),
                false_positive=m(c["false_positive"],negatives),
                negative_unresolved=m(c["unresolved_negative"],negatives+c["unresolved_negative"]))


def build_receipt(week,seal_commit,run_commit,detector_sha256,observations):
    if not SHA.fullmatch(detector_sha256):
        raise ValueError("version the exact detector before comparing")
    ref,hash_=verify(week,seal_commit,run_commit)
    levels,differences=compare(ref,observations)
    return dict(schema="sec-risk-weekly-receipt-v1",week=week,reference_commit=seal_commit,
                run_commit=run_commit,reference_sha256=hash_,detector_sha256=detector_sha256,
                issuer_ids=sorted(r["issuer_id"] for r in ref["rows"]),
                counts=levels,differences=differences)


def cumulative(receipts):
    seen=set()
    weeks=set()
    total={"critical":Counter(),"info":Counter()}
    versions={}
    for x in sorted(receipts,key=lambda r:r["week"]):
        if (x["schema"]!="sec-risk-weekly-receipt-v1" or not SHA.fullmatch(x["reference_sha256"])
                or not SHA.fullmatch(x["detector_sha256"]) or not COMMIT.fullmatch(x["run_commit"])
                or not COMMIT.fullmatch(x["reference_commit"]) or x["run_commit"]==x["reference_commit"]):
            raise ValueError("receipt is missing immutable provenance")
        monday(x["week"])
        issuers=set(x["issuer_ids"])
        if (len(x["issuer_ids"])!=20 or len(issuers)!=20 or seen & issuers
                or x["week"] in weeks or not all(CIK.fullmatch(i) and i!="0000000000" for i in issuers)):
            raise ValueError("duplicate or invalid sample; do not double-count")
        seen.update(issuers)
        weeks.add(x["week"])
        by_version=versions.setdefault(x["detector_sha256"],
                                      {"weeks":[],"critical":Counter(),"info":Counter()})
        by_version["weeks"].append(x["week"])
        for level in total:
            values=x["counts"][level]
            expected_checks=len(CRITICAL) if level=="critical" else len(CHECKS)-len(CRITICAL)
            if (set(values)-set(metrics({})["counts"]) or any(type(v) is not int or v<0 for v in values.values())
                    or sum(values.values())!=20*expected_checks):
                raise ValueError("invalid number of issuer/check observations")
            total[level].update(values)
            by_version[level].update(values)
    show=lambda d:dict(critical=metrics(d["critical"]),info=metrics(d["info"]),
                       all=metrics(d["critical"]+d["info"]))
    return dict(schema="sec-risk-weekly-cumulative-v1",weeks=sorted(weeks),issuers=len(seen),
                totals_all_versions=show(total),
                by_detector={k:dict(weeks=v["weeks"],**show(v)) for k,v in versions.items()},
                caveat=("Separate denominators; manual unknown labels are not negatives. "
                        "Wilson 95% intervals are descriptive per check, not cluster-adjusted for dependence "
                        "within issuers, and never a population accuracy claim. Mixed versions are shown separately."))


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    plan=sub.add_parser("plan")
    plan.add_argument("week")
    plan.add_argument("--cutoff",required=True)
    plan.add_argument("--scores",type=Path,default=V1)
    plan.add_argument("--classifications",type=Path,default=CLASS)
    plan.add_argument("--seen",nargs="*",type=Path,default=[])
    for cmd in ("verify","compare"):
        verify_=sub.add_parser(cmd)
        verify_.add_argument("week")
        verify_.add_argument("--seal-commit",required=True)
        verify_.add_argument("--run-commit",required=True)
        if cmd=="compare":
            verify_.add_argument("--observations",type=Path,required=True)
            verify_.add_argument("--detector-sha256",required=True)
            verify_.add_argument("--out",type=Path,required=True)
    report=sub.add_parser("report")
    report.add_argument("receipts",nargs="+",type=Path)
    return p


def main():
    args=parser().parse_args()
    if args.command=="plan":
        doc=enroll(args.week,args.cutoff,args.scores,args.classifications,args.seen)
        sealed_write(WEEKLY/args.week/"plan.json",doc)
        print(canonical(doc).decode(),end="")
    elif args.command=="verify":
        ref,hash_=verify(args.week,args.seal_commit,args.run_commit)
        identities=[dict(zip(("issuer_id","symbol"),pair(r))) for r in ref["rows"]]
        print(canonical(dict(week=args.week,risk_as_of=ref["risk_as_of"],
                             reference_sha256=hash_,rows=identities)).decode(),end="")
    elif args.command=="compare":
        result=build_receipt(args.week,args.seal_commit,args.run_commit,
                             args.detector_sha256,load(args.observations))
        sealed_write(args.out,result)
    else:
        print(canonical(cumulative([load(p) for p in args.receipts])).decode(),end="")


if __name__=="__main__":
    main()
