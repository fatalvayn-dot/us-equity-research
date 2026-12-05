from decimal import Decimal
import unittest

from equity_research.forward_weight_gate import (
    first_maturity_schedule, spearman, weight_report,
)


def month(key, normal=True, component=True, matured=True):
    x = []
    for n in range(3):
        created = key + "T23:00:00+00:00"
        row = {"score": str(n), "hash": f"{key}-{n}", "published_at_utc": created}
        if component:
            row["component_rank_scores"] = {"growth": {
                "score": str(n), "source_sha256": "b" * 64, "observed_at_utc": created,
                "review_status": "verified_component_provenance"}}
        m = {"return_value": Decimal(n if normal else -n),
             "entry_close_at": key + "-entry", "exit_close_at": key + "-exit",
             "entry": {"source_sha256": "a" * 64}}
        x.append((row, m, matured))
    return x


def synthetic(signs, component=True):
    return {(21, f"2027-{i:02d}-04"): month(f"2027-{i:02d}-04", good, component)
            for i, good in enumerate(signs, 1)}


class WeightGateTests(unittest.TestCase):
    def test_exact_first_maturity_schedule_no_proof_claim(self):
        projection = first_maturity_schedule()
        self.assertEqual(projection["first_eligible_cohort_nyse_date"], "2027-01-04")
        self.assertEqual(projection["expected_executable_entry_nyse_date"], "2027-01-05")
        self.assertEqual([projection["horizons"][str(h)]["expected_maturity_nyse_date"] for h in (21, 63, 126)],
                         ["2027-02-04", "2027-04-07", "2027-07-08"])
        self.assertEqual(projection["mode"], "calendar_projection_not_maturity_proof")

    def test_tie_averages_and_degenerate_rank(self):
        rank_x = list(map(Decimal, [1, 1, 2, 3]))
        rank_y = list(map(Decimal, [1, 2, 2, 3]))
        self.assertAlmostEqual(float(spearman(rank_x, rank_y)), 5 / 6)
        self.assertEqual(spearman(rank_x, [-x for x in rank_x]), Decimal(-1))
        self.assertIsNone(spearman(rank_x, [Decimal(0)] * 4))

    def test_six_matured_and_strict_majority(self):
        def only(signs):
            return weight_report(synthetic(signs))["by_horizon"]["21"]
        self.assertFalse(only([True] * 5)["component_weight_change_eligible"])
        self.assertFalse(only([True] * 3 + [False] * 3)["component_weight_change_eligible"])
        passed = only([True] * 4 + [False] * 2)
        self.assertEqual(passed["overall_score_condition"]["cohorts_with_proven_spearman"], 6)
        self.assertEqual(passed["overall_score_condition"]["positive_cohorts"], 4)
        self.assertTrue(passed["component_weight_change_eligible"])
        self.assertEqual(passed["component_evidence"]["growth"]["aligned_positive_cohorts"], 4)

    def test_missing_attribution_does_not_allow_specific_component(self):
        w = weight_report(synthetic([True] * 6, component=False))
        condition = w["by_horizon"]["21"]
        self.assertTrue(condition["overall_score_condition"]["condition_met"])
        self.assertFalse(condition["component_weight_change_eligible"])
        self.assertTrue(w["no_automatic_weight_changes"])
        self.assertEqual(w["decision_weight"], 0)

    def test_pending_mixed_windows_or_lookahead_provenance_cannot_pass(self):
        p = synthetic([True] * 6)
        latest = list(p)[-1]
        p[latest] = month(latest[1], matured=False)
        status = weight_report(p)["by_horizon"]["21"]
        self.assertEqual(status["overall_score_condition"]["calendar_matured_cohorts"], 5)
        self.assertFalse(status["component_weight_change_eligible"])
        p[latest] = month(latest[1])
        p[latest][0][1]["exit_close_at"] = "mixed-window"
        status = weight_report(p)["by_horizon"]["21"]
        self.assertEqual(status["overall_score_condition"]["calendar_matured_cohorts"], 6)
        self.assertEqual(status["overall_score_condition"]["cohorts_with_proven_spearman"], 5)
        self.assertFalse(status["component_weight_change_eligible"])
        p[latest] = month(latest[1])
        p[latest][0][0]["component_rank_scores"]["growth"]["observed_at_utc"] = "2028-01-01T00:00:00+00:00"
        status = weight_report(p)["by_horizon"]["21"]
        self.assertTrue(status["overall_score_condition"]["condition_met"])
        self.assertFalse(status["component_weight_change_eligible"])


if __name__ == "__main__":
    unittest.main()
