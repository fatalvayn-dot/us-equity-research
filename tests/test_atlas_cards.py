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

    def test_business_is_document_bound_and_never_inferred_from_sector(self):
        from scripts.atlas_cards import business_signal
        annual = dict(self.row["filings"][0],form="10-K",items=[])
        doc=b"Item 1. Business We generate revenue from software subscriptions. Item 1A. Risk Factors"
        signal = business_signal(doc)
        row = dict(self.row, filings=[annual], businessProof=dict(signal, url=annual["url"]))
        card = company_card(row,"2026-12-16")
        self.assertIn("yazılım aboneliği",card["business"])
        self.assertNotIn("We generate",str(card))
        self.assertIsNone(business_signal(doc.split(b"Item 1A")[0]))
        self.assertIsNone(business_signal(b"Item 1. Business unknown Item 1A. Risk Factors "+doc[16:]))
        row["businessProof"]["url"]="https://example.org/"
        self.assertIn("İş modeli",company_card(row,"2026-12-16")["blindSpots"])

    def test_missing_evidence_and_ambiguous_dates(self):
        row=dict(self.row,focus="risk",filings=[],source=None,review="unknown")
        card=company_card(row,"2026-12-16")
        self.assertFalse(card["sourced"])
        self.assertIn("SEC risk incelemesi",card["blindSpots"])
        self.assertIn("Finansal kaynak",card["blindSpots"])
        self.assertIn("Haber",card["blindSpots"])
        self.assertFalse(card["aiResearch"])
        with self.assertRaises(ValueError):
            company_card(dict(row,filings=[dict(self.row["filings"][0], filed="2026-12-16")]),
                         "2026-12-16")

    def test_late_risk_cannot_change_decision(self):
        from scripts.atlas_pilot import analyze
        from unittest.mock import Mock
        reader=Mock()
        filing=dict(self.row["filings"][0],filed="2026-12-16",items=["1.03"])
        reader.review.return_value=([filing],filing,"confirmed")
        r=analyze("MSFT",self.row["cik"],None,{},{},"2026-12-16",reader,[],None)
        self.assertFalse(r["risk"])
        self.assertEqual(r["review"],"unknown")
        self.assertFalse(r["filings"])
