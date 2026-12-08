from datetime import date
import unittest

from equity_research.forward_wide_risk import annotate, receipt_index, safe_receipt


class WideRiskInfo(unittest.TestCase):
    cutoff=date(2026,12,8)
    row={"issuer_id":"0000000123","symbol":"EX","score_type":"full","total_score":"82",
         "automatic_full_score":"82","ranking_eligible":True,"decision_eligible":False}

    def test_risk_is_information_even_for_critical_proof(self):
        checks={"internal_controls":{"state":"flagged","evidence":[{"source":
                "https://www.sec.gov/Archives/edgar/data/123/example.htm"}]},
                "cycle_peak":{"state":"clear","evidence":[]},
                "share_classes":{"state":"clear","evidence":[{"source":
                "https://www.sec.gov.example.test/Archives/edgar/data/123/example.htm"}]}}
        index=receipt_index({"risk_as_of":"2026-12-07","rows":[dict(self.row,checks=checks)]},self.cutoff)
        result=annotate(self.row,index,self.cutoff)
        info=result.pop("sec_risk_info")
        self.assertEqual(self.row,result)
        self.assertEqual(info["flags"],["internal_controls"])
        self.assertEqual(info["coverage"],1)
        self.assertFalse(info["affects_score_or_gate"])
        self.assertEqual(info["checks"]["cycle_peak"]["state"],"unknown")
        self.assertEqual(info["checks"]["share_classes"]["state"],"unknown")

    def test_wrong_ticker_stale_and_future_do_not_affect_score(self):
        index={("0000000123","MISMATCH"):(self.cutoff,{})}
        self.assertEqual(annotate(self.row,index,self.cutoff)["sec_risk_info"]["coverage"],0)
        index={("0000000123","EX"):(date(2026,11,28),{})}
        self.assertIsNone(annotate(self.row,index,self.cutoff)["sec_risk_info"]["risk_as_of"])
        with self.assertRaises(ValueError):
            receipt_index({"risk_as_of":"2026-12-09","rows":[]},self.cutoff)


    def test_risk_receipt_errors_fall_back_without_veto(self):
        for raw in (b"not JSON",b'{"risk_as_of":"2026-12-09","rows":[]}'):
            index,status=safe_receipt(raw,self.cutoff)
            self.assertEqual(status,"bad_or_future_receipt")
            self.assertEqual(annotate(self.row,index,self.cutoff).get("automatic_full_score"),"82")
