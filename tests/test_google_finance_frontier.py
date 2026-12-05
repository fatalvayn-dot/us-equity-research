import unittest

from scripts.google_finance_frontier import QuotePage, _holding_reason


class GoogleFinanceFrontierTests(unittest.TestCase):
    def test_scope_ignores_index_query_external_and_non_anchor_text(self):
        page = QuotePage(b"""<title>Acme (ACM) - Google Finance</title>
            <a href="./quote/ALGN:NASDAQ">allowed</a>
            <a href="/finance/quote/ACM:NYSE">allowed</a>
            <a href="./quote/.INX:INDEXSP">index</a>
            <a href="./quote/ABC:NYSE?thing=wrong">suffix</a>
            <a href="https://elsewhere.example/finance/quote/NO:NYSE">external</a>
            <span>./quote/TEXT:NASDAQ</span>""")
        self.assertEqual(page.quotes, {("ALGN", "NASDAQ"), ("ACM", "NYSE")})
        self.assertIn("(ACM)", page.title)

    def test_disqualifications_do_not_become_active(self):
        base = dict(cik="0000000001", tickers=["ACT"], exchanges=["NYSE"], entityType="operating")
        for sic, expected in [
            ("6021", "bank_or_insurance_policy"), ("6411", "bank_or_insurance_policy"),
            ("6770", "blank_check_company"), ("6798", "investment_vehicle_or_activity_review"),
            ("2084", "alcohol_activity_confirmed_by_specific_sec_sic"), ("2099", None),
            ("6211", None), ("6324", None), ("2082", None), ("", None),
        ]:
            with self.subTest(sic=sic):
                self.assertEqual(_holding_reason(dict(base, sic=sic), "0000000001", "ACT", "NYSE"), expected)
        self.assertEqual(_holding_reason(dict(base, sic="2099"), "0000000001", "OTHER", "NYSE"),
                         "sec_submission_identity_mismatch")


if __name__ == "__main__":
    unittest.main()
