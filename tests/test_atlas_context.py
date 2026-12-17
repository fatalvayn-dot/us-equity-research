from unittest import TestCase
from scripts.atlas_context import market, annotate
from scripts.atlas_acceptance import publication_guard


class ContextTests(TestCase):
    def setUp(self):
        self.news = dict(kind="news", topic="supply", scope="MSFT",
                         url="https://www.reuters.com/technology/sample-story/",
                         published="2026-12-16T14:00:00-05:00", seen="2026-12-16T19:01:00Z")
        self.macro = dict(self.news, kind="macro", scope="US", topic="policy",
                          url="https://www.federalreserve.gov/newsevents/pressreleases/example.htm")
        self.rows = [dict(symbol=s, sector="Yazılım", filings=[], rank=55, action="BEKLE")
                     for s in ("MSFT","IBM")]

    def test_time_scope_and_duplicates(self):
        annotate(self.rows, "2026-12-16", [self.news, self.macro, self.news])
        first, second = [r["context"] for r in self.rows]
        self.assertEqual((len(first["signals"]),len(second["signals"])), (2,1))
        self.assertEqual(first["newsStatus"],"Kayıt var")
        self.assertEqual(second["newsStatus"],"Eşleşme yok")
        self.assertEqual(self.rows[0]["rank"],55)
        publication_guard(self.rows)

    def test_future_seen_stale_and_unsafe_urls(self):
        rejected = [dict(self.news, seen="2026-12-16T21:01:00Z"),
                    dict(self.news, published="2026-12-16T19:00:00"),
                    dict(self.news, published="2026-10-16T19:00:00Z"),
                    dict(self.news, url="https://www.reuters.com@other.invalid/story"),
                    dict(self.news, url="https://www.reuters.com/article?data=secret"),
                    dict(self.news, extra="bad")]
        meta = annotate(self.rows, "2026-12-16", rejected)
        self.assertEqual(meta["rejected"],6)
        self.assertFalse(self.rows[0]["context"]["signals"])
        self.assertEqual(meta["late"],1)
        self.assertEqual(meta["stale"],1)

    def test_missing_source_is_distinct(self):
        annotate(self.rows, "2026-12-16", None)
        self.assertEqual(self.rows[0]["context"]["macroStatus"],"Kaynak bağlı değil")

    def test_market_safety_and_early_close(self):
        self.assertEqual(market("US","USD","2026-12-24")["cutoff"],"2026-12-24T18:00:00+00:00")
        for region, currency, session in [("BIST","TRY","2026-12-16"),("EU","EUR","2026-12-16"),
                ("US","EUR","2026-12-16"),("US","USD","2026-12-25"),("US","USD","2028-01-03")]:
            with self.assertRaises(ValueError):
                market(region,currency,session)

    def test_market_contract_and_fail_before_source_access(self):
        from scripts.atlas_context import capabilities
        from scripts.atlas_pilot import run
        from unittest.mock import patch
        from pathlib import Path
        from datetime import date
        adapters = capabilities()
        self.assertEqual([a["region"] for a in adapters if a["supported"]],["US"])
        self.assertEqual({a["region"] for a in adapters},{"US","BIST","EU"})
        self.assertTrue(all(not a["fx"] for a in adapters))
        publication_guard(adapters)
        for profile in adapters:
            if not profile["supported"]:
                self.assertIsNone(profile["calendar"])
                self.assertTrue(profile["blockers"])
                with patch("scripts.atlas_pilot.sources") as sources, \
                        patch("scripts.atlas_pilot.completed_session",return_value=(date(2026,12,16),)), \
                        self.assertRaisesRegex(ValueError,"USD"):
                    run(Path("."),Path("."),region=profile["region"],currency=profile["currency"])
                sources.assert_not_called()
        self.assertEqual(market("US","USD","2026-12-16")["calendar"],"NYSE")
