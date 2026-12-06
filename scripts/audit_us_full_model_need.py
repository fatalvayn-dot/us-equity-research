"""Compare documented full-review holds with SIC-wide module availability."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.sector_models import MODELS
from equity_research.sector_policy import excluded_banking_or_insurance, definite_primary_activity_exclusion

PRIORITY = ("kontrol_zayıflığı", "sektör_modeli_yok", "çok_sınıflı_değerleme", "diğer", "fiyat_geçmişi")


def classify(reasons):
    categories = set()
    for reason in reasons:
        if reason == "specialized_or_unmodeled_sector":
            categories.add("sektör_modeli_yok")
        elif reason == "issuer_economic_share_classes_not_approved":
            categories.add("çok_sınıflı_değerleme")
        elif reason.startswith("material_weakness"):
            categories.add("kontrol_zayıflığı")
        elif reason.endswith("price_history_not_verified"):
            categories.add("fiyat_geçmişi")
        else:
            categories.add("diğer")
    return [c for c in PRIORITY if c in categories]


def audit(review, selection, classification, scores, exclusions, resolved_multiclass=()):
    score_index = {(r["issuer_id"], r["symbol"]): r for r in scores}
    sec_index = {(r["issuer_id"], r["symbol"]): r for r in classification["records"]}
    if set(score_index) != set(sec_index) or len(sec_index) != len(classification["records"]):
        raise ValueError("complete point-in-time SEC classification matching the score roster required")
    old_a = set(selection["A_v1_comparison"]["symbols"])
    new_a = set(selection["A"]["symbols"])
    excluded_ids = {r["issuer_id"] for r in exclusions}
    resolved = set(resolved_multiclass)
    known = []
    for row in review["companies"]:
        if row["full_score"] is not None:
            continue
        reasons = [reason for reason in row["hold_reasons"] if not (
            row["symbol"] in resolved and reason == "issuer_economic_share_classes_not_approved")]
        cats = classify(reasons)
        if not cats:
            raise ValueError("incomplete review lacks documented holds")
        known.append(dict(symbol=row["symbol"], primary=cats[0], categories=cats,
                          in_A_v2=row["symbol"] in new_a,
                          multiclass_removed_if_verified=row["symbol"] in resolved))

    def group_counts(rows):
        return {"population": len(rows),
                "primary": dict(Counter(x["primary"] for x in rows)),
                "any_occurrence": dict(Counter(c for x in rows for c in x["categories"]))}

    sic_counts = {}
    for (cik, symbol), r in sec_index.items():
        sic = r["sec_sic"]
        if sic in MODELS:
            continue
        entry = sic_counts.setdefault(sic, dict(sic=sic, description=r["sec_sic_description"],
                                                scored=0, rankable=0, A_v1=0, A_v2=0,
                                                eligible_model_research=not (
                                                    excluded_banking_or_insurance(sic)
                                                    or definite_primary_activity_exclusion(sic)
                                                    or sic.startswith("67"))))
        entry["scored"] += 1
        entry["rankable"] += (cik not in excluded_ids and score_index[(cik, symbol)]["ranking_eligible"])
        entry["A_v1"] += symbol in old_a
        entry["A_v2"] += symbol in new_a
    lacking = sorted(sic_counts.values(), key=lambda r: (-r["scored"], -r["A_v2"], r["sic"]))
    candidates = [r for r in lacking if r["eligible_model_research"]]
    return {
        "documented_holds_by_symbol": known,
        "documented_full_reviews": group_counts(known),
        "documented_full_reviews_in_A_v2": group_counts([r for r in known if r["in_A_v2"]]),
        "sic_registry_gap": {"universe_scored": len(scores),
                             "universe_without_exact_model": sum(x["scored"] for x in lacking),
                             "A_v1_without_exact_model": sum(x["A_v1"] for x in lacking),
                             "A_v2_without_exact_model": sum(x["A_v2"] for x in lacking),
                             "SIC_rows": lacking},
        "largest_potential_model_reach": candidates[0] if candidates else None,
        "largest_potential_A_reach": min(candidates, key=lambda r: (-r["A_v2"], -r["scored"], r["sic"])) if candidates else None,
        "resolved_multiclass_symbols": sorted(resolved),
        "scope_note": "Bir SIC modülü yalnız model kapısını açar; tam puanı veya uygunluğu garanti etmez.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--resolved-multiclass", action="append", default=[])
    p.add_argument("--selection", type=Path, default=Path("docs/evidence/us-forward-review-selection-v2-2026-12-06.json"))
    args = p.parse_args()
    def read(name):
        path = Path(name)
        raw = path.read_bytes()
        return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)
    score_path = Path("data/analyst/us-forward-scored-input.json")
    score = read(score_path)
    classif = read("data/analyst/us-forward-classifications.json.gz")
    selection = read(args.selection)
    if not (sha256(score_path.read_bytes()).hexdigest() == selection["score_input_sha256"] == classif["score_input_sha256"]):
        raise ValueError("roster hash mismatch")
    result = audit(read("docs/evidence/us-rank-a-first-review-2026-12-06.json.gz"), selection, classif, score["scores"],
                   read("docs/evidence/us-definite-exclusions.json")["exclusions"], args.resolved_multiclass)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
