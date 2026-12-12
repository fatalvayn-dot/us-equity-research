import copy
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from scripts import learning_v2 as m

class LearningTests(unittest.TestCase):
    def fixture(self):
        published=datetime(2026,12,7,13,46,tzinfo=timezone.utc)
        rows=[("ABC","İZLE",True),("DEF","BEKLE",True)]
        return m.build_manifest(rows,published,"2026-12-04",expected=2)
    def test_original_entry_and_maturity(self):
        manifest=self.fixture()
        self.assertEqual(manifest["entry_session"],"2026-12-07")
        self.assertEqual(manifest["due"],"2027-01-07")
        m.validate_manifest(manifest,expected=2)
    def test_chain_tampering_and_order(self):
        original=self.fixture()
        for changed in ("decision","symbol","previous_hash","hash","reference_session"):
            x=copy.deepcopy(original)
            x["rows"][0][changed]="tampered"
            with self.assertRaises(ValueError):m.validate_manifest(x,expected=2)
        x=copy.deepcopy(original);x["rows"].reverse()
        with self.assertRaises(ValueError):m.validate_manifest(x,expected=2)
    def test_deterministic_selection_skip(self):
        roster=[("AAA","0000000001"),("BBB","0000000002"),("CCC","0000000003")]
        a=m.order(roster);self.assertEqual(a,m.order(list(reversed(roster))))
        available={a[0][0]:None,a[1][0]:("İZLE",True),a[2][0]:("BEKLE",True)}
        self.assertEqual(m.choose(a,lambda s,c:available[s],2),[(a[1][0],"İZLE",True),(a[2][0],"BEKLE",True)])
    def test_maturity_simulation_no_raw(self):
        manifest=self.fixture();r=manifest["rows"][0]
        now=datetime(2027,1,8,4,tzinfo=timezone.utc)
        values={"2026-12-04":Decimal("83.12"),"2026-12-07":Decimal("100"),"2027-01-07":Decimal("107")}
        row=m.evaluate_result(r,values,values,now,Decimal("2"))
        self.assertEqual(row["result"],"DOĞRU")
        self.assertEqual(row["return_pct"],7.0)
        self.assertEqual(row["comparison_spy_difference_pct"],5.0)
        m.validate_result(row,{r["symbol"]})
        for key,value in (("price",83.12),("volume",987),("market_cap",123),("provider_response",{}),("reason","price 83.12")):
            with self.assertRaises(ValueError):m.validate_result({**row,key:value},{r["symbol"]})
    def test_incomplete_is_not_wrong(self):
        r=self.fixture()["rows"][0];now=datetime(2027,1,8,4,tzinfo=timezone.utc)
        result=m.evaluate_result(r,{}, {},now,None)
        self.assertEqual(result["result"],"BEKLEME")
        self.assertIsNone(result["return_pct"])
    def test_manifest_forbids_raw_fields_and_wrong_direction(self):
        x=self.fixture()
        for patch in ({"price":83.12},{"volume":999},{"market_cap":100},{"provider_response":{}},{"decision":"AL"}):
            obj=copy.deepcopy(x)
            obj["rows"][0].update(patch)
            with self.assertRaises(ValueError):m.validate_manifest(obj,expected=2)
    def test_write_once_refuses_existing_record(self):
        from unittest.mock import Mock
        ledger=m.Ledger("synthetic-test-token")
        ledger.read=Mock(return_value={"already":True})
        ledger.api=Mock()
        with self.assertRaises(ValueError):ledger.write_once("results",{})
        ledger.api.assert_not_called()
    def test_workflow_scope_and_cron_match(self):
        from pathlib import Path
        y=Path(".github/workflows/learning-v2.yml").read_text()
        self.assertIn("cron: '23 4 * * *'",y)
        self.assertIn("github.event.schedule == '23 4 * * *'",y)
        self.assertIn("workflow_dispatch:",y)
        self.assertNotIn("upload-artifact",y)
        self.assertNotIn("GITHUB_STEP_SUMMARY",y)
        self.assertIn("persist-credentials: false",y)
    def test_no_double_result(self):
        self.assertFalse(m.can_finalize(True,True,True))
        self.assertFalse(m.can_finalize(False,False,False))
        self.assertTrue(m.can_finalize(False,True,False))
        self.assertTrue(m.can_finalize(False,False,True))

if __name__=="__main__":unittest.main()
