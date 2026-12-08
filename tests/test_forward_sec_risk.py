import unittest
from datetime import date
from equity_research.forward_sec_risk import CHECKS, Filing, checked, classify, filed_signals, dated_events, controls_evidence, positive_candidate
from scripts.us_forward_sec_risk import notice_narrative, cycle_scope, exact_capex_change
from equity_research.forward_sec_risk import control_review_evidence, going_evidence
from decimal import Decimal
from types import SimpleNamespace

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
        self.assertTrue(classify(checks,True)["auto_full"])
        self.assertEqual(classify(checks,True)["confidence"],"orta")
        self.assertEqual(classify(checks,True,"orta")["confidence"],"düşük")
        checks["trading_halt"]=checked("unknown")
        self.assertFalse(classify(checks,True)["auto_full"])
        checks["trading_halt"]=checked("clear")
        checks["share_classes"]=checked("flagged")
        out=classify(checks,True)
        self.assertEqual(out["info_flags"],["share_classes"])
        self.assertEqual(out["missing_info"],["customer_concentration"])
        self.assertTrue(out["auto_full"])
        checks["late_filing"]=checked("flagged")
        self.assertEqual(classify(checks,True)["risk_class"],"kritik bekleyen")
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

    def test_delayed_nt_narrative_and_current_control(self):
        rec={"form":"NT 10-Q","source":"https://www.sec.gov/filing"}
        story=notice_narrative("Part II Refer to Part III of this form. PART III - NARRATIVE "
                               "State below in reasonable detail why the report is late. "
                               "The board began an independent investigation. The company "
                               "identified material weaknesses in its internal control over financial reporting. "
                               "Part IV Other Information")
        self.assertNotIn("Part II",story)
        self.assertEqual(controls_evidence(rec,story)[0][0]["form"],"NT 10-Q")

    def test_remediation_context_is_not_a_blanket_exemption(self):
        historical=("We previously identified material weaknesses in our internal control over financial reporting. "
                    "We have remediated the material weaknesses through testing. "
                    "Our internal control over financial reporting was effective.")
        self.assertEqual(controls_evidence({},historical),([],True))
        current="Management identified a material weakness in internal control; it was not remediated."
        self.assertTrue(controls_evidence({},historical+" "+current)[0])
        adjacent=("Management identified a material weakness in internal control. "
                  "This material weakness was remediated.")
        self.assertFalse(controls_evidence({},adjacent)[0])
        self.assertTrue(controls_evidence({},adjacent.replace("was remediated","was not remediated"))[0])

    def test_full_does_not_imply_positive_decision_gate(self):
        checks={k:checked("clear") for k in CHECKS}
        checks["cycle_peak"]=checked("flagged")
        args={"full_score":True,"cyclical":True,"normalized_valuation":True,
              "participation_confirmed":True,"human_review":True}
        self.assertTrue(positive_candidate(checks,**args))
        for k in args:
            if k!="cyclical":
                self.assertFalse(positive_candidate(checks,**dict(args,**{k:False})),k)
        checks["internal_controls"]=checked("unknown")
        self.assertFalse(positive_candidate(checks,**args))


    def test_pltr_and_dvn_qualified_current_controls(self):
        pltr="Our disclosure controls and procedures were, in design and operation, effective at a reasonable assurance level."
        dvn=("Our disclosure controls and procedures (as defined in Rules 13a-15(e) "
             "and 15d-15(e) under the Securities Exchange Act of 1934) were effective as of September 30, 2026.")
        for sentence in (pltr,dvn,"Our disclosure controls and procedures were designed and operating effectively."):
            self.assertTrue(controls_evidence({},sentence)[1],sentence)
        self.assertFalse(controls_evidence({},pltr.replace("were,","were not,"))[1])

    def test_ambiguous_controls_have_raw_review_evidence_not_missing(self):
        phrase="Management concluded that the disclosure controls and procedures were generally satisfactory."
        evidence=control_review_evidence({"source":"https://www.sec.gov/filing"},phrase)
        self.assertEqual(evidence[0]["context"],phrase)
        checks={k:checked("clear") for k in CHECKS}
        checks["internal_controls"]=dict(checked("unknown",evidence),manual_review=True)
        result=classify(checks,True)
        self.assertFalse(result["auto_full"])
        self.assertEqual(result["manual_review"],["internal_controls"])
        self.assertEqual(result["missing_critical"],[])
        self.assertFalse(control_review_evidence({},"No filing finding appeared."))

    def test_sbet_resolved_and_rvmd_conditional(self):
        sbet=("The substantial doubt about the Company's ability to continue as a going concern "
              "as previously disclosed was alleviated as of December 31, 2025.")
        rvmd=("Furthermore, if we have a material weakness in our internal controls over financial "
              "reporting, we may not detect errors on a timely basis. Further, failure to remedy any "
              "material weakness in our internal control over financial reporting could also restrict "
              "our future access to the capital markets.")
        self.assertEqual(going_evidence({},sbet),([],True))
        self.assertFalse(controls_evidence({},rvmd)[0])
        fresh="The latest operating losses raise substantial doubt about our ability to continue as a going concern."
        self.assertTrue(going_evidence({},sbet+" "+fresh)[0])
        earlier=("Opinion on the Consolidated Financial Statements We have audited the consolidated "
                 "balance sheet as of December 31, 2024. Explanatory Paragraph – Going Concern "
                 "The accompanying statements assume the company will continue. ")
        self.assertEqual(going_evidence({"period_end":"2025-12-31"},earlier+fresh+" "+sbet),([],True))
        # Identical language scoped to the actual current-period opinion stays flagged.
        self.assertTrue(going_evidence({"period_end":"2025-12-31"},
                                     earlier.replace("2024","2025")+fresh+" "+sbet)[0])
        self.assertEqual(going_evidence({},fresh.replace("raise","could raise")),([],False))

    def test_zs_grouped_channels_and_receivables_are_not_sales_by_customer(self):
        f=lambda n:f'<ix:nonFraction name="us-gaap:ConcentrationRiskPercentage1" contextRef="current" unitRef="p" scale="-2">{n}</ix:nonFraction>'
        for member in ("x:ChannelPartnersMember","x:DirectCustomersMember","us-gaap:AccountsReceivableMember"):
            doc=synthetic(f(84))
            doc.contexts["current"]["members"]=["x:OneChannelPartnerMember",member]
            self.assertFalse(filed_signals("0000000123",{"period_end":"2026-09-30"},doc)[0]["customer_concentration"])
        proof=synthetic(f(13))
        proof.contexts["current"]["members"]=["x:CustomerAMember","us-gaap:SalesRevenueNetMember"]
        self.assertTrue(filed_signals("0000000123",{"period_end":"2026-09-30"},proof)[0]["customer_concentration"])

    def test_asts_exact_accession_same_scope_satellite_loss(self):
        def f(n,v,extra=""):
            return f'<ix:nonFraction name="us-gaap:{n}" contextRef="parent" unitRef="usd" {extra}>{v}</ix:nonFraction>'
        doc=synthetic("Loss on Involuntary Conversion consists of the loss recognized for the asset write-off of the BB7 satellite, net of related insurance recoveries."
                      + f("LossContingencyLossInPeriod","125958")
                      + f("ProfitLoss","721288",'sign="-"')
                      + f("NetIncomeLoss","554301",'sign="-"'))
        doc.contexts["parent"]["identifier"]="1780312"
        rec={"period_end":"2026-09-30","accession":"0001193125-26-453759"}
        findings=filed_signals("0001780312",rec,doc)[0]["nonrecurring_items"]
        self.assertEqual([x["abs_item_to_abs_net_income_pct"] for x in findings],["17.46"])
        self.assertEqual(findings[0]["denominator_tag"],"profitloss")
        self.assertFalse(filed_signals("0001780312",dict(rec,accession="other"),doc)[0]["nonrecurring_items"])

    def test_exp_does_not_become_clear_without_annual_comparables(self):
        self.assertTrue(cycle_scope("3241","0000918646"))
        self.assertFalse(cycle_scope("3241","0000000123"))
        annual=SimpleNamespace(accession="exp",filed_on=date(2026,5,21),form="10-K")
        current=SimpleNamespace(period_start=date(2025,4,1),field="capital_expenditure",
                                currency="USD",value=Decimal(416742))
        self.assertIsNone(exact_capex_change({"facts":{}},annual,current))
        item={"form":"10-K","filed":"2026-05-21","accn":"exp","start":"2024-04-01",
              "end":"2025-03-31","val":195281}
        payload={"facts":{"us-gaap":{"PaymentsToAcquirePropertyPlantAndEquipment":{"units":{"USD":[item]}}}}}
        self.assertGreater(exact_capex_change(payload,annual,current),Decimal("1.13"))
        item["accn"]="unrelated"
        self.assertIsNone(exact_capex_change(payload,annual,current))
