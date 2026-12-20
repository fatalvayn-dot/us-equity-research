"""Audit weighted SIC priorities and dated remaining holds, without scheduling scores."""
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
import json
from pathlib import Path

from equity_research.forward_review_selection import rankable_reviews
from scripts.forward_score_input import load_scores, review_component_counts

DATA = Path("data/analyst")
EVIDENCE = Path("docs/evidence")


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def evaluate(rows, ranked, sic_records, sic_gaps, holds):
    sec = {(r["issuer_id"], r["symbol"]):r["sec_sic"] for r in sic_records}
    if len(sec) != len(sic_records) or set(sec) != {(r["issuer_id"], r["symbol"]) for r in rows}:
        raise ValueError("exact scored roster / SEC SIC join required")
    a = ranked[:20]
    quintile_size = (len(ranked) + 4) // 5  # ceil first 20% of rankable companies.
    first_quintile = ranked[:quintile_size]
    counts_a = Counter(sec[(r["issuer_id"], r["symbol"])] for r in a)
    counts_q = Counter(sec[(r["issuer_id"], r["symbol"])] for r in first_quintile)
    scored = Counter(sec.values())
    results = []
    for gap in sic_gaps:
        sic = gap["sic"]
        if gap["scored"] != scored[sic] or gap["A_v2"] != counts_a[sic]:
            raise ValueError("current SIC gap counts do not match inputs")
        share_a = Decimal(counts_a[sic]) / len(a)
        share_q = Decimal(counts_q[sic]) / len(first_quintile)
        # Quantize only for display; compare exact decimal ordering.
        value = Decimal(scored[sic]) * (share_a + share_q)
        results.append((value, dict(sic=sic, description=gap["description"], scored=scored[sic],
             rankable=gap["rankable"], A_count=counts_a[sic], quintile_count=counts_q[sic],
             A_share=f"{share_a:.8f}", quintile_share=f"{share_q:.8f}", weighted_priority=f"{value:.8f}",
             eligible_module_research=gap["eligible_model_research"])))
    results.sort(key=lambda x: (not x[1]["eligible_module_research"], -x[0], -x[1]["scored"], x[1]["sic"]))
    records = holds["documented_holds_by_symbol"]
    # These dated evidence records do not have an accepted production adjusted
    # price history, among other independent failures. Core policy cannot
    # erase the sector failure as a sector-full requirement nor promote them.
    if not all("fiyat_geçmişi" in r["categories"] for r in records):
        raise ValueError("missing residual evidence; reevaluate cases using a true audited core-full run")
    core_routes = [r for r in records if "sektör_modeli_yok" in r["categories"]]
    def core_categories(q):
        return [c for c in q["categories"] if c != "sektör_modeli_yok"]
    if not all(core_categories(r) for r in core_routes):
        raise ValueError("non-sector residual evidence missing")
    return {
        "schema": "us-core-full-priority-staging-v1",
        "scope": "Puanlı ABD V1; canlı puan veya uygunluk yok.",
        "priority_formula": "scored_sic_count * (sic_A_count / A_size + sic_first_quintile_count / ceil(rankable/5))",
        "quintile_rule": "A-v2 eşitlik kuralı ile sıralananların ilk %20'si (yukarı yuvarlanır).",
        "scored": len(rows), "rankable": len(ranked), "A_size": len(a), "first_quintile_size": len(first_quintile),
        "A_symbols": [r["symbol"] for r in a], "SIC_priority": [r for _, r in results],
        "core_full_actual_promotions": 0,
        "residual_review": {"meaning": "Yedi arşivlenmiş incelemenin çekirdek-tam politikasıyla yeniden sınıflandırılan kanıtları; canlı tekrar koşusu değil.",
                            "known_hold_symbols": [r["symbol"] for r in records],
                            "sector_full_remaining": holds["documented_full_reviews"],
                            "sector_full_remaining_in_A": holds["documented_full_reviews_in_A_v2"],
                            "all_cases_missing_verified_adjusted_history": len(records),
                            "core_candidates_still_blocked": len(core_routes),
                            "blocked_core_candidates_without_exact_sector_model": sorted(r["symbol"] for r in core_routes),
                            "remaining_core_holds_any": dict(Counter(c for r in core_routes for c in core_categories(r))),
                            "remaining_core_holds_primary": dict(Counter(core_categories(r)[0] for r in core_routes)),
                            "instead_of_guessing": "Sektör modeli olmayan adaylarda yeni kapı, eksik kanıtı telafi etmez."},
    }


def main():
    score_path = DATA / "us-forward-scored-input.json"
    rows = load_scores(score_path)
    counts = review_component_counts(score_path, rows)
    exclusions = read(EVIDENCE / "us-definite-exclusions.json")["exclusions"]
    ranked = rankable_reviews(rows, exclusions, component_counts=counts)
    sec = read(DATA / "us-forward-classifications.json.gz")
    holds = read(EVIDENCE / "us-full-model-needs-post-multiclass-2026-12-06.json")
    digest = sha256(score_path.read_bytes()).hexdigest()
    if digest != sec["score_input_sha256"]:
        raise ValueError("frozen score manifest does not match SIC")
    sic_gaps = read(EVIDENCE / "us-full-model-needs-2026-12-06.json")["sic_registry_gap"]["SIC_rows"]
    result = evaluate(rows, ranked, sec["records"], sic_gaps, holds)
    result["frozen_score_sha256"] = digest
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
