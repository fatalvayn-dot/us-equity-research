import unittest
from scripts.atlas_cards import company_card
from scripts.daily_research_r import url_for


class Cards(unittest.TestCase):
    def setUp(self):
        cik = "0000000001"
        acc = "0000000001-26-000001"
        filing = dict(accession=acc, url=url_for(cik,acc,"filing.htm"),
                      form="8-K", items=["1.01"], filed="2026-12-14")
        self.row = dict(symbol="MSFT", cik=cik, sector="Yazılım", filings=[filing], fresh=True,
                        source=123, scoreDay="2026-12-14", score=70, coverage=80, risk=False,
                        trendText="Aşağı", focus=None, technical={"trend":80}, missing=[])

    def test_document_and_conflict(self):
        card = company_card(self.row, "2026-12-16")
        self.assertTrue(card["sourced"])
        self.assertIn("sözleşme", card["eventNote"])
        self.assertIn("ayrış", card["counterpoint"])
        self.assertNotEqual(card["question"], company_card(dict(self.row,sector="Enerji"),
                                                          "2026-12-16")["question"])

    def test_label_alone_is_not_analysis(self):
        card = company_card(dict(self.row, filings=[], focus="risk"), "2026-12-16")
        self.assertFalse(card["sourced"])
        self.assertFalse(company_card(dict(self.row, source=None), "2026-12-16")["sourced"])

    def test_identity_cutoff_and_staleness(self):
        for change in [dict(filed="2026-12-17"), dict(url="https://example.com/")]:
            filing = dict(self.row["filings"][0], **change)
            with self.assertRaises(ValueError):
                company_card(dict(self.row, filings=[filing]), "2026-12-16")
        self.assertFalse(company_card(dict(self.row, fresh=False), "2026-12-16")["sourced"])
