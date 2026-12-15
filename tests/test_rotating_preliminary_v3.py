"""Offline checks for the independent rotating v3 pipeline."""
import unittest
from datetime import date
from decimal import Decimal
from scripts import rotating_preliminary_v3 as m

class RotationTests(unittest.TestCase):
    def test_oldest_attempt_first_and_full_cycle(self):
        members={str(i).zfill(10):"X"+str(i) for i in range(1,667)}
        state={}
        seen=set()
        for n in range(5):
            today=date(2026,12,7+n)
            batch=m.select(members,state)
            self.assertEqual(len(batch),134)
            if n<4:
                self.assertFalse(seen.intersection(batch))
            seen.update(batch)
            for cik in batch:
                state[cik]={"attempt_date":today.isoformat(),"score_date":today.isoformat()}
        self.assertEqual(len(seen),666)

    def test_state_rejects_extra_fields_and_unknown_issuer(self):
        members={"0000000001":"ABC"}
        for state in ({"0000000001":{"attempt_date":"2026-12-07","score_date":None,"price":7}},
                      {"0000000002":{"attempt_date":"2026-12-07","score_date":None}}):
            with self.assertRaises(ValueError):
                m.validate_state(state,members,date(2026,12,12))

    def test_unscored_attempt_does_not_block_rotation(self):
        members={"0000000001":"ABC","0000000002":"DEF"}
        state={"0000000001":{"attempt_date":"2026-12-07","score_date":None}}
        self.assertEqual(m.select(members,state,limit=1),["0000000002"])

class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.row={"symbol":"ABC","score":40.0,"confidence":"Düşük",
                  "coverage_pct":20.0,"component_count":1,"very_low":True,
                  "ranking_eligible":False,"decision_eligible":False,
                  "reasons":["single_component_list_only","valuation_unverified"]}
    def test_safe_projection(self):
        m.validate_row(self.row,{"ABC"})
        result={"total_score":Decimal("40"),"confidence":"very_low",
                "data_coverage_pct":Decimal("20"),"observed_component_count":1,
                "ranking_eligible":False,"score_status":"single_component_list_only",
                "components":{"valuation":{"basis":{"price_source":{"value":Decimal("123.45")}}}}}
        self.assertEqual(m.public_row("ABC",result,["valuation_unverified"]),self.row)
    def test_leak_guard(self):
        for patch in ({"price":12.34},{"volume":1234},{"market_cap":5},
                      {"provider_response":{}},{"reasons":["close=12.34"]},
                      {"score":123.45},{"coverage_pct":"$25"},{"symbol":"ABC 9.5"},
                      {"decision_eligible":True},{"confidence":"Yüksek"}):
            with self.subTest(patch=patch):
                with self.assertRaises(ValueError):
                    m.validate_row({**self.row,**patch},{"ABC"})
    def test_missing_not_zero(self):
        row=m.public_row("ABC",None,["sec_unavailable"])
        self.assertIsNone(row["score"])
        self.assertEqual(row["component_count"],0)
        m.validate_row(row,{"ABC"})

class ModelTests(unittest.TestCase):
    def test_existing_v3_not_reimplemented(self):
        from equity_research.preliminary import preliminary_score, PRELIMINARY_MODEL_VERSION
        self.assertIs(m.preliminary_score,preliminary_score)
        self.assertEqual(m.PRELIMINARY_MODEL_VERSION,PRELIMINARY_MODEL_VERSION)
    def test_request_budget(self):
        self.assertLessEqual(m.MAX_SEC_GET,501)
        self.assertGreaterEqual(m.SEC_INTERVAL,0.1)
        self.assertLessEqual(m.RUNTIME_SECONDS,3600)

class ReportTests(unittest.TestCase):
    def test_report_guard_rejects_extra_top_level_and_derived_count_mismatch(self):
        r=m.public_row("ABC",None,["sec_unavailable"])
        obj=m.make_report([r],1,"2026-12-11",False,10)
        m.validate_report(obj,{"ABC"})
        for extra in ({"provider_response":{}},{"volume":123456},
                      {"coverage_pct":99},{"scored":1},{"runtime_seconds":4000},
                      {"benchmark_session_verified":"123.45"}):
            with self.assertRaises(ValueError):
                m.validate_report({**obj,**extra},{"ABC"})

    def test_publication_paths_are_exact(self):
        from pathlib import Path
        y=Path(".github/workflows/rotating-preliminary-v3.yml").read_text()
        self.assertIn("workflow_dispatch:",y)
        self.assertNotIn("  schedule:",y)
        self.assertIn("K2_STAGE: ${{ inputs.stage }}",y)
        self.assertIn("python -m scripts.k2_orchestrator guard",y)
        self.assertIn("timeout-minutes: 60",y)
        self.assertEqual(y.count("retention-days: 7"),2)
        self.assertIn("path: ${{ runner.temp }}/rotating-v3/results.json",y)
        self.assertIn("path: ${{ runner.temp }}/rotating-v3/state.json",y)
        self.assertNotIn("contents: write",y)
        self.assertNotIn("GITHUB_STEP_SUMMARY",y)

    def test_sec_budget_never_attempts_after_limit(self):
        from time import monotonic
        from unittest.mock import Mock
        sec=m.SecBudget(None,monotonic()+100)
        sec.stop=None
        sec.count=m.MAX_SEC_GET
        request=Mock()
        sec.transports={"application/json":request}
        result,reason=sec.get("https://data.sec.gov/example")
        self.assertIsNone(result)
        self.assertEqual(reason,"sec_budget")
        request.get.assert_not_called()

if __name__=="__main__":
    unittest.main()
