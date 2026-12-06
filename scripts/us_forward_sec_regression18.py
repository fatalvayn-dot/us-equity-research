"""One bounded SEC replay of already known cases, never an independent holdout."""
import json
import os
from pathlib import Path

from equity_research.transport import HttpTransport, RateLimiter
from scripts.us_forward_sec_risk import INPUT, RISK_AS_OF, check_company

EXPECTED = {
    "PLTR":{"internal_controls":{"clear"}},
    "DVN":{"internal_controls":{"clear"}, "going_concern":{"clear","unknown"}},
    "SBET":{"going_concern":{"clear","unknown"}},
    "RVMD":{"internal_controls":{"clear"}},
    "ZS":{"customer_concentration":{"clear","unknown"}},
    "ASTS":{"nonrecurring_items":{"flagged","unknown"}},
    "EXP":{"cycle_peak":{"flagged","unknown"}},
    "ALAB":{"internal_controls":{"clear"}},
    "NVDA":{"internal_controls":{"flagged"},"late_filing":{"flagged"}},
}


def run():
    a=json.loads(INPUT.read_bytes())["rows"]
    holdout=json.loads(Path("docs/evidence/us-forward-sec-holdout-reference-round17.json").read_bytes())["rows"]
    roster={r["symbol"]:r for r in a}
    roster.update({r["symbol"]:{k:r[k] for k in ("symbol","issuer_id")} for r in holdout})
    limiter=RateLimiter(interval=.35)
    ua=os.environ["SEC_USER_AGENT"]
    sec=HttpTransport(user_agent=ua,allowed_hosts={"data.sec.gov"},limiter=limiter,
                      max_bytes=30_000_000,max_attempts=2)
    html=HttpTransport(user_agent=ua,allowed_hosts={"www.sec.gov"},accept="text/html",
                       limiter=limiter,max_bytes=30_000_000,max_attempts=2)
    output=[]
    for symbol,expected in EXPECTED.items():
        checks,missing,source=check_company(roster[symbol],sec,html)
        for name,allowed in expected.items():
            v=checks[name]
            output.append(dict(symbol=symbol,check=name,expected=sorted(allowed),result=v,
                 passed=v["state"] in allowed,missing_filings=missing,sec_source=source))
    return dict(schema="us-forward-sec-regression-round18-v1",risk_as_of=str(RISK_AS_OF),
                independent=False,checked=len(output),passed=sum(r["passed"] for r in output),rows=output)


if __name__=="__main__":
    r=run()
    Path("sec-risk-regression18.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print(f"{r['passed']}/{r['checked']} expected states; known cases, not a holdout.")
    if r["passed"]!=r["checked"]:
        raise SystemExit(1)
