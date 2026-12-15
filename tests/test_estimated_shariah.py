import unittest
from decimal import Decimal as D
from datetime import date
from scripts import estimated_shariah as m
class EstimatedTests(unittest.TestCase):
    def test_context(self):
        def scan(s):return m.scan("<p>Item 1. Business</p><p>"+s+"</p><p>Item 1A. Risk Factors</p>")[0]
        self.assertEqual(scan("We maintain insurance coverage and pay interest on debt."),"clean")
        self.assertEqual(scan("We sell alcoholic beverages through our retail stores."),"match")
        self.assertEqual(scan("We provide insurance underwriting services."),"match")
        self.assertEqual(scan("Our advertising expenses increased."),"clean")
    def test_strong_review_and_negation(self):
        def scan(s):return m.scan("<p>Item 1. Business</p><p>"+s+"</p><p>Item 1A. Risk Factors</p>")[0]
        for body in ("Named issuer produces liquor and spirits.","Named issuer sells cigars.","Named issuer offers wagering and betting at its casino.","Named issuer makes bacon."):
            self.assertEqual(scan(body),"match")
        self.assertEqual(scan("The issuer does not sell liquor."),"clean")
        self.assertEqual(scan("We do not provide betting. The issuer operates a casino."),"match")
        self.assertEqual(scan("Advertising expenses increased."),"clean")
        self.assertEqual(scan("We provide insurance underwriting services."),"match")
    def test_betting_requires_specific_phrase(self):
        def scan(s):return m.scan("<p>Item 1. Business</p><p>"+s+"</p><p>Item 1A. Risk Factors</p>")[0]
        self.assertEqual(scan("Management is betting on innovation."),"clean")
        for phrase in ("sports betting","online betting","betting services","wagering","casino"):
            self.assertEqual(scan("Named issuer offers "+phrase+"."),"match")
    def test_section_fallback(self):
        for end in ("ITEM 1B. UNRESOLVED STAFF COMMENTS","ITEM 2. PROPERTIES",""):
            html="<table><tr><td>ITEM</td><td>1</td><td>DESCRIPTION OF BUSINESS</td></tr></table><p>Named issuer makes bacon.</p><p>"+end+"</p>"
            self.assertEqual(m.scan(html)[0],"match")
        self.assertEqual(m.section_details("<p>ITEM 1. OTHER</p>")[1],"item_one_heading_unrecognized")
        self.assertLessEqual(len(m.section("<p>ITEM 1. BUSINESS</p>"+("word "*50000))),200000)
        html="<p>ITEM 1. BUSINESS</p><p>1</p><p>ITEM 1A. RISK FACTORS</p><p>ITEM 1. BUSINESS</p><p>Named issuer makes bacon.</p>"
        self.assertEqual(m.scan(html)[0],"match")
    def test_thresholds(self):
        self.assertEqual(m.decision(False,"clean",D(24),D(24),None),"TAHMİNİ UYGUN")
        self.assertEqual(m.decision(False,"clean",D("24.0001"),D(1),None),"BELİRSİZ")
        self.assertEqual(m.decision(False,"clean",D(1),D(1),D("4.1")),"BELİRSİZ")
        self.assertEqual(m.decision(True,"clean",D(1),D(1),None),"UYGUNSUZ")
    def test_debt_and_cash_hierarchy(self):
        vals={"DebtAndCapitalLeaseObligations":D(100),"DebtCurrent":D(30),"LongTermDebtNoncurrent":D(70),"ShortTermBorrowings":D(5)}
        v,t,method=m.debt(vals);self.assertEqual(v,D(100));self.assertEqual(t,["DebtAndCapitalLeaseObligations"])
        v,t,method=m.debt({"LongTermDebtCurrent":D(3),"LongTermDebtNoncurrent":D(5),"ShortTermBorrowings":D(2)})
        self.assertEqual(v,D(10))
        self.assertEqual(m.cash({"CashAndCashEquivalentsAtCarryingValue":D(10),"Assets":D(100)})[0],D(100))
        self.assertIsNone(m.cash({"CashAndCashEquivalentsAtCarryingValue":D(10)})[0])
    def test_month_end(self):
        days=["2026-10-30","2026-11-30","2026-12-11"]
        self.assertEqual(m.month_ends(days,date(2026,12,11)),days[:2])
    def test_no_share_value_in_receipt(self):
        row={"accession":"0000000001-26-000001","concept":"dei:EntityCommonStockSharesOutstanding","context":{"end":"2026-01-01","filed":"2026-02-01","form":"10-K","start":None,"unit":"shares"},"value":"100","sha256":"a"*64,"url":"https://data.sec.gov/api/xbrl/companyfacts/CIK0000000001.json"}
        out=m.redact_fact(row)
        self.assertNotIn("value",out)
        with self.assertRaises(ValueError):m.validate_receipt({**out,"value":"100"},"0000000001")
    def test_historical_exclusion_identity(self):
        from unittest.mock import patch
        ids=[str(i).zfill(10) for i in range(1,213)]
        members={c:"X"+str(i) for i,c in enumerate(ids)}
        excluded=ids[-1];sym=members.pop(excluded)
        prior={c:{"symbol":members.get(c,sym)} for c in ids}
        with patch.object(m,"BASE_TOP",()),patch.object(m.p,"registry",return_value={excluded:{"symbol":sym}}):
            out=m.infos_for({"candidates":[]},members,prior)
            self.assertEqual(len(out),212)
            with self.assertRaises(ValueError):m.infos_for({"candidates":[{"issuer_id":excluded,"symbol":sym}]},members,prior)
        with patch.object(m,"BASE_TOP",()),patch.object(m.p,"registry",return_value={}):
            with self.assertRaises(ValueError):m.infos_for({"candidates":[]},members,prior)
if __name__=="__main__":unittest.main()
