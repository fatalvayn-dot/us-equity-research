"""Read-only paired comparison of original first 134 issuers on identical fresh inputs."""
from collections import Counter
from datetime import datetime,timezone,timedelta
import json,os
from pathlib import Path
from time import monotonic
from scripts import rotating_preliminary_v3 as r
from scripts import annual_input_map as m
from scripts.score_ledger import read_batches
from equity_research.preliminary import CORE_WEIGHTS

def main():
    if os.getenv("GITHUB_REPOSITORY")!=r.REPO or os.getenv("GITHUB_REF") not in ("refs/heads/main","refs/heads/radar/n1-input-map"):
        return 1
    try:
        now=datetime.now(timezone.utc);deadline=monotonic()+r.RUNTIME_SECONDS
        batches=read_batches(Path("_score_ledger"),r.frozen_members(now))
        first=batches[0]
        if first["meta"]["run_id"]!=48973411032 or len(first["rows"])!=134:raise ValueError("cohort")
        symbols=sorted([x["symbol"] for x in first["rows"]]+["SPY"])
        session,_=r.completed_session(now-timedelta(minutes=16))
        credentials=(os.getenv("ALPACA_API_KEY_ID"),os.getenv("ALPACA_API_SECRET_KEY"))
        market_deadline=min(deadline-60,monotonic()+480)
        raw,_,_=r.rotation_market_pages(symbols,session,"raw",credentials,market_deadline)
        adj,_,_=r.rotation_market_pages(symbols,session,"all",credentials,market_deadline)
        split,_,_=r.rotation_market_pages(symbols,session,"split",credentials,market_deadline)
        ref=raw.get("SPY",{})
        if not ref or set(ref)!=set(adj.get("SPY",{})) or session.isoformat()!=max(ref):ref={}
        sec=r.SecBudget(os.getenv("SEC_USER_AGENT"),deadline)
        counts=Counter();gains=Counter();losses=Counter();missing=Counter();alternatives=Counter()
        rows=[]
        for row in first["rows"]:
            cik,symbol=row["issuer_id"],row["symbol"]
            response,err=sec.get(r.companyfacts_url(cik))
            if not response:
                counts["uncompared"]+=1
                continue
            try:
                when=datetime.now(timezone.utc)
                old,op,_=r.financial_inputs(response,cik,symbol,when)
                new,np,flags,receipts=m.mapped_inputs(response,cik,symbol,when)
                if old is None or new is None:
                    counts["uncompared"]+=1;missing.update(flags);continue
                val={}
                operand,_=r.valuation_operand(sec,response,cik,symbol,session,raw.get(symbol,{}),split.get(symbol,{}),ref)
                if operand:val["valuation"]=operand
                history=r.market_history(raw.get(symbol,{}),adj.get(symbol,{}),ref,session)
                if history:val["history_check"]={"evidence":history}
                a=r.preliminary_score(old,op,val);b=r.preliminary_score(new,np,val)
            except Exception:
                counts["uncompared"]+=1;continue
            if not receipts:
                counts["no_proxy"]+=1
                if a!=b:raise ValueError("primary parity")
            else:counts["with_proxy"]+=1
            added=[k for k in CORE_WEIGHTS if a["components"][k]["score"] is None and b["components"][k]["score"] is not None]
            lost=[k for k in CORE_WEIGHTS if b["components"][k]["score"] is None and a["components"][k]["score"] is not None]
            gains.update(added);losses.update(lost);missing.update(flags)
            alternatives.update(x["field"] for x in receipts)
            counts["compared"]+=1
            counts["any_gain"]+=bool(added)
            counts["score_changed"]+=a["total_score"]!=b["total_score"]
            m.validate_receipts(receipts)
            rows.append({"symbol":symbol,"issuer_id":cik,"input_map_version":m.VERSION,"input_map_receipts":receipts,
                         "added_components":added,"lost_components":lost,"missing_fields":flags,
                         "primary_parity":not receipts and a==b})
        if counts["compared"]+counts["uncompared"]!=134:raise ValueError("census")
        report={"cohort":134,"session":session.isoformat(),"input_map_version":m.VERSION,
                "counts":dict(counts),"added_components":dict(gains),"lost_components":dict(losses),
                "missing_fields":dict(missing),"alternative_fields":dict(alternatives),"sec_get":sec.count,"rows":rows}
        with (Path(os.environ["RUNNER_TEMP"])/"n1-input-map-impact.json").open("x",encoding="utf-8") as out:
            json.dump(report,out,ensure_ascii=False,allow_nan=False,sort_keys=True)
        print(json.dumps({k:v for k,v in report.items() if k!="rows"},ensure_ascii=False))
        return 0 if counts["compared"] else 2
    except Exception:
        print("N1: paired measurement blocked");return 1

if __name__=="__main__":raise SystemExit(main())
