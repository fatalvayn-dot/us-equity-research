import unittest
import json
from datetime import datetime, timezone
from types import SimpleNamespace

from equity_research.preliminary import (LEGACY_PRELIMINARY_MODEL_VERSION, PRELIMINARY_MODEL_VERSION,
    TWO_COMPONENT_MODEL_VERSION, allows_research_ranking, preliminary_score)


def fact(field, value, start=None, end="2025-12-31", definition=None):
    return {"query": {"field": field}, "state": "collected", "fact": {
        "field": field, "value": str(value), "period_start": start, "period_end": end,
        "currency": "USD", "accounting_definition": definition or "us-gaap:" + field,
    }}


def company(fields=(), review=None):
    return {"symbol": "TEST", "issuer_id": "0000000001", "fields": list(fields),
            "financial_assessment": review or {"unresolved_checks": ["missing_data"], "watch_flags": []}}


class PreliminaryScoringTests(unittest.TestCase):
    def test_legacy_explicitly_reproduces_but_v2_rejects_a_single_component(self):
        row = company([fact("gross_profit", 45, "2025-01-01"),
                       fact("revenue_total", 100, "2025-01-01")])
        score = preliminary_score(row, None, None, model_version=TWO_COMPONENT_MODEL_VERSION)
        self.assertEqual(score["model_version"], TWO_COMPONENT_MODEL_VERSION)
        self.assertEqual(score["score_type"], "unscored")
        self.assertEqual(score["score_status"], "insufficient_supported_components")
        self.assertEqual(score["observed_component_count"], 1)
        self.assertEqual(score["data_coverage_pct"], 15)
        self.assertIsNone(score["total_score"])
        self.assertEqual(score["used_weights"], {})
        self.assertEqual(score["components"]["profitability"]["score"], 15)
        self.assertIn("assets", score["missing_fields"])
        legacy = preliminary_score(row, None, None, model_version=LEGACY_PRELIMINARY_MODEL_VERSION)
        self.assertEqual(legacy["score_type"], "preliminary")
        self.assertEqual(legacy["total_score"], 100)
        self.assertEqual(legacy["used_weights"], {"profitability": 100})

    def test_v3_single_component_is_numeric_but_list_only(self):
        row = company([fact("gross_profit", 45, "2025-01-01"),
                       fact("revenue_total", 100, "2025-01-01")])
        result = preliminary_score(row, None, None)
        self.assertEqual(result["model_version"], PRELIMINARY_MODEL_VERSION)
        self.assertEqual(result["score_type"], "preliminary")
        self.assertEqual(result["total_score"], 100)
        self.assertEqual(result["confidence"], "very_low")
        self.assertEqual(result["score_status"], "single_component_list_only")
        self.assertEqual(result["observed_component_count"], 1)
        self.assertFalse(result["decision_eligible"])
        self.assertFalse(allows_research_ranking(result))
        self.assertFalse(allows_research_ranking({"confidence": "very_low", "ranking_eligible": True}))
        self.assertNotIn("decision_label", result)

    def test_every_report_keeps_list_only_outside_numbered_ranking(self):
        from equity_research.scoring import render_score_markdown
        from equity_research.score_html import render_score_html
        row = company([fact("gross_profit", 45, "2025-01-01"),
                       fact("revenue_total", 100, "2025-01-01")])
        row.update(preliminary_score(row, None, None), status="preliminary_list_only", blockers=[])
        normal = {**row, "symbol": "RANKED", "confidence": "medium",
                  "ranking_eligible": True, "total_score": 70}
        report = {"as_of": "2026-12-05", "model_version": PRELIMINARY_MODEL_VERSION,
                  "companies": [row, normal], "summary": {"candidates": 2, "scored_companies": 1, "unscored": 0, "critical_review": 0}}
        md = render_score_markdown(report)
        html = render_score_html(report)
        self.assertIn("| 1 | RANKED", md)
        self.assertNotIn("| 1 | TEST", md)
        self.assertIn("| TEST | 100 | 15 |", md)
        self.assertIn("<td>1</td><td>RANKED", html)
        self.assertNotIn("<td>1</td><td>TEST", html)
        self.assertIn("çok düşük", html)

    def test_no_risk_component_from_absent_assessment(self):
        row = company([fact("gross_profit", 45, "2025-01-01"),
                       fact("revenue_total", 100, "2025-01-01")])
        row.pop("financial_assessment")
        score = preliminary_score(row, None, None)
        self.assertEqual(score["observed_component_count"], 1)
        self.assertIsNone(score["components"]["risk"]["score"])

    def test_negative_equity_is_flagged_and_scored_not_excluded(self):
        fields = [fact("assets", 80), fact("liabilities", 100),
                  fact("current_assets", 30), fact("current_liabilities", 20),
                  fact("operating_income", -1, "2025-01-01"),
                  fact("revenue", 100, "2025-01-01")]
        score = preliminary_score(company(fields), None, None)
        self.assertEqual(score["score_type"], "preliminary")
        self.assertEqual(score["components"]["financial_strength"]["score"], 7.5)
        self.assertEqual(score["components"]["profitability"]["score"], 0)
        self.assertEqual(score["observed_component_count"], 2)
        self.assertEqual(sum(score["used_weights"].values()), 100)
        self.assertTrue(allows_research_ranking(score))
        self.assertTrue(score["decision_eligible"])
        self.assertIn("negative_equity_balance_deficit", score["risk_flags"])

    def test_no_observed_core_metric_does_not_get_a_fabricated_score(self):
        score = preliminary_score(company(), None, None)
        self.assertEqual(score["score_type"], "unscored")
        self.assertIsNone(score["total_score"])
        self.assertEqual(score["data_coverage_pct"], 0)
        self.assertEqual(score["score_status"], "no_observable_core_component")
        self.assertFalse(score["decision_eligible"])
        self.assertFalse(allows_research_ranking(score))

    def test_short_market_liquidity_is_labeled_and_gets_only_its_observed_weight(self):
        url = "https://query1.finance.yahoo.com/v8/finance/chart/TEST?interval=1d&range=5d"
        stamps = [int(datetime(2026, 11, d, 16, tzinfo=timezone.utc).timestamp()) for d in (25, 26, 27, 30, 1)]
        response = SimpleNamespace(url=url, body=json.dumps({"chart": {"error": None, "result": [{
            "meta": {"symbol": "TEST", "currency": "USD", "instrumentType": "EQUITY",
                     "dataGranularity": "1d", "range": "5d",
                     "regularMarketTime": int(datetime(2026, 12, 1, 21, tzinfo=timezone.utc).timestamp())},
            "timestamp": stamps,
            "indicators": {"quote": [{"close": [100, 100, 100, 100, 100], "volume": [600000, 600000, 600000, 600000, 600000]}]},
        }]}}), retrieved_at=datetime(2026, 12, 2, tzinfo=timezone.utc), sha256="abc")
        valuation = {"issuer_id": "0000000001", "symbol": "TEST",
                     "source_observations": [{"url": url, "raw_sha256": "abc",
                                               "retrieved_at": "2026-12-02T00:00:00+00:00"}]}
        score = preliminary_score(company(), None, valuation, response)
        self.assertEqual(score["score_type"], "preliminary")
        self.assertEqual(score["confidence"], "very_low")
        self.assertFalse(score["decision_eligible"])
        self.assertEqual(score["observed_component_count"], 1)
        self.assertEqual(score["data_coverage_pct"], 2)
        self.assertEqual(score["components"]["risk"]["score"], 2)
        self.assertIn("short_history_liquidity_only", score["risk_flags"])

    def test_archive_quote_proof_and_conflicting_shapes(self):
        from equity_research.preliminary import preliminary_price_key
        url = "https://query1.finance.yahoo.com/v8/finance/chart/TEST?interval=1d&range=5d"
        issuer = {"issuer_id": "0000000001", "symbol": "TEST"}
        proof = {**issuer, "source_url": url, "raw_sha256": "archive"}
        row = {**issuer, "price_check": {"status": "valid", "evidence": proof}}
        self.assertEqual(preliminary_price_key(company(), row), (url, "archive"))
        row["source_observations"] = [{"url": url, "raw_sha256": "conflict"}]
        self.assertIsNone(preliminary_price_key(company(), row))
        row["source_observations"][0]["raw_sha256"] = "archive"
        self.assertEqual(preliminary_price_key(company(), row), (url, "archive"))

    def test_misaligned_periods_do_not_create_a_margin(self):
        fields = [fact("operating_income", 20, "2025-01-01"),
                  fact("revenue", 100, "2024-01-01")]
        score = preliminary_score(company(fields), None, None)
        self.assertIsNone(score["components"]["profitability"]["score"])


if __name__ == "__main__":
    unittest.main()
