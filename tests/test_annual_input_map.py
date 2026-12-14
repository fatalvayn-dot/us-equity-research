import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch
from scripts import rotating_preliminary_v3 as r
from scripts import annual_input_map as m
from scripts import score_ledger as ledger

class InputMapTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.cik="0000000001"
        self.a="0000000001-26-000001"
    def response(self, primary=True, capex=True):
        from equity_research.transport import Response
        import json
        facts={}
        for name in r.FIELDS:
            spec=r.SPECS[name]
            if name=="revenue" and not primary:continue
            if name=="capital_expenditure" and not capex:continue
            row={"end":"2025-12-31","filed":"2026-02-01","form":"10-K","accn":self.a,"val":100}
            if not spec.instant:row["start"]="2025-01-01"
            if name in ("revenue","revenue_total"):
                row["val"]=1000
            facts[spec.tag]={"units":{"USD":[row]}}
        if not capex:
            facts["PaymentsToAcquireProductiveAssets"]={"units":{"USD":[{"start":"2025-01-01","end":"2025-12-31","filed":"2026-02-01","form":"10-K","accn":self.a,"val":10}]}}
        return Response(r.companyfacts_url(self.cik),json.dumps({"cik":1,"entityName":"Fixture","facts":{"us-gaap":facts}}).encode(),self.now)
    def test_primary_score_is_bit_identical(self):
        resp=self.response()
        old,peer,_=r.financial_inputs(resp,self.cik,"ABC",self.now)
        new,newpeer,flags,receipts=m.mapped_inputs(resp,self.cik,"ABC",self.now)
        self.assertEqual(new,old)
        self.assertEqual(newpeer,peer)
        self.assertEqual(receipts,[])
        self.assertEqual(r.preliminary_score(new,newpeer,{}),r.preliminary_score(old,peer,{}))
        self.assertNotIn("annual_fact_missing",flags)
    def test_proxy_provenance_and_field_flags(self):
        resp=self.response(primary=False,capex=False)
        old,peer,_=r.financial_inputs(resp,self.cik,"ABC",self.now)
        new,newpeer,flags,receipts=m.mapped_inputs(resp,self.cik,"ABC",self.now)
        self.assertEqual({x["field"]:x["concept"] for x in receipts},{"revenue":"us-gaap:Revenues","capital_expenditure":"us-gaap:PaymentsToAcquireProductiveAssets"})
        self.assertTrue(all(x["map_version"]==m.VERSION for x in receipts))
        self.assertNotIn("annual_missing_revenue",flags)
        self.assertIsNotNone(r.preliminary_score(new,newpeer,{})["components"]["cash_flow"]["score"])
        self.assertIsNone(r.preliminary_score(old,peer,{})["components"]["cash_flow"]["score"])
    def test_ledger_mixed_schema_and_leak(self):
        members={str(i).zfill(10):"X"+str(i) for i in range(1,135)}
        rows=[r.public_row(s,None,["sec_unavailable"]) for s in members.values()]
        meta={"run_id":1,"run_attempt":1,"run_started_at":"2026-12-12T12:00:00Z","artifact_id":2,"artifact_sha256":"a"*64}
        a=ledger.append_batch([],r.make_report(rows,134,"2026-12-11",False,10),meta,members)
        new=[m.decorate(x,[]) for x in rows]
        b=ledger.append_batch([a],r.make_report(new,134,"2026-12-11",False,10),{**meta,"run_id":3,"artifact_id":4},members)
        self.assertNotIn("input_map_version",a["rows"][0])
        self.assertEqual(b["rows"][0]["input_map_version"],m.VERSION)
        self.assertEqual(ledger.verify([a,b],members),b["rows"][-1]["hash"])
        with self.assertRaises(ValueError):r.validate_row({**new[0],"input_map_version":"bogus"},{new[0]["symbol"]})
        with self.assertRaises(ValueError):r.validate_row({**new[0],"price":1},{new[0]["symbol"]})
    def test_no_cross_concept_growth(self):
        resp=self.response(primary=False)
        _,peer,_,_=m.mapped_inputs(resp,self.cik,"ABC",self.now)
        self.assertIsNone(peer)

if __name__=="__main__":unittest.main()
