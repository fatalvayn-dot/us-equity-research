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
    def test_liquor_requires_alcohol_context(self):
        def hits(body):
            return m.scan("<p>Item 1. Business</p><p>"+body+"</p><p>Item 1A. Risk Factors</p>")[2]
        for body in (
            "Our product contains chocolate liquor.",
            "Raw Materials and Pricing Cocoa products, including cocoa liquor, cocoa butter and cocoa powder processed from cocoa beans, are the main ingredients.",
            "Our mills recover black liquor.",
            "We recycle mother liquor.",
            "Products sold primarily to industrial customers include diesel exhaust fluid (DEF), urea liquor, nitric acid and aqua ammonia.",
            "Other segment products primarily include DEF, urea liquor, nitric acid and aqua ammonia.",
            "We manufacture liquor.",
            "We sell liquor to industrial customers. Alcohol is used in another process.",
        ):
            self.assertNotIn({"category":"alcohol","keyword":"liquor"},hits(body))
            self.assertEqual(hits(body),[])
        for body in ("We sell wine and liquor.","We operate a liquor store.","We distribute distilled liquor.",
                     "We sell liquor and spirits.","We sell alcoholic liquor.","Our alcohol products include liquor."):
            self.assertIn({"category":"alcohol","keyword":"liquor"},hits(body))
        for body in ("We sell cocoa liquor and spirits.","We recover black liquor and distilled spirits.",
                     "We manufacture urea liquor and alcoholic beverages."):
            self.assertNotIn({"category":"alcohol","keyword":"liquor"},hits(body))
        self.assertNotIn({"category":"alcohol","keyword":"liquor"},hits("We do not sell wine and liquor."))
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
    def test_combined_business_heading_recovery(self):
        body="The issuer produces industrial equipment and operates regional factories serving customers with reliable products and maintenance services. The company supplies components to commercial clients."
        for heading in ("Items 1. and 2. Business and Properties","1 and 2. Business and Properties","<span>Ite</span><span>ms 1 and 2. Busi</span><span>ness and Properties</span>"):
            html="<p>"+heading+"</p><p>"+body+"</p><p>Item 1A. Risk Factors</p><p>We sell beer.</p>"
            section,reason=m.section_details(html)
            self.assertIn("industrial equipment",section)
            self.assertNotIn("beer",section)
            self.assertEqual(reason,"combined_item_end")
            self.assertEqual(m.scan(html)[0],"clean")
    def test_unnumbered_business_uses_toc_targets_not_page_headers(self):
        body="Named issuer produces bacon for retail customers. The company operates manufacturing facilities and delivers products through distributors in regional markets with dedicated employees and equipment."
        html=('<table><tr><td><a href="#biz">Business</a></td></tr><tr><td><a href="#risks">Risk Factors</a></td></tr></table>'
              '<p>Unrelated introduction sells liquor.</p><div id="biz"><p>Business</p><p>'+body+
              '</p><p>Business</p><p>We serve customers.</p></div><div id="risks"><p>Risk Factors</p><p>We sell beer.</p></div>')
        section,reason=m.section_details(html)
        self.assertEqual(reason,"anchor_item_end")
        self.assertIn("bacon",section)
        self.assertNotIn("liquor",section)
        self.assertNotIn("beer",section)
        self.assertEqual(m.scan(html)[0],"match")
    def test_unanchored_unnumbered_and_missing_boundary_stay_unknown(self):
        self.assertEqual(m.scan("<p>Business</p><p>We sell bacon.</p><p>Risk Factors</p>")[0],"unknown")
        self.assertEqual(m.scan("<p>Items 1 and 2. Business and Properties</p><p>We sell bacon.</p>")[0],"unknown")
    def test_combined_heading_ignores_item_two_and_stops_at_item_three(self):
        for heading in ("Items 1 and 2 Business and Properties","Items 1. and 2. Business and Properties","ITEMS 1 AND 2 BUSINESS"):
            html="<p>"+heading+"</p><p>Industrial products.</p><p>Item 2. Properties</p><p>Named issuer makes bacon.</p><p>Item 3. Legal Proceedings</p><p>We sell beer.</p>"
            section,reason=m.section_details(html)
            self.assertEqual(reason,"combined_item_end")
            self.assertIn("bacon",section)
            self.assertNotIn("beer",section)
        self.assertNotIn("bacon",m.section("<p>Item 1. Business</p><p>Industrial products.</p><p>Item 2. Properties</p><p>Named issuer makes bacon.</p>"))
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
