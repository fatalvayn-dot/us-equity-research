"""Publication boundary: no raw prices even if an input contains them."""
import unittest
import json
from pathlib import Path
from scripts.public_research_projection import project
ROOT=Path(__file__).resolve().parents[1]

class PublicProjectionTests(unittest.TestCase):
    def test_score_uses_only_derived_allowlist(self):
        data={"companies":[{"symbol":"AAPL","score_type":"preliminary","total_score":"78.5",
            "data_coverage_pct":"57","confidence":"medium","missing_fields":["shares","price","raw 91919.123"],
            "valuation":{"price":{"value":91919.123},"market_cap":82828.987},
            "risk_flags":["secret 91919.123"],"market_risk":{"volume":717171},
            "score_status":"scored"}]}
        result=project(data,"score")
        row=result["companies"][0]
        self.assertEqual(row["score"],78.5)
        self.assertEqual(row["coverage_pct"],57)
        self.assertEqual(row["confidence"],"medium")
        self.assertIn("shares",row["waiting_reasons"])
        self.assertNotIn("raw 91919.123",json.dumps(result))
        for raw in ("91919.123","82828.987","717171","valuation","market_risk"):
            self.assertNotIn(raw,json.dumps(result))

    def test_valuation_is_status_only(self):
        d={"companies":[{"symbol":"IBM","identity_status":"exact_match",
            "price_check":{"status":"valid","evidence":{"value":123456.789}},
            "share_check":{"status":"verified_dated_share_class","evidence":{"value":998877}},
            "history_check":{"status":"not_started","evidence":{"volume":837372}}}]}
        r=project(d,"valuation")
        self.assertEqual(r["companies"][0]["price_status"],"valid")
        self.assertEqual(r["companies"][0]["history_status"],"not_started")
        for raw in ("123456.789","998877","837372","evidence"):
            self.assertNotIn(raw,json.dumps(r))

    def test_invalid_scores_and_symbols_fail_closed(self):
        for bad in ("NaN","Infinity","101","-1",True):
            with self.assertRaises(ValueError):
                project({"companies":[{"symbol":"AAPL","total_score":bad}]},"score")
        with self.assertRaises(ValueError):
            project({"companies":[{"symbol":"AAPL\nraw 19"}]},"score")

    def test_duplicate_symbol_rejected(self):
        with self.assertRaises(ValueError):
            project({"companies":[{"symbol":"AAPL"},{"symbol":"AAPL"}]},"score")

    def test_production_publish_paths_are_fixed(self):
        for name in ("valuation-live","first-live-score"):
            text=(ROOT/".github/workflows"/(name+".yml")).read_text()
            self.assertIn("vars.YAHOO_AUTOMATED_ACCESS_AUTHORIZED == 'true'",text)
            self.assertIn("scripts.public_research_projection",text)
            self.assertIn("path: public-research.json",text)
            self.assertIn("retention-days: 7",text)
            self.assertNotIn("path: data/first-score-work\n",text)
            self.assertNotIn("            data/valuation-current\n",text)
