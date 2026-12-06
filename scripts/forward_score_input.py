"""Construct the US closing cohort from checksummed verified score evidence."""
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_closing import iso_day, normalized_score, text, utc
from scripts.export_preliminary_v3_transition import ROOT, ROSTER, FRESH, FIRST, BULK, DELTA

TRANSITION = "docs/evidence/us-preliminary-v3-archive-transition-2026-12-05.json"
SCORE_INPUT_SCHEMA = "us-forward-score-input-v1"
BULK_SUMMARY = "docs/evidence/us-bulk-financial-preliminary-2026-12-05-summary.json"
DELTA_SUMMARY = "docs/evidence/us-financial-preliminary-pass08-2026-12-05-summary.json"


def _project(root=ROOT):
    proof = json.loads((root / TRANSITION).read_bytes())
    archive = {}
    for name in (ROSTER, FRESH, FIRST, BULK, DELTA):
        raw = (root / name).read_bytes()
        found = sha256(raw).hexdigest()
        if found != proof["archive_digests"][name]:
            raise ValueError(f"score archive digest differs: {name}")
        archive[name] = raw
    bulk = json.loads((root / BULK_SUMMARY).read_bytes())
    delta = json.loads((root / DELTA_SUMMARY).read_bytes())
    for source, summary, hash_key in ((BULK, bulk, "score_evidence_sha256"), (DELTA, delta, "evidence_sha256")):
        if summary[hash_key] != proof["archive_digests"][source]:
            raise ValueError("score archive calculation provenance does not match its digest")
    calculated = {FIRST: utc(json.loads(archive[FIRST])["as_of"]),
                  BULK: utc(bulk["as_of"]), DELTA: utc(delta["as_of"])}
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
    calculation_times = []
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
            score_at = utc(row["recorded_at"]) if name == FRESH else calculated[name]
            calculation_times.append(score_at)
            output.append(normalized_score(dict(symbol=row["symbol"], issuer_id=issuer, score_type=kind,
                model_version=proof["model_version"], score=row.get("total_score", row.get("score")),
                coverage_pct=row["coverage_pct"], confidence=confidence, risk_flags=risks,
                ranking_eligible=rankable, decision_eligible=decisionable,
                score_source=f"{name}#sha256={proof['archive_digests'][name]}",
                puan_hesap_tarihi=score_at.date().isoformat())))
    if dict(counts) != proof["counts"] or len(seen) != proof["verified"]:
        raise ValueError("archived score cohort census mismatch")
    return {"schema": SCORE_INPUT_SCHEMA, "mode": "verified_archive_projection",
            "generated_at": None, "reference_at": max(calculation_times).isoformat(),
            "model_version": proof["model_version"], "scores": sorted(output, key=lambda row: row["symbol"])}


def load_score_input(path=None, *, root=ROOT):
    if path is None:
        return _project(root)
    raw = Path(path).read_bytes()
    payload = json.loads(raw)
    if payload["schema"] != SCORE_INPUT_SCHEMA or not isinstance(payload["scores"], list):
        raise ValueError("unrecognized verified score file")
    generated = utc(text(payload.get("generated_at")))
    model = text(payload.get("model_version"))
    verified = []
    for item in payload["scores"]:
        row = normalized_score(item)
        if row["model_version"] != model:
            raise ValueError("row score model version differs from explicit file model version")
        if iso_day(row["puan_hesap_tarihi"], "score calculation date") > generated.date():
            raise ValueError("score calculation date is after input generation")
        verified.append(row)
    return {"schema": SCORE_INPUT_SCHEMA, "mode": "explicit_verified_score_input",
            "generated_at": generated.isoformat(), "reference_at": generated.isoformat(),
            "model_version": model, "manifest_sha256": sha256(raw).hexdigest(), "scores": verified}


def load_scores(path=None, *, root=ROOT):
    return load_score_input(path, root=root)["scores"]
