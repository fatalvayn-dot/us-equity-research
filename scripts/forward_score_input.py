"""Construct the US closing cohort from checksummed verified score evidence."""
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_closing import normalized_score
from scripts.export_preliminary_v3_transition import ROOT, ROSTER, FRESH, FIRST, BULK, DELTA

TRANSITION = "docs/evidence/us-preliminary-v3-archive-transition-2026-12-05.json"
SCORE_INPUT_SCHEMA = "us-forward-score-input-v1"


def _project(root=ROOT):
    proof = json.loads((root / TRANSITION).read_bytes())
    archive = {}
    for name in (ROSTER, FRESH, FIRST, BULK, DELTA):
        raw = (root / name).read_bytes()
        found = sha256(raw).hexdigest()
        if found != proof["archive_digests"][name]:
            raise ValueError(f"score archive digest differs: {name}")
        archive[name] = raw
    accepted = {r["issuer_id"] for r in json.loads(archive[ROSTER])["research"]
                if r["origin"] == "fresh100_run9"}
    groups = [
        (FRESH, [r for line in archive[FRESH].splitlines()
                 if (r := json.loads(line))["issuer_id"] in accepted]),
        (FIRST, json.loads(archive[FIRST])["companies"]),
        (BULK, [json.loads(line) for line in gzip.decompress(archive[BULK]).splitlines()]),
        (DELTA, [json.loads(line) for line in gzip.decompress(archive[DELTA]).splitlines()]),
    ]
    seen, counts, output = set(), Counter(), []
    for name, rows in groups:
        for row in rows:
            issuer = row["issuer_id"]
            if issuer in seen:
                raise ValueError("duplicate archived issuer")
            seen.add(issuer)
            kind = row["score_type"]
            if kind == "unscored":
                counts["unscored"] += 1
                continue
            components = sum(Decimal(str(w)) > 0 for w in row["used_weights"].values())
            if kind == "full":
                counts["full"] += 1
            elif kind == "preliminary" and components > 0:
                counts["single_component_very_low" if components == 1 else "multi_component_preliminary"] += 1
            else:
                raise ValueError(f"unsupported archived score: {kind}")
            confidence = "very_low" if kind == "preliminary" and components == 1 else row["confidence"]
            # Prior archive is research-only. Ranking may be eligible by
            # underlying model, but no accepted top-20 approval is inferred.
            risks = row["risk_flags"]
            severe = any(flag.startswith(("critical:", "definite_exclusion:")) for flag in risks)
            rankable = confidence != "very_low"
            decisionable = confidence in ("medium", "high") and not severe
            output.append(normalized_score(dict(symbol=row["symbol"], issuer_id=issuer, score_type=kind,
                model_version=proof["model_version"], score=row.get("total_score", row.get("score")),
                coverage_pct=row["coverage_pct"], confidence=confidence, risk_flags=risks,
                ranking_eligible=rankable, decision_eligible=decisionable,
                score_source=f"{name}#sha256={proof['archive_digests'][name]}")))
    if dict(counts) != proof["counts"] or len(seen) != proof["verified"]:
        raise ValueError("archived score cohort census mismatch")
    return sorted(output, key=lambda row: row["symbol"])


def load_scores(path=None, *, root=ROOT):
    if path is None:
        return _project(root)
    payload = json.loads(Path(path).read_bytes())
    if payload["schema"] != SCORE_INPUT_SCHEMA or not isinstance(payload["scores"], list):
        raise ValueError("unrecognized verified score file")
    return [normalized_score(row) for row in payload["scores"]]
