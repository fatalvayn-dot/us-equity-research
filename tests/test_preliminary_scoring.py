import unittest

from equity_research.preliminary import preliminary_score


def fact(field, value, start=None, end="2025-12-31", definition=None):
    return {"query": {"field": field}, "state": "collected", "fact": {
        "field": field, "value": str(value), "period_start": start, "period_end": end,
        "currency": "USD", "accounting_definition": definition or "us-gaap:" + field,
    }}


def company(fields=(), review=None):
    return {"symbol": "TEST", "issuer_id": "0000000001", "fields": list(fields),
            "financial_assessment": review or {"unresolved_checks": ["missing_data"], "watch_flags": []}}


class PreliminaryScoringTests(unittest.TestCase):
    def test_uses_only_observed_component_weight_and_reweights_it(self):
        row = company([fact("gross_profit", 45, "2025-01-01"),
                       fact("revenue_total", 100, "2025-01-01")])
        score = preliminary_score(row, None, None)
        self.assertEqual(score["score_type"], "preliminary")
        self.assertEqual(score["data_coverage_pct"], 15)
        self.assertEqual(score["total_score"], 100)
        self.assertEqual(score["components"]["financial_strength"]["score"], None)
        self.assertEqual(score["used_weights"], {"profitability": 100})
        self.assertIn("assets", score["missing_fields"])

    def test_negative_equity_is_flagged_and_scored_not_excluded(self):
        fields = [fact("assets", 80), fact("liabilities", 100),
                  fact("current_assets", 30), fact("current_liabilities", 20)]
        score = preliminary_score(company(fields), None, None)
        self.assertEqual(score["score_type"], "preliminary")
        self.assertEqual(score["components"]["financial_strength"]["score"], 7.5)
        self.assertIn("negative_equity_balance_deficit", score["risk_flags"])

    def test_no_observed_core_metric_does_not_get_a_fabricated_score(self):
        score = preliminary_score(company(), None, None)
        self.assertEqual(score["score_type"], "unscored")
        self.assertIsNone(score["total_score"])
        self.assertEqual(score["data_coverage_pct"], 0)

    def test_misaligned_periods_do_not_create_a_margin(self):
        fields = [fact("operating_income", 20, "2025-01-01"),
                  fact("revenue", 100, "2024-01-01")]
        score = preliminary_score(company(fields), None, None)
        self.assertIsNone(score["components"]["profitability"]["score"])


if __name__ == "__main__":
    unittest.main()
