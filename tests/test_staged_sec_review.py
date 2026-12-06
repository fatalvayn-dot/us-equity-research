from datetime import datetime, timezone
import unittest

from equity_research.companyfacts import companyfacts_url
from equity_research.staged_sec_review import quarter_score, review_tags, UTILITY_TOTAL_CONCEPT
from equity_research.transport import Response
from scripts.audit_staged_sec_reader import latest_quarter


CIK="0000000001"
ACC="0000000001-26-000001"
OLD="0000000001-26-000002"
END="2026-09-30"
START="2026-07-01"
AT=datetime(2026,12,6,tzinfo=timezone.utc)


def line(val, start=START, accession=ACC, form="10-Q"):
    row=dict(val=val, filed="2026-10-25", end=END, accn=accession, form=form)
    if start is not None:
        row["start"]=start
    return row


def score(**data):
    response=Response(companyfacts_url(CIK),b'{}',AT)
    payload={"facts":{"us-gaap":{k:{"units":{"USD":v}} for k,v in data.items()}}}
    return quarter_score(CIK,"TEST",response,payload,ACC,END)


class StagedQuarterTests(unittest.TestCase):
    def test_positive_quarter_is_list_only_even_with_two_components(self):
        out=score(
            RevenueFromContractWithCustomerExcludingAssessedTax=[line(100),line(999,start="2026-01-01")],
            OperatingIncomeLoss=[line(20),line(200,accession=OLD)],
            Assets=[line(1000,None)], Liabilities=[line(300,None)],
            AssetsCurrent=[line(600,None)], LiabilitiesCurrent=[line(100,None)])
        self.assertEqual(out["observed_component_count"],2)
        self.assertEqual(out["evidence"]["revenue"]["value"],100)
        self.assertEqual(out["evidence"]["operating_income"]["value"],20)
        self.assertEqual(out["duration_days"],92)
        self.assertEqual(out["confidence"],"very_low")
        self.assertFalse(out["annualized"])
        self.assertFalse(out["ranking_eligible"])
        self.assertFalse(out["decision_eligible"])

    def test_ytd_only_does_not_infer_quarter(self):
        out=score(OperatingIncomeLoss=[line(100,start="2026-01-01")])
        self.assertEqual(out["reason"],"no_same_accession_three_month_usd_xbrl_context")
        self.assertEqual(out["score_type"],"unscored")

    def test_net_sales_remain_a_labeled_total_fallback_only(self):
        out=score(SalesRevenueNet=[line(100)],OperatingIncomeLoss=[line(20)])
        self.assertEqual(out["evidence"]["revenue_total"]["accounting_definition"],"us-gaap:SalesRevenueNet")
        self.assertNotIn("revenue",out["evidence"])
        self.assertEqual(out["observed_components"],["profitability"])

    def test_utility_total_is_consolidated_and_issuer_scoped(self):
        self.assertEqual(review_tags("revenue_total","0001326160")[0],UTILITY_TOTAL_CONCEPT)
        self.assertEqual(review_tags("revenue_total","0000072903")[0],UTILITY_TOTAL_CONCEPT)
        self.assertNotIn(UTILITY_TOTAL_CONCEPT,review_tags("revenue_total",CIK))
        self.assertNotIn("ElectricUtilityRevenue",review_tags("revenue_total","0001326160"))

    def test_ambiguous_canonical_not_replaced(self):
        out=score(Revenues=[line(100),line(120)], SalesRevenueNet=[line(100)],
                  OperatingIncomeLoss=[line(20)])
        self.assertNotIn("revenue_total",out["evidence"])
        self.assertEqual(out["score_type"],"unscored")

    def test_latest_filing_binds_issuer_ignores_future_filing(self):
        incoming={"cik":"0000000001","filings":{"recent":{
            "form":["10-Q","10-Q"],"reportDate":["2026-11-30",END],
            "filingDate":["2026-12-08","2026-11-01"],"accessionNumber":[OLD,ACC],
            "primaryDocument":["later.htm","our.htm"],"isXBRL":[1,1]}}}
        proof=latest_quarter(incoming,CIK,AT)
        self.assertEqual(proof["accessionNumber"],ACC)
        self.assertTrue(proof["official_filing"].endswith("/our.htm"))
        with self.assertRaises(ValueError):
            latest_quarter(incoming,"0000000002",AT)


if __name__ == "__main__":
    unittest.main()
