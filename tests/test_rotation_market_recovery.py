"""Offline M1 regression: a bad symbol must not poison a whole rotation batch."""
import unittest
from datetime import date
from unittest.mock import patch
from scripts import rotating_preliminary_v3 as m

class RecoveryTests(unittest.TestCase):
    def test_split_recovers_valid_neighbors(self):
        calls=[]
        def request(query,headers,timeout):
            symbols=query["symbols"].split(",")
            calls.append(symbols)
            if "BAD" in symbols:
                return {"bars":{"BAD":[{"t":"2026-12-11T05:00:00Z","c":0,"v":1}]},"next_page_token":None}
            return {"bars":{s:[{"t":"2026-12-11T05:00:00Z","c":1,"v":1}] for s in symbols},"next_page_token":None}
        with patch.object(m,"sleep"):
            out,errors,receipts=m.rotation_market_pages(["AAA","BAD","CCC","DDD"],date(2026,12,11),"raw",("synthetic","synthetic"),m.monotonic()+120,request=request)
        self.assertEqual(set(out),{"AAA","CCC","DDD"})
        self.assertEqual(errors,{"BAD":"market_unavailable"})
        self.assertGreater(len(calls),1)
        self.assertTrue(any(r["split_depth"]>0 for r in receipts))
        m.validate_market_receipts(receipts)
        for r in receipts:
            self.assertNotIn("body",r)
            self.assertNotIn("error_message",r)
    def test_auth_failure_does_not_split(self):
        from urllib.error import HTTPError
        calls=[]
        def request(query,headers,timeout):
            calls.append(query["symbols"])
            raise HTTPError("https://example.invalid",403,"synthetic",None,None)
        with patch.object(m,"sleep"):
            out,errors,receipts=m.rotation_market_pages(["AAA","BBB"],date(2026,12,11),"all",("synthetic","synthetic"),m.monotonic()+120,request=request)
        self.assertEqual(len(calls),1)
        self.assertEqual(set(errors),{"AAA","BBB"})
        self.assertEqual(out,{})
        self.assertEqual(receipts[0]["http_status"],403)
    def test_priority_is_bounded_and_legacy_state_valid(self):
        members={str(i).zfill(10):"X"+str(i) for i in range(1,201)}
        state={str(i).zfill(10):{"attempt_date":"2026-12-12","score_date":"2026-12-12","market_retry":True} for i in range(1,41)}
        state["0000000041"]={"attempt_date":"2026-12-12","score_date":"2026-12-12"}
        m.validate_state(state,members,date(2026,12,14))
        selected=m.select(members,state)
        self.assertEqual(len(selected),134)
        self.assertEqual(len(set(selected)),134)
        self.assertEqual(sum(c in state and state[c].get("market_retry",False) for c in selected),34)
        self.assertEqual(selected[0],"0000000001")
        self.assertIn("0000000042",selected)
    def test_receipt_guard(self):
        good={"adjustment":"raw","batch_index":1,"symbols":["AAA"],"split_depth":0,"page_index":1,"http_status":200,"error_code":"ok"}
        m.validate_market_receipts([good])
        for key in ("price","volume","market_cap","target_price","provider_response"):
            with self.assertRaises(ValueError):m.validate_market_receipts([{**good,key:1}])
        with self.assertRaises(ValueError):m.validate_market_receipts([{**good,"error_code":"USD 1.23"}])

if __name__=="__main__":unittest.main()
