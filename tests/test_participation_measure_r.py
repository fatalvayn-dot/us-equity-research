import copy
import unittest
from datetime import date
from decimal import Decimal
from scripts import participation_measure_r as m

class MeasureTests(unittest.TestCase):
    def test_sic_direct_only_no_automatic_approval(self):
        for sic,status in [("6021","UYGUNSUZ"),("2084","UYGUNSUZ"),("6199","BELİRSİZ"),("3674","BELİRSİZ")]:
            rec=m.sic_receipt("0000000001",sic,"a"*64)
            row=m.classify("ABC","0000000001",["fresh100"],rec,[],None)
            self.assertEqual(row["status"],status)
            self.assertEqual(row["criteria"]["debt_ratio"],"method_unpinned")
            m.validate_row(row)
    def test_companyfacts_exact_context(self):
        annual={"accession":"0000000001-26-000001","form":"10-K","filed":"2026-03-01","end":"2025-12-31"}
        r={"accn":annual["accession"],"form":"10-K","filed":annual["filed"],"end":annual["end"],"val":100}
        data={"facts":{"us-gaap":{"LongTermDebtNoncurrent":{"units":{"USD":[r]}}}}}
        got=m.fact_receipts(data,"0000000001",annual,"b"*64)
        self.assertEqual(len(got),1)
        self.assertEqual(got[0]["value"],"100")
        data["facts"]["us-gaap"]["LongTermDebtNoncurrent"]["units"]["USD"].append({**r,"val":101})
        self.assertEqual(m.fact_receipts(data,"0000000001",annual,"b"*64),[])
    def test_missing_fact_does_not_become_zero(self):
        row=m.classify("ABC","0000000001",["ledger134"],None,[],None)
        self.assertEqual(row["status"],"BELİRSİZ")
        self.assertEqual(row["criteria"]["financial_inventory"],"unavailable")
        self.assertEqual(row["facts"],[])
    def test_guard_forbids_market_fields_and_false_approval(self):
        row=m.classify("ABC","0000000001",["ledger134"],None,[],None)
        for patch in ({"price":10},{"target_price":20},{"volume":99},{"market_cap":500},{"provider_response":{}},{"status":"UYGUN"}):
            with self.assertRaises(ValueError):m.validate_row({**row,**patch})
    def test_cohort_overlap(self):
        prior=[{"issuer_id":"0000000001","symbol":"AAA"},{"issuer_id":"0000000002","symbol":"BBB"}]
        score=[{"issuer_id":"0000000001","symbol":"AAA"},{"issuer_id":"0000000003","symbol":"CCC"}]
        r=m.union_cohorts(prior,score)
        self.assertEqual(len(r),3)
        self.assertEqual(r["0000000001"]["cohorts"],["fresh100","ledger134"])
    def test_public_sec_narrative_only(self):
        receipt=m.alcohol_receipt("0000940944","During fiscal 2026, 10.0 percent of our sales were attributable to the sale of alcoholic beverages.","c"*64)
        self.assertEqual(receipt["value"],"10.0")
        row=m.classify("DRI","0000940944",["fresh100"],None,[],receipt)
        self.assertEqual(row["status"],"UYGUNSUZ")
        m.validate_row(row)
        self.assertIsNone(m.alcohol_receipt("0000940944","Alcohol may be sold.","c"*64))

if __name__=="__main__":unittest.main()
