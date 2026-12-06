import gzip
import json
from pathlib import Path
import tempfile
import unittest

from equity_research.forward_review_selection import rankable_reviews, selection_a
from scripts.forward_score_input import load_scores, review_component_counts
from scripts.audit_us_full_model_need import audit

V1 = Path("data/analyst/us-forward-scored-input.json")
EVIDENCE = Path("docs/evidence")


def read(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


class RankingV2Tests(unittest.TestCase):
    def test_all_tiebreaks_and_score_order(self):
        rows = [dict(issuer_id=str(i), symbol=s, score=score, coverage_pct=cover, confidence=conf,
                     ranking_eligible=True)
                for i, (s, score, cover, conf) in enumerate([
                    ("AAA", 100, 60, "medium"), ("AAC", 100, 70, "high"),
                    ("AAB", 100, 70, "high"), ("COMP", 100, 50, "low"),
                    ("SCORE", 101, 21, "low"), ("LOW", 100, 70, "low"),
                    ("OUT", 101, 100, "very_low"), ("NO", 101, 100, "high")])]
        counts = {(r["issuer_id"], r["symbol"]): (3 if r["symbol"] in {"COMP", "NO"} else 2) for r in rows}
        result = rankable_reviews(rows, [{"issuer_id": "7"}], component_counts=counts)
        self.assertEqual([r["symbol"] for r in result], ["SCORE", "COMP", "AAB", "AAC", "LOW", "AAA"])
        with self.assertRaisesRegex(ValueError, "exact component count"):
            selection_a(rows, component_counts={})

    def test_frozen_archives_match_and_reported_movements(self):
        rows = load_scores(V1)
        counts = review_component_counts(V1, rows)
        self.assertEqual(len(counts), 666)
        self.assertEqual(sum(c == 1 for c in counts.values()), 117)
        self.assertTrue(all(counts[(r["issuer_id"], r["symbol"])] == 6
                            for r in rows if r["score_type"] == "full"))
        exclusions = read(EVIDENCE / "us-definite-exclusions.json")["exclusions"]
        archived = read(EVIDENCE / "us-forward-review-selection-v2-2026-12-06.json")
        self.assertEqual([r["symbol"] for r in selection_a(rows, exclusions, component_counts=counts)], archived["A"]["symbols"])
        self.assertEqual(archived["A_v1_comparison"]["entered"], ["ALAB", "AUPH", "ADI"])
        self.assertEqual(archived["A_v1_comparison"]["exited"], ["WEC", "PEG", "ES"])
        original = read(EVIDENCE / "us-forward-review-selection-2026-12-06.json")
        self.assertEqual(original["A"]["symbols"], archived["A_v1_comparison"]["symbols"])

    def test_new_manifest_requires_explicit_count_not_coverage(self):
        rows = [{"symbol":"F", "issuer_id":"0000000001", "coverage_pct":70}]
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "scores.json"
            p.write_text(json.dumps({"scores":rows}))
            with self.assertRaisesRegex(ValueError, "observed component counts"):
                review_component_counts(p, rows)
            p.write_text(json.dumps({"scores":[dict(rows[0], observed_component_count=3)]}))
            self.assertEqual({("0000000001", "F"):3}, review_component_counts(p, rows))

    def test_blocker_census_and_sic_universe_denominator(self):
        roster = read(V1)["scores"]
        secs = read(Path("data/analyst/us-forward-classifications.json.gz"))
        a = read(EVIDENCE / "us-forward-review-selection-v2-2026-12-06.json")
        review = read(EVIDENCE / "us-rank-a-first-review-2026-12-06.json.gz")
        excludes = read(EVIDENCE / "us-definite-exclusions.json")["exclusions"]
        result = audit(review, a, secs, roster, excludes)
        self.assertEqual(result, read(EVIDENCE / "us-full-model-needs-2026-12-06.json"))
        self.assertEqual(result["largest_potential_model_reach"]["sic"], "3841")
        self.assertEqual(result["largest_potential_A_reach"]["sic"], "7374")
        self.assertEqual(result["sic_registry_gap"]["universe_without_exact_model"], 284)
        post = audit(review, a, secs, roster, excludes, {"ZM"})
        self.assertEqual(post["documented_full_reviews"]["any_occurrence"]["çok_sınıflı_değerleme"], 2)
        self.assertEqual(post["documented_full_reviews"]["any_occurrence"]["fiyat_geçmişi"], 7)
