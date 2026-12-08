"""Attach a read-only SEC risk sidecar to scored wide-stage rows.

Absence, date mismatch, identity mismatch, or missing source proof never means clear.
This projection does not calculate, accept, or reject a score.
"""
from datetime import date
import json
import re
from urllib.parse import urlsplit

from .forward_sec_risk import CHECKS, CRITICAL

SCHEMA = "us-forward-wide-risk-info-v1"


def source_links(evidence):
    if not isinstance(evidence, list):
        return []
    selected = set()
    for item in evidence:
        link = item.get("source") if isinstance(item, dict) else None
        if not isinstance(link, str):
            continue
        try:
            parsed = urlsplit(link)
            if (parsed.scheme == "https" and parsed.netloc in {"www.sec.gov", "data.sec.gov"}
                    and not parsed.query and not parsed.fragment
                    and re.fullmatch(r"/(?:Archives/edgar/data/|submissions/|api/xbrl/companyfacts/)"
                                     r"[A-Za-z0-9_./-]+", parsed.path) and ".." not in parsed.path):
                selected.add(link)
        except ValueError:
            continue
    return sorted(selected)


def receipt_index(receipt, as_of):
    """Index a local, already verified report; no source is called in this lane."""
    if not isinstance(receipt, dict) or not isinstance(receipt.get("rows"), list):
        raise ValueError("SEC risk receipt rows required")
    cutoff = date.fromisoformat(receipt["risk_as_of"])
    if cutoff > as_of:
        raise ValueError("risk receipt after score cutoff")
    index = {}
    for row in receipt["rows"]:
        k = (row["issuer_id"], row["symbol"])
        if (k in index or not re.fullmatch(r"[0-9]{10}",k[0])
                or not isinstance(k[1],str) or not k[1]):
            raise ValueError("invalid or duplicate risk identity")
        index[k] = (cutoff, row.get("checks", {}))
    return index


def safe_receipt(raw, as_of):
    if raw is None:
        return {}, "not_supplied"
    try:
        return receipt_index(json.loads(raw),as_of), "validated"
    except (TypeError, ValueError, KeyError, AttributeError):
        # Risk information must never stall an otherwise valid scoring stage.
        return {}, "bad_or_future_receipt"



def annotate(row, index, as_of):
    """Keep every input field verbatim; add only a nested information projection."""
    if "sec_risk_info" in row:
        raise ValueError("risk projection already exists")
    receipt = index.get((row["issuer_id"],row["symbol"]))
    cutoff, claims = receipt or (None,{})
    if cutoff and (as_of-cutoff).days > 7:
        cutoff, claims = None, {}
    rows = {}
    for key in CHECKS:
        claim=claims.get(key,{}) if isinstance(claims,dict) else {}
        if not isinstance(claim,dict):
            claim={}
        state=claim.get("state","unknown")
        sources=source_links(claim.get("evidence",[]))
        if state=="unknown" and claim.get("manual_review") is True and sources:
            state="human_review"
        if state not in ("flagged","clear","review","human_review","unknown") or not sources:
            state="unknown"
        rows[key] = {"state":state,"level":"critical" if key in CRITICAL else "info","sources":sources}
    return {**row, "sec_risk_info":{
        "schema":SCHEMA, "mode":"informational_only", "affects_score_or_gate":False,
        "risk_as_of":cutoff.isoformat() if cutoff else None, "checks":rows,
        "flags":sorted(k for k,v in rows.items() if v["state"]=="flagged"),
        "coverage":sum(v["state"]!="unknown" for v in rows.values()),"target":len(CHECKS),
    }}
