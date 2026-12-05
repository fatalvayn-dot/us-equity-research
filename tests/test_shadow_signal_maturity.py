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
