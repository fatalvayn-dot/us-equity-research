"""Allowlist derived public research output; never copy raw source data."""
import argparse
from decimal import Decimal, InvalidOperation
import gzip
import json
from pathlib import Path
import re

SYMBOL = re.compile(r"[A-Z][A-Z0-9.^-]{0,19}\Z")
TOKEN = re.compile(r"[a-z][a-z_]{0,79}\Z")
CONFIDENCE = {"very_low", "low", "medium", "high"}
SCORE_TYPES = {"preliminary", "full", "unscored"}
STATUS = {"exact_match", "valid", "missing", "not_started", "pending_source_collection",
          "verified_dated_share_class", "invalid_data", "missing_disclosed_shares",
          "not_found", "pending", "source_unavailable", "source_observed", "fixture",
          "unavailable", "observed", "rate_limit", "timeout", "unscored",
          "unsupported", "unverified", "unknown", "error"}
REASONS = {"price","shares","revenue","revenue_total","net_income","profit_loss",
           "assets","liabilities","current_assets","current_liabilities","gross_profit",
           "operating_income","operating_cash_flow","capital_expenditure","financial_review",
           "prior_revenue","revenue_growth","financial_strength","profitability","growth",
           "cash_flow","risk","valuation","63_session_market_risk_history",
           "missing_price_source","stale_price","missing_price_baseline",
           "large_price_move_requires_context","insufficient_supported_components",
           "single_component_list_only","scored"}

def number(value):
    if value is None:
        return None
    if type(value) not in (str,int,float,Decimal):
        raise ValueError("invalid score type")
    try:
        n=Decimal(str(value))
    except InvalidOperation:
        raise ValueError("invalid score") from None
    if not n.is_finite() or not 0<=n<=100:
        raise ValueError("score outside range")
    return float(n)

def status(value):
    return value if isinstance(value,str) and value in STATUS else "unknown"

def project(data, kind):
    if kind not in ("score","valuation"):
        raise ValueError("unsupported projection")
    rows=data.get("companies")
    if not isinstance(rows,list) or len(rows)>10000:
        raise ValueError("invalid company rows")
    result=[]
    seen=set()
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("invalid row")
        symbol=row.get("symbol")
        if not isinstance(symbol,str) or not SYMBOL.fullmatch(symbol) or symbol in seen:
            raise ValueError("invalid or duplicate symbol")
        seen.add(symbol)
        if kind=="score":
            missing=row.get("missing_fields") or []
            if not isinstance(missing,list):
                raise ValueError("invalid missing field list")
            reasons=sorted({v for v in missing if isinstance(v,str) and v in REASONS})
            if any(not isinstance(v,str) or v not in REASONS for v in missing):
                reasons.append("other_unpublished_reason")
            confidence=row.get("confidence")
            st=row.get("score_type")
            result.append({"symbol":symbol,"score":number(row.get("total_score")),
                "coverage_pct":number(row.get("data_coverage_pct")),
                "confidence":confidence if isinstance(confidence,str) and confidence in CONFIDENCE else None,
                "score_type":st if isinstance(st,str) and st in SCORE_TYPES else "unscored",
                "waiting_reasons":reasons})
        else:
            def leg(key):
                value=row.get(key,{})
                return status(value.get("status")) if isinstance(value,dict) else "unknown"
            result.append({"symbol":symbol,"identity_status":status(row.get("identity_status")),
                "price_status":leg("price_check"),"share_status":leg("share_check"),
                "history_status":leg("history_check")})
    return {"schema":"derived-public-research-v1","kind":kind,"companies":result,
            "investment_approved":False,"orders":0}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("kind",choices=("score","valuation"))
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    raw=args.input.read_bytes()
    if args.input.suffix==".gz": raw=gzip.decompress(raw)
    result=project(json.loads(raw),args.kind)
    args.out.write_text(json.dumps(result,ensure_ascii=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
