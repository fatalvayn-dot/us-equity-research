"""Small deterministic fixture; observed market data is exercised outside CI."""
import io
import json
import unittest
from datetime import date, datetime, timedelta
from zipfile import ZipFile
from pathlib import Path

from scripts import aapl_decision_loop_replay as replay


def bars(symbol, close, omit=None):
    first, end = (date.fromisoformat(x) for x in (replay.START, replay.END))
    dates = [first + timedelta(days=i) for i in range((end - first).days + 1)]
    dates = [x for x in dates if x.weekday() < 5 and x.isoformat() != omit]
    stamps = [int(datetime.combine(x, datetime.min.time(), replay.NY).timestamp()) for x in dates]
    return json.dumps({"chart": {"result": [{
        "meta": {"symbol": symbol, "currency": "USD", "dataGranularity": "1d"},
        "timestamp": stamps, "indicators": {"quote": [{"close": close[:len(stamps)]}]},
    }]}}).encode()


class DecisionLoopTest(unittest.TestCase):
    def setUp(self):
        self.aapl = bars("AAPL", [100 + i for i in range(22)] + [90] * 50)
        self.spy = bars("SPY", [100] * 75)

    def test_frozen_wrong_research_decision_is_not_an_order(self):
        report = replay.replay(self.aapl, self.spy)
        self.assertEqual(report["decision"]["view"], "ARASTIRMA_ADAYI")
        self.assertIs(report["decision"]["participation_verified"], False)
        self.assertIs(report["decision"]["investment_order"], False)
        self.assertIs(report["actual_prior_decision"], False)
        self.assertEqual(report["outcome"]["label"], "yanlis")
        self.assertIs(report["absolute_hit"], False)
        self.assertEqual(report["review"]["error_class"], "sans_belirsizlik")
        self.assertEqual(report["calibration"]["status"], "yetersiz_ornek")
        self.assertIsNone(report["calibration"]["hit_rate"])
        self.assertEqual(report["ledger_head"], report["review"]["hash"])

    def test_different_future_prices_leave_decision_identical(self):
        original = replay.replay(self.aapl, self.spy)
        alternative = replay.replay(bars("AAPL", [100 + i for i in range(22)] + [140] * 50), self.spy)
        self.assertEqual(original["forecast"], alternative["forecast"])
        self.assertEqual(original["decision"], alternative["decision"])
        self.assertEqual(alternative["outcome"]["label"], "dogru")

    def test_evidence_and_generated_replay_publish_only_derived_results(self):
        evidence = json.loads(Path("docs/evidence/aapl-decision-loop-replay-v1-2026-12-04.json").read_text())
        def check(value):
            if isinstance(value, dict):
                self.assertFalse(set(value) & {"close", "price", "benchmark_price", "target_price",
                                              "usd_per_eur_at_decision", "usd_per_eur_at_due"})
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
        for report in (evidence, replay.replay(self.aapl, self.spy)):
            check(report)
            self.assertEqual(report["publication_projection"], "derived-only-v1")
            self.assertIn("not a hash of the projected records", report["hash_scope"])
            self.assertIn("momentum_5", report["forecast"])
            self.assertIn("momentum_20", report["forecast"])
            for name in ("return_pct", "benchmark_return_pct", "excess_pct"):
                self.assertIn(name, report["outcome"])
            self.assertEqual(report["ledger_head"], report["review"]["hash"])

    def test_missing_shared_session_fails_closed(self):
        day = replay.replay(self.aapl, self.spy)["decision"]["due_at"][:10]
        with self.assertRaisesRegex(ValueError, "must share all sessions"):
            replay.replay(self.aapl, bars("SPY", [100] * 75, omit=day))

    def test_fx_reference_rates_for_the_exact_closes(self):
        base = replay.replay(self.aapl, self.spy)
        origin, due = (base["decision"][x][:10] for x in ("created_at", "due_at"))
        file = io.BytesIO()
        with ZipFile(file, "w") as archive:
            archive.writestr("eurofxref-hist.csv", f"Date,USD\n{due},1.25\n{origin},1.20\n")
        extra = replay.replay(self.aapl, self.spy, file.getvalue())
        self.assertEqual(extra["eur"]["benchmark_pct"], "-4.000")
        self.assertIn("sha256", extra["sources"]["ECB"])
        self.assertNotIn("usd_per_eur_at_decision", extra["eur"])
        self.assertNotIn("usd_per_eur_at_due", extra["eur"])


if __name__ == "__main__":
    unittest.main()
