"""Project list-only v3 eligibility onto immutable 5 December score evidence."""
import gzip
import hashlib
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from equity_research.preliminary import PRELIMINARY_MODEL_VERSION

ROOT = Path(__file__).resolve().parents[1]
ROSTER = "data/expansion/us-200-research-roster-2026-12-04.json"
FRESH = "docs/evidence/fresh100/research-ledger-run9-2026-12-03.jsonl"
FIRST = "docs/evidence/us-expansion-01-financial-preliminary-2026-12-04.json"
BULK = "docs/evidence/us-bulk-financial-preliminary-2026-12-05.jsonl.gz"
DELTA = "docs/evidence/us-financial-preliminary-pass08-2026-12-05.jsonl.gz"


def transition(root=ROOT):
    def raw(name):
        return (root / name).read_bytes()

    fresh_ids = {
        row["issuer_id"] for row in json.loads(raw(ROSTER))["research"]
        if row["origin"] == "fresh100_run9"
    }
    archive = [
        (FRESH, [r for line in raw(FRESH).splitlines()
                 if (r := json.loads(line))["issuer_id"] in fresh_ids]),
        (FIRST, json.loads(raw(FIRST))["companies"]),
        (BULK, [json.loads(line) for line in gzip.decompress(raw(BULK)).splitlines()]),
        (DELTA, [json.loads(line) for line in gzip.decompress(raw(DELTA)).splitlines()]),
    ]
    counts, reasons, list_only, seen = Counter(), Counter(), [], set()
    for source, rows in archive:
        for row in rows:
            identity = row["issuer_id"]
            if identity in seen:
                raise ValueError(f"duplicate issuer in archived population: {identity}")
            seen.add(identity)
            kind = row["score_type"]
            if kind == "full":
                counts["full"] += 1
                continue
            weights = [name for name, value in row.get("used_weights", {}).items() if Decimal(value) > 0]
            if kind == "unscored":
                if weights:
                    raise ValueError(f"unscored archive row carries counted weights: {identity}")
                counts["unscored"] += 1
                reasons[row.get("reason") or "no_observable_core_component"] += 1
            elif kind == "preliminary" and weights:
                if len(weights) != 1:
                    counts["multi_component_preliminary"] += 1
                    continue
                counts["single_component_very_low"] += 1
                list_only.append({
                    "symbol": row["symbol"], "issuer_id": identity, "score_type": kind,
                    "score": row.get("total_score", row.get("score")), "confidence": "very_low",
                    "observed_component_count": 1, "component": weights[0],
                    "ranking_eligible": False, "decision_eligible": False,
                    "archive_source": source,
                })
            else:
                raise ValueError(f"unsupported archive row for {identity}: {kind}")
    return {
        "mode": "archive_eligibility_projection_not_live_reanalysis",
        "model_version": PRELIMINARY_MODEL_VERSION, "verified": len(seen),
        "normal_preliminary_plus_list_only": counts["multi_component_preliminary"] + counts["single_component_very_low"],
        "counts": dict(counts), "unscored_reasons": dict(reasons),
        "archive_digests": {name: hashlib.sha256(raw(name)).hexdigest() for name in (ROSTER, FRESH, FIRST, BULK, DELTA)},
        "list_only": sorted(list_only, key=lambda r: (r["symbol"], r["issuer_id"])),
    }


if __name__ == "__main__":
    print(json.dumps(transition(), indent=2, ensure_ascii=False))
