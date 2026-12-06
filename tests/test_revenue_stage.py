import unittest

from equity_research.preliminary import preliminary_score, revenue_stage


def revenue(value=0, **changes):
    return {"issuer_id": "0000000001", "value": value, "period_start": "2025-01-01",
            "period_end": "2025-12-31", "currency": "USD",
            "accounting_definition": "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
            "form": "10-K", "filing_accession": "0000000001-26-000001",
            "consolidation_scope": "SEC_companyfacts_entire_filing_entity", **changes}


class RevenueStageTests(unittest.TestCase):
    def test_zero_or_negative_explicit_audited_revenue_is_not_missing(self):
        for value in (0, -20):
            fields = {
                **{k: {"value": v, "period_end": "2025-12-31", "currency": "USD"}
                   for k, v in (("assets", 40), ("liabilities", 10),
                                ("current_assets", 30), ("current_liabilities", 8))},
                "revenue": revenue(value),
                "gross_profit": revenue(10),
            }
            company = {"symbol": "TEST", "issuer_id": "0000000001",
                       "fields": [{"query": {"field": k}, "state": "collected", "fact": f}
                                  for k, f in fields.items()]}
            score = preliminary_score(company, None, None)
            self.assertEqual(score["company_stage"], "gelirsiz_evre")
            self.assertEqual(score["confidence"], "very_low")
            self.assertEqual(score["observed_component_count"], 1)
            self.assertEqual(score["total_score"], 100)
            self.assertFalse(score["decision_eligible"])
            self.assertEqual(set(score["component_status"]), {"growth", "cash_flow"})
            self.assertTrue(all(r["state"] == "structurally_not_applicable"
                                and r["reason"] == "nonpositive_revenue"
                                for r in score["component_status"].values()))
            self.assertNotIn("revenue", score["missing_fields"])
            self.assertNotIn("prior_revenue", score["missing_fields"])
            self.assertIn("operating_cash_flow", score["missing_fields"])  # actual valuation gap

    def test_unconfirmed_and_currently_positive_are_not_labeled(self):
        bad = [None, {}, revenue(None), revenue("NaN"), revenue(5), revenue(form="10-Q"),
               revenue(period_start="2025-10-01"), revenue(segments={"segment": "R&D"}),
               revenue(issuer_id="0000000002"), revenue(consolidation_scope="unknown")]
        for row in bad:
            with self.subTest(row=row):
                self.assertIsNone(revenue_stage({"revenue": row}, "0000000001", ["financial_strength"]))
        self.assertIsNone(revenue_stage({"revenue": revenue(), "revenue_total": revenue(20)},
                                       "0000000001", ["financial_strength"]))
        self.assertIsNone(revenue_stage({"revenue": revenue()}, "0000000001", ["financial_strength", "risk"]))
        self.assertIsNone(revenue_stage({"revenue": revenue()}, "0000000001", ["growth"]))

    def test_alternate_consolidated_revenue_is_supported(self):
        self.assertEqual(revenue_stage({"revenue_total": revenue()}, "0000000001",
                         ["financial_strength"])["field"], "revenue_total")
