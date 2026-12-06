"""Construct the US closing cohort from checksummed verified score evidence."""
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import json
import re
from pathlib import Path

from equity_research.forward_closing import iso_day, normalized_score, text, utc
from scripts.export_preliminary_v3_transition import ROOT, ROSTER, FRESH, FIRST, BULK, DELTA

TRANSITION = "docs/evidence/us-preliminary-v3-archive-transition-2026-12-05.json"
SCORE_INPUT_SCHEMA = "us-forward-score-input-v1"
BULK_SUMMARY = "docs/evidence/us-bulk-financial-preliminary-2026-12-05-summary.json"
DELTA_SUMMARY = "docs/evidence/us-financial-preliminary-pass08-2026-12-05-summary.json"


def _project(root=ROOT, *, include_component_counts=False):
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
    component_counts = {}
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
            if not components:
                raise ValueError("scored archive row has no positively weighted component")
            component_counts[(issuer, row["symbol"])] = components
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
            "model_version": proof["model_version"], "scores": sorted(output, key=lambda row: row["symbol"]),
            **({"component_counts": component_counts} if include_component_counts else {})}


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


# This exact hash selects the immutable December V1 manifest. Rank-only metadata
# is derived from its checked score archives, never written into the frozen file.
FROZEN_V1_SCORE_SHA256 = "975a19a2b0c2ed955e0eddec3f386dd06ed2244dca5b8ac1e3bd386fda2b64be"


def review_component_counts(path, scores, *, root=ROOT):
    requested = {(r["issuer_id"], r["symbol"]): r for r in scores}
    if len(requested) != len(scores):
        raise ValueError("duplicate score identity")
    if path is None:
        projected = _project(root, include_component_counts=True)
        if set(requested) != set(projected["component_counts"]):
            raise ValueError("score ranking cannot be reproduced from the default archive")
        return projected["component_counts"]
    if sha256(Path(path).read_bytes()).hexdigest() == FROZEN_V1_SCORE_SHA256:
        allowed = {FRESH, FIRST, BULK, DELTA} | {
            f"docs/evidence/us-financial-preliminary-pass{i:02d}-2026-12-05.jsonl.gz" for i in range(9, 13)
        }
        loaded, counts = {}, {}
        for key, score in requested.items():
            name, separator, digest = score["score_source"].partition("#sha256=")
            if name not in allowed or not separator or not re.fullmatch("[0-9a-f]{64}", digest):
                raise ValueError("unrecognized V1 ranking evidence source")
            if name not in loaded:
                raw = (root / name).read_bytes()
                if sha256(raw).hexdigest() != digest:
                    raise ValueError(f"V1 ranking evidence hash mismatch: {name}")
                entries = json.loads(raw)["companies"] if name == FIRST else [
                    json.loads(line) for line in (gzip.decompress(raw) if name.endswith(".gz") else raw).splitlines()]
                rows = {(r["issuer_id"], r["symbol"]): r for r in entries}
                if len(rows) != len(entries):
                    raise ValueError("duplicate V1 ranking evidence identity")
                loaded[name] = (digest, rows)
            archived_digest, entries = loaded[name]
            source = entries.get(key)
            if (archived_digest != digest or source is None or source["score_type"] != score["score_type"]
                    or Decimal(str(source.get("total_score", source.get("score")))) != Decimal(str(score["score"]))):
                raise ValueError("V1 ranking evidence row cannot reproduce the score")
            count = sum(Decimal(str(w)) > 0 for w in source["used_weights"].values())
            if not 1 <= count <= 6 or source.get("observed_component_count", count) != count:
                raise ValueError("inconsistent V1 ranking component count")
            counts[key] = count
        return counts
    payload = json.loads(Path(path).read_bytes())
    indexed = {(r["issuer_id"], r["symbol"]): r.get("observed_component_count") for r in payload["scores"]}
    if set(indexed) != set(requested) or len(indexed) != len(payload["scores"]) or any(
            type(count) is not int or not 1 <= count <= 6 for count in indexed.values()):
        raise ValueError("a new score release requires observed component counts in the scored input")
    return indexed


def load_scores(path=None, *, root=ROOT):
    return load_score_input(path, root=root)["scores"]
