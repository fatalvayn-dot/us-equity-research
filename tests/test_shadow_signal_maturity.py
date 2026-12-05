from datetime import datetime
import unittest
from equity_research.shadow_signal_maturity import evaluate_adjusted_shadow


class ShadowTiming(unittest.TestCase):
    def setUp(self):
        self.sessions = [{"date": s, "close_at": s + "T21:00:00+00:00"}
                         for s in ["2026-11-20", "2026-11-23", "2026-11-24", "2026-11-25"]]
        self.bars = [dict(date=s["date"], close=100 + i, adjustment="splits_and_dividends",
                          source_url="https://example.com/series", source_sha256="a" * 64, currency="USD")
                     for i, s in enumerate(self.sessions)]

    def test_late_observation_does_not_enter_on_old_close(self):
        v = evaluate_adjusted_shadow("2026-11-21T09:00:00+00:00", self.sessions, self.bars, horizon=1)
        self.assertEqual(v["entry"]["date"], "2026-11-23")
        self.assertEqual(v["exit"]["date"], "2026-11-24")
        self.assertEqual(v["decision_weight"], 0)

    def test_only_strictly_post_publication_closes_are_eligible(self):
        # 16:00 in New York is 21:00 UTC. Equality is not an executable entry.
        cases = [
            ("2026-11-23T15:59:59-05:00", "2026-11-23", "2026-11-24"),
            ("2026-11-23T16:00:00-05:00", "2026-11-24", "2026-11-25"),
            ("2026-11-23T16:00:01-05:00", "2026-11-24", "2026-11-25"),
        ]
        for published, entry, exit_day in cases:
            with self.subTest(publication=published):
                result = evaluate_adjusted_shadow(published, self.sessions, self.bars, horizon=1)
                self.assertEqual(result["status"], "evaluated_shadow_only")
                self.assertEqual((result["entry"]["date"], result["exit"]["date"]), (entry, exit_day))
                self.assertGreater(datetime.fromisoformat(result["entry_close_at"]),
                                   datetime.fromisoformat(published))
                self.assertEqual(result["decision_weight"], 0)

    def test_missing_next_session_is_not_replaced_by_later_bar(self):
        v = evaluate_adjusted_shadow("2026-11-21T09:00:00+00:00", self.sessions,
                                     [self.bars[0], *self.bars[2:]], horizon=1)
        self.assertEqual(v["status"], "adjusted_price_evidence_pending")

    def test_unadjusted_or_changed_sources_do_not_mature(self):
        self.bars[1]["adjustment"] = "raw"
        self.assertEqual(evaluate_adjusted_shadow("2026-11-21T09:00:00+00:00", self.sessions, self.bars, 1)["status"],
                         "adjusted_price_evidence_pending")
        self.bars[1]["adjustment"] = "splits_and_dividends"
        self.bars[2]["source_sha256"] = "b" * 64
        self.assertEqual(evaluate_adjusted_shadow("2026-11-21T09:00:00+00:00", self.sessions, self.bars, 1)["status"],
                         "incompatible_adjusted_price_vintages")
