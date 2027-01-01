"""Dated, derived-only Atlas screening. No network or live writes."""
from datetime import datetime, timezone
from unittest.mock import patch
import unittest

from scripts import atlas_research as a
from scripts import rotating_preliminary_v3 as r
from scripts import score_ledger as ledger

NOW = datetime(2026, 12, 30, 4, tzinfo=timezone.utc)
SESSION = "2026-12-29"


def example(cik, symbol, **changes):
    row = dict(symbol=symbol, issuer_id=cik, score=0, component_count=3, coverage_pct=55,
               session=SESSION, model=r.PRELIMINARY_MODEL_VERSION, confidence="Orta",
               run_started_at="2026-12-30T03:15:00Z", run_id=1, hash="a"*64,
               ranking_eligible=True, very_low=False, decision_eligible=False,
               reasons=["financial_review_pending", "valuation_missing", "risk_missing"],
               input_map_version="sec-annual-input-map-v1",input_map_receipts=[])
    return {**row, **changes}


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.members = r.frozen_members(NOW)
        cls.cik = next(c for c,s in cls.members.items() if s=="MSFT")
        cls.peer = next(c for c,s in cls.members.items() if s=="AMD")

    def setUp(self):
        self.data = {self.cik:example(self.cik,"MSFT"), self.peer:example(self.peer,"AMD")}

    def build(self, **kwargs):
        return a.build(self.data, self.members, NOW, **kwargs)

    def test_observer_does_not_infer_zero_screening_from_score_ledger(self):
        view = self.build()
        report = a.render(view, full=True, screening_attached=False)
        self.assertIn("Katılım sonuçları bu rapora aktarılmadı", report)
        self.assertNotIn("incelenmedi", report)
        self.assertIn("| veri aktarılmadı |", report)
        self.assertIn("incelenmedi", a.render(view, full=True))
        self.assertEqual(view["rows"]["MSFT"]["participation"], "incelenmedi")

    def test_cohorts_overlap_without_double_counting_and_zero_is_observed(self):
        view=self.build()
        self.assertEqual([x["size"] for x in view["cohorts"]], [25,100,666])
        self.assertEqual(len(view["rows"]),666)
        self.assertEqual([x["scored"] for x in view["cohorts"]],[2,2,2])
        row=view["rows"]["MSFT"]
        self.assertEqual(row["score"],0)
        self.assertIsNone(row["deep_score"])
        self.assertEqual(row["decision"],"BEKLE")
        self.assertIn("valuation_missing",row["blockers"])
        self.assertIsNone(view["rows"]["IBM"]["score"])

    def test_earlier_future_and_identity_are_separate(self):
        for fields, state in (({"session":"2026-12-28"},"prior"),
                              ({"symbol":"AMD"},"conflict"),
                              ({"run_started_at":"2026-12-31T03:00:00Z"},"conflict"),
                              ({"session":"2026-12-30"},"conflict"),
                              ({"session":"2026-12-25"},"conflict"),
                              ({"score":float("nan")},"conflict")):
            with self.subTest(fields=fields):
                self.data[self.cik]={**example(self.cik,"MSFT"), **fields}
                view=self.build()
                self.assertEqual(view["rows"]["MSFT"]["state"],state)
                self.assertEqual(view["cohorts"][0]["current"],1)
                if state=="conflict":self.assertIsNone(view["rows"]["MSFT"]["score"])

    def test_latest_no_score_does_not_revive_old_value(self):
        row=example(self.cik,"MSFT",score=None,coverage_pct=0,component_count=0,
                    reasons=["sec_unavailable"],confidence="Düşük",ranking_eligible=False)
        old=example(self.cik,"MSFT",run_started_at="2026-12-28T03:00:00Z",session="2026-12-24")
        self.data=a.latest([{"rows":[old,row]}])
        out=self.build()["rows"]["MSFT"]
        self.assertIsNone(out["score"])
        self.assertIn("sec_unavailable",out["blockers"])

    def test_sector_basis_and_screen_are_not_default_confirmations(self):
        self.data[self.cik]["reasons"].append("annual_missing_capital_expenditure")
        row=self.build()["rows"]["MSFT"]
        self.assertIn("capital_expenditure",row["sector_gaps"])
        self.assertEqual(row["participation"],"incelenmedi")
        with patch.object(a,"registry",return_value={self.cik:{}}):
            view=self.build()
            row=view["rows"]["MSFT"]
            self.assertIsNone(row["score"])
            self.assertEqual(row["decision"],"KAPSAM DIŞI")
            self.assertEqual(view["cohorts"][-1]["scored"],1)

    def test_manifest_or_one_bad_screen_does_not_stop_other_work(self):
        with patch.object(a,"manifest",side_effect=ValueError("payload")):
            view=self.build(screening=[{"issuer_id":self.peer, "symbol":"AMD","raw":"payload"}])
        self.assertEqual([x["size"] for x in view["cohorts"]],[25,666])
        self.assertEqual(view["rows"]["AMD"]["participation"],"teyitsiz")
        self.assertIn("manifest_100",view["issues"])
        self.assertNotIn("payload",a.render(view))

    def test_isolated_row_does_not_publish_untrusted_fields(self):
        self.data[self.cik].update(price="not-for-output", reasons=["untrusted_message"])
        view=self.build()
        self.assertEqual(view["rows"]["MSFT"]["state"],"conflict")
        self.assertEqual(view["rows"]["AMD"]["state"],"current")
        out=a.render(view, full=True)
        self.assertNotIn("not-for-output",out)
        self.assertNotIn("untrusted_message",out)
        self.assertIn("2026-12-29",out)
        self.assertIn("AMD",out)

    def test_only_derived_reports_and_no_retroactive_approval(self):
        self.data[self.cik].update(component_count=6,score=100,coverage_pct=100,reasons=["scored"])
        out=self.build()["rows"]["MSFT"]
        self.assertEqual(out["decision"],"BEKLE")
        self.assertIsNone(out["deep_score"])
        self.assertNotIn("AL",set(row["decision"] for row in self.build()["rows"].values()))

    def test_corrupt_core_ledger_rejected(self):
        with self.assertRaises(ValueError):
            ledger.verify([{"rows":list(self.data.values())}],self.members)

    def test_optional_section_cannot_abort_daily_publication(self):
        from scripts.daily_research_r import atlas_section
        with patch.object(a,"build",side_effect=RuntimeError("provider payload")):
            section=atlas_section(self.data,self.members,NOW,[])
        self.assertIn("üretilemedi",section)
        self.assertNotIn("payload",section)
        self.assertIn("25 şirketlik pilot",atlas_section(self.data,self.members,NOW,[]))

    def test_bad_journal_does_not_change_scores(self):
        view=self.build(events=[{}])
        self.assertIn("journal",view["issues"])
        self.assertIsNone(view["outcomes"])
        self.assertEqual(view["cohorts"][0]["scored"],2)

    def test_conflicting_screen_never_releases_a_known_exclusion(self):
        item=dict(issuer_id=self.cik,symbol="MSFT",reference_session=SESSION,
                  sic=None,status="UYGUNSUZ")
        with patch.object(a.estimated_shariah,"validate_row"):
            view=self.build(screening=[item,{**item,"status":"BELİRSİZ"}])
        self.assertEqual(view["rows"]["MSFT"]["state"],"excluded")

    def test_verified_routes_distinguish_models_exclusions_and_overrides(self):
        from scripts.atlas_routing import routes
        x=routes(self.members,NOW)
        self.assertEqual(len(x),666)
        self.assertEqual(sum(bool(k["family"]) for k in x.values()),374)
        self.assertEqual(x["MSFT"]["family"],"prepackaged_software_v1")
        self.assertTrue(x["SBET"]["hold"])
        self.assertIsNone(x["META"]["family"])
        self.assertEqual(x["META"]["industry"],"İletişim")
        self.assertEqual(sum(v["override"] for v in x.values()),9)

    def test_cannot_borrow_a_different_issuers_code_or_use_later_review(self):
        from scripts.atlas_routing import routes
        wrong=dict(self.members)
        wrong[self.cik]="AAA"
        with self.assertRaises(ValueError):
            routes(wrong,NOW)
        with self.assertRaises(ValueError):
            routes(self.members,datetime(2026,12,5,tzinfo=timezone.utc))

    def test_policy_hold_is_not_an_investment_or_a_false_participation_label(self):
        symbol="SBET"
        cik=next(c for c,s in self.members.items() if s==symbol)
        self.data[cik]=example(cik,symbol,score=99)
        view=self.build()
        self.assertEqual(view["rows"][symbol]["decision"],"KAPSAM DIŞI")
        self.assertIsNone(view["rows"][symbol]["score"])
        self.assertEqual(view["rows"][symbol]["participation"],"incelenmedi")
        self.assertEqual(view["cohorts"][-1]["sector"],395)

    def test_unavailable_classifications_keep_the_pilot_but_block_model_selection(self):
        with patch.object(a,"routes",side_effect=ValueError("bad archive")):
            v=self.build()
        self.assertEqual(v["cohorts"][-1]["sector"],100)
        self.assertIn("classifications",v["issues"])
        self.assertIsNone(v["rows"]["MSFT"]["family"])
        self.assertEqual(v["rows"]["MSFT"]["score"],0)

    def test_activity_hold_does_not_erase_ledger_or_count_as_a_recommendation(self):
        cik=next(c for c,s in self.members.items() if s=="STZ")
        self.data[cik]=example(cik,"STZ",score=99)
        view=self.build()
        self.assertEqual(view["rows"]["STZ"]["policy_hold"],"alcohol_activity")
        self.assertIsNone(view["rows"]["STZ"]["score"])
        self.assertEqual(view["cohorts"][-1]["recorded"],3)
        self.assertEqual(view["cohorts"][-1]["scored"],2)
        self.assertEqual(self.data[cik]["score"],99)
