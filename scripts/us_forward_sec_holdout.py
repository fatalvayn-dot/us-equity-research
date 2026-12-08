"""Out-of-sample SEC validation. Run only after the exact reference was published."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path

from equity_research.forward_sec_risk import CHECKS, CRITICAL
from equity_research.providers import ProviderFailure
from equity_research.transport import HttpTransport, RateLimiter
from scripts.us_forward_sec_risk import INPUT, RISK_AS_OF, check_company


def compare(reference, observations):
    labels = Counter()
    strata = {"critical":Counter(),"info":Counter()}
    mismatches = []
    for row in reference:
        symbol = row["symbol"]
        for key in CHECKS:
            expected = row["checks"].get(key,{}).get("state","unknown")
            got = observations[symbol].get(key,{}).get("state","unknown")
            if expected not in {"flagged","clear","unknown"} or got not in {"flagged","clear","unknown"}:
                raise ValueError("invalid reference or prediction state")
            if expected == "unknown":
                name = "unverified_ref_flags" if got=="flagged" else "unverified_reference"
            elif expected == "flagged":
                name = "caught" if got=="flagged" else "missed"
            else:
                name = {"flagged":"false_positive","clear":"true_negative","unknown":"unresolved_negative"}[got]
            labels[name]+=1
            strata["critical" if key in CRITICAL else "info"][name]+=1
            if name in {"missed","false_positive","unverified_ref_flags","unresolved_negative"}:
                mismatches.append(dict(symbol=symbol,check=key,classification=name,expected=expected,observed=got))
    def totals(c):
        for k in ("caught","missed","false_positive","true_negative","unresolved_negative",
                  "unverified_ref_flags","unverified_reference"):
            c.setdefault(k,0)
        p=c["caught"]+c["missed"]
        n=c["true_negative"]+c["false_positive"]+c["unresolved_negative"]
        assessed_n=c["true_negative"]+c["false_positive"]
        return dict(c,reference_positives=p,reference_negatives=n,assessed_negatives=assessed_n,
                    recall=c["caught"]/p if p else None,miss_rate=c["missed"]/p if p else None,
                    false_positive_rate=c["false_positive"]/assessed_n if assessed_n else None,
                    negative_unresolved_rate=c["unresolved_negative"]/n if n else None)
    return dict(all=totals(labels),by_level={s:totals(c) for s,c in strata.items()},mismatches=mismatches)


def run(path, expected_sha):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected_sha:
        raise ValueError("precommitted reference hash mismatch")
    reference=json.loads(raw)
    if reference["risk_as_of"] != str(RISK_AS_OF):
        raise ValueError("holdout reference cutoff mismatch")
    rows=reference["rows"]
    previously_scanned={row["issuer_id"] for row in json.loads(INPUT.read_text())["rows"]}
    data=Path("data/analyst")
    previously_scanned.update(r["issuer_id"] for r in json.loads(
        (data/"us-forward-theme-review-queue.json").read_text())["members"])
    scored={(r["issuer_id"],r["symbol"]) for r in json.loads(
        (data/"us-forward-scored-input.json").read_text())["scores"]}
    with gzip.open(data/"us-forward-classifications.json.gz","rb") as file:
        classifications = file.read()
    selection = reference["selection"]
    seed = selection["seed"]
    if seed != "20261206:round17" or sha256(classifications).hexdigest()!=selection["source_sha256"]:
        raise ValueError("seed or classification input mismatch")
    classified = json.loads(classifications)["records"]
    sectors={(r["issuer_id"],r["symbol"]):r["sector"] for r in classified}
    skip={r["issuer_id"] for r in classified if r["symbol"] in selection["excluded_symbols"]}
    if not previously_scanned.intersection({p[0] for p in sectors}) <= skip:
        raise ValueError("the reference's exclusions miss a known list")
    groups=defaultdict(list)
    def seeded(value):
        return sha256(f"{seed}:{value}".encode("utf-8")).hexdigest()
    for (cik,symbol),sector in sorted(sectors.items(),key=lambda p:seeded(f"issuer:{p[0][0]}:{p[0][1]}")):
        if cik not in skip and sector and sector!="unclassified" and (cik,symbol) in scored:
            if not any(x[0]==cik for x in groups[sector]):
                groups[sector].append((cik,symbol))
    extra=sorted((sector for sector in groups if len(groups[sector])>1),key=lambda k:seeded(f"sector:{k}"))[:9]
    reproduced={g[0] for g in groups.values()} | {groups[k][1] for k in extra}
    roster={(r["issuer_id"],r["symbol"]) for r in rows}
    ciks={r["issuer_id"] for r in rows}
    if (len(rows)!=20 or len(ciks)!=20 or len({r["symbol"] for r in rows})!=20
            or ciks & previously_scanned or not roster <= scored
            or len(groups)!=11 or sum(len(g) for g in groups.values())!=selection["eligible_issuers"]
            or roster!=reproduced):
        raise ValueError("holdout must be 20 distinct non-A issuers")
    ua=os.environ["SEC_USER_AGENT"]
    limiter=RateLimiter(interval=.35)
    json_client=HttpTransport(user_agent=ua,allowed_hosts={"data.sec.gov"},limiter=limiter,
                              max_bytes=30_000_000,max_attempts=2)
    html_client=HttpTransport(user_agent=ua,allowed_hosts={"www.sec.gov"},accept="text/html",
                              limiter=limiter,max_bytes=30_000_000,max_attempts=2)
    observations={}
    errors={}
    # The detector only receives issuer identity, never labels or their source links.
    for source in rows:
        row={k:source[k] for k in ("issuer_id","symbol")}
        try:
            checks,missing,_=check_company(row,json_client,html_client)
            observations[row["symbol"]]=checks
            if missing:
                errors[row["symbol"]]=missing
        except (ValueError,KeyError,TypeError,AttributeError,ProviderFailure) as exc:
            observations[row["symbol"]]={}
            errors[row["symbol"]]=[type(exc).__name__]
    return dict(schema="us-forward-sec-holdout-round17-v1",reference_sha256=expected_sha,
                risk_as_of=str(RISK_AS_OF),population=len(rows),observations=observations,
                missing_filing_evidence=errors,metrics=compare(rows,observations))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--sha",required=True)
    p.add_argument("--out",type=Path,default=Path("sec-risk-holdout-receipt.json"))
    a=p.parse_args()
    receipt=run(a.reference,a.sha)
    a.out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(receipt["metrics"]["all"],ensure_ascii=False))
