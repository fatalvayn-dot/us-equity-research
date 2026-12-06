import unittest
from datetime import date
from equity_research.forward_sec_risk import CHECKS, Filing, checked, classify, filed_signals, dated_events

def synthetic(content):
    return Filing(f"""<html xmlns:us-gaap="https://fasb.org/us-gaap/2025">
    <ix:header><xbrli:context id="current">
    <xbrli:identifier scheme="http://www.sec.gov/CIK">123</xbrli:identifier>
    <xbrli:startDate>2026-01-01</xbrli:startDate><xbrli:endDate>2026-09-30</xbrli:endDate>
    <xbrldi:explicitMember dimension="srt:MajorCustomersAxis">x:CustomerMember</xbrldi:explicitMember>
    </xbrli:context><xbrli:context id="parent">
    <xbrli:identifier scheme="http://www.sec.gov/CIK">123</xbrli:identifier>
    <xbrli:startDate>2026-01-01</xbrli:startDate><xbrli:endDate>2026-09-30</xbrli:endDate></xbrli:context>
    <xbrli:unit id="p"><xbrli:measure>xbrli:pure</xbrli:measure></xbrli:unit>
    <xbrli:unit id="usd"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
    </ix:header><body>{content}</body></html>""".encode())

class SecurityRiskTests(unittest.TestCase):
    def test_clean_only_with_all_clear_and_numeric(self):
        checks={k:checked("clear") for k in CHECKS}
        self.assertTrue(classify(checks,True)["auto_full"])
        self.assertFalse(classify(checks,False)["auto_full"])
        checks["customer_concentration"]=checked("unknown")
        self.assertEqual(classify(checks,True)["risk_class"],"kanıt eksik")
        checks["late_filing"]=checked("flagged")
        self.assertEqual(classify(checks,True)["risk_class"],"bayraklı")
        self.assertFalse(classify(checks,True)["auto_full"])

    def test_exact_concentration_above_ten_and_right_issuer(self):
        fact=lambda n:f'<ix:nonFraction name="us-gaap:ConcentrationRiskPercentage1" contextRef="current" unitRef="p" scale="-2">{n}</ix:nonFraction>'
        doc=synthetic(fact(10)+fact(36))
        self.assertEqual([x["percent"] for x in filed_signals("0000000123",{"period_end":"2026-09-30"},doc)[0]["customer_concentration"]],["36.00"])
        self.assertFalse(filed_signals("0000000124",{"period_end":"2026-09-30"},doc)[0]["customer_concentration"])
        self.assertFalse(filed_signals("0000000123",{"period_end":"2025-09-30"},doc)[0]["customer_concentration"])

    def test_controls_real_context_and_negation(self):
        rec={"period_end":"2026-09-30"}
        positive=synthetic("Management identified a material weakness in internal control over financial reporting.")
        self.assertIn("identified a material weakness",filed_signals("0000000123",rec,positive)[0]["internal_controls"][0]["context"])
        negative=synthetic("Management has not identified any material weaknesses. Disclosure controls and procedures were effective.")
        flags, clear=filed_signals("0000000123",rec,negative)
        self.assertFalse(flags["internal_controls"])
        self.assertIn("internal_controls",clear)

    def test_nonrecurring_ratio_does_not_use_dimensional_or_duplicate_operands(self):
        f=lambda n,v:f'<ix:nonFraction name="us-gaap:{n}" contextRef="parent" unitRef="usd">{v}</ix:nonFraction>'
        doc=synthetic(f("NetIncomeLoss",100)+f("AssetImpairmentCharges",12)+f("AssetImpairmentCharges",12))
        signals,_=filed_signals("0000000123",{"period_end":"2026-09-30"},doc)
        self.assertEqual([r["abs_item_to_abs_net_income_pct"] for r in signals["nonrecurring_items"]],["12.00"])


    def test_merger_dates_and_continuations(self):
        end=date(2026,12,6)
        self.assertFalse(list(dated_events("On August 1, 2025, we completed our acquisition.",end)))
        self.assertFalse(list(dated_events("Item 2.01 Completion of Acquisition or Disposition of Assets.",end)))
        company=synthetic('<ix:nonNumeric name="us-gaap:BusinessCombinationDisclosureTextBlock" '
            'contextRef="parent" continuedAt="more">Combination</ix:nonNumeric>'
            '<ix:continuation id="more">On May 18, 2026, we completed our acquisition.</ix:continuation>')
        proof=filed_signals("0000000123",{"period_end":"2026-09-30"},company,end)[0]["material_acquisition"][0]
        self.assertEqual(proof["event_on"],"2026-05-18")
