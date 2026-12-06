"""Separate research normalization evidence never replaces V1 model scores."""
from datetime import date, datetime
from hashlib import sha256
import json

from .cyclical_normalization import validate_variants
from .cyclical_risk import FLAG
from .forward_score_policy import FROZEN_V1

SCHEMA = "us-forward-cycle-diagnostics-v1"


def verify_binding(variants, issuer, on):
    scoped = variants and variants.get("normalized")
    if scoped is None:
        return variants
    if (not scoped["source_url"].startswith(f"https://www.sec.gov/Archives/edgar/data/{int(issuer)}/")
            or date.fromisoformat(scoped["source_filed_on"]) >= on):
        raise ValueError("cyclical valuation does not match the issuer and current evidence date")
    return variants


def load(path, *, manifest_sha, roster, now):
    if not path or not path.is_file() or manifest_sha != FROZEN_V1:
        return {}
    raw = path.read_bytes()
    data = json.loads(raw)
    if data["schema"] != SCHEMA or data["score_input_sha256"] != FROZEN_V1:
        raise ValueError("diagnostic score pair must match V1 manifest")
    sha = sha256(raw).hexdigest()
    members = {r["issuer_id"]:r["symbol"] for r in roster}
    result = {}
    for row in data["records"]:
        issuer, symbol = row["issuer_id"], row["symbol"]
        evidence_stamp = datetime.fromisoformat(row["sourced_at_utc"])
        if (members.get(issuer) != symbol or issuer in result or evidence_stamp.utcoffset() is None
                or evidence_stamp > now or row["decision_eligible"] is not False
                or row["ranking_eligible"] is not False or FLAG not in row["risk_flags"]):
            raise ValueError("research score pair fails identity, date or scope gate")
        variants = validate_variants(row["score_variants"], row["score"])
        verify_binding(variants, issuer, evidence_stamp.date())
        result[issuer] = {"score_variants": variants, "score_model_version":row["score_model_version"],
                          "evidence_sha256":sha, "sourced_at_utc":evidence_stamp.isoformat(),
                          "research_only":True, "decision_eligible":False,
                          "forward_success_eligible":False}
    return result
