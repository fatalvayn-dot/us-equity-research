import gzip
import json
from pathlib import Path
import unittest
from decimal import Decimal

from equity_research.forward_review_selection import selection_a, selection_report, restrict_review_intake
from equity_research.forward_benchmarks import theme_queue_diagnostic

DATA = Path("data/analyst")
ROOT = Path("docs/evidence")


class SelectionTest(unittest.TestCase):
    def test_frozen_source_and_sector_distributions(self):
        rows = json.loads((DATA / "us-forward-scored-input.json").read_bytes())["scores"]
        c = json.loads(gzip.decompress((DATA / "us-forward-classifications.json.gz").read_bytes()))["records"]
        b = json.loads((DATA / "us-forward-theme-review-queue.json").read_bytes())
        e = json.loads((ROOT / "us-definite-exclusions.json").read_bytes())["exclusions"]
        archive = json.loads((ROOT / "us-forward-review-selection-2026-12-06.json").read_bytes())
        proof = selection_report(rows, e, c, b["members"], selected_at=archive["A"]["selection_date"],
                                 legacy_selected_at=b["first_documented_at"])
        self.assertEqual(proof["A"], archive["A"])
        self.assertEqual(proof["B"], archive["B"])
        self.assertEqual(len(proof["overlap"]), 5)
        self.assertEqual((proof["A"]["documented_theme_count"], proof["B"]["documented_theme_count"]), (14, 20))

    def test_priority_not_changed_by_theme_or_unverified_participation(self):
        def r(symbol, issuer, score="100", **kw):
            return dict(dict(symbol=symbol, issuer_id=issuer, score=score,
                             ranking_eligible=True, confidence="medium"), **kw)
        rows = [r("Z", "1"), r("Y", "2", confidence="very_low"), r("X", "3"),
                r("W", "4", risk_flags=["definite_exclusion:test"]), r("A", "5"),
                r("Q", "6", score="99", decision_eligible=False)]
        ranked = selection_a(rows, [{"issuer_id": "3"}])
        self.assertEqual([x["symbol"] for x in ranked], ["Z", "A", "Q"])
        yes = {"symbol": "A"}
        no = {"symbol": "B"}
        self.assertEqual(restrict_review_intake([yes, no],
            [{"decisions": [yes, no]}, {"decisions": [yes]},
             {"symbol": "A", "decisions": [yes], "approved": True, "review_complete": True}], ranked),
             ([yes], [{"symbol": "A", "decisions": [yes], "approved": True, "review_complete": True}], 4))

    def test_b_uses_only_same_cohort_and_never_counts_as_success(self):
        queue = {"first_documented_at": "2026-12-06T10:00:00Z",
                 "members": [{"issuer_id": "2", "symbol": "B"}, {"issuer_id": "3", "symbol": "C"}]}
        rows = [{"issuer_id": "2", "symbol": "B", "kind": "score_snapshot"},
                {"issuer_id": "3", "symbol": "C", "kind": "decision"},
                {"issuer_id": "4", "symbol": "A", "kind": "score_snapshot"}]
        market = lambda _ : {"return_value": Decimal(".1")}
        spy = {"return_value": Decimal(".05")}
        self.assertIsNone(theme_queue_diagnostic(queue, rows, market, spy, "2026-12-05",
                                                 "2026-12-05T23:00:00Z", 21, 1))
        b = theme_queue_diagnostic(queue, rows, market, spy, "2027-01-04",
                                     "2027-01-04T23:00:00Z", 21, 2)
        self.assertEqual(b["matched_population"], 1)
        self.assertFalse(b["counts_toward_success"])
        self.assertEqual(Decimal(b["excess_vs_spy"]), Decimal(".048"))
