from decimal import Decimal
import unittest

from equity_research.forward_benchmarks import compare, draw_benchmark, frozen_calendar, report
from equity_research.forward_closing import PENDING_PRICE_RULE
from datetime import date

PUBLISHED = "2026-12-07T21:00:00+00:00"
CUTOFF = "2027-01-08T23:00:00+00:00"
SYMBOLS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]


def snapshots():
    rows = []
    for i, symbol in enumerate(SYMBOLS):
        rows.append(dict(kind="score_snapshot", symbol=symbol, score=i * 10, hash=symbol,
                         session="2026-12-07", horizons_sessions=[21, 63, 126],
                         confidence="very_low" if symbol == "FFF" else "medium",
                         published_at_utc=PUBLISHED, entry_rule=PENDING_PRICE_RULE))
    return rows


def evidence():
    sessions = frozen_calendar(date(2026, 12, 7), date(2027, 1, 8))
    rows = {}
    for i, symbol in enumerate(SYMBOLS + ["SPY"]):
        rows[symbol] = []
        for s, when in enumerate(sessions):
            # First row same as the publication time. It must not become entry.
            close = 10 if not s else 100 if s == 1 else 100 + (i * 2 if symbol != "SPY" else 1)
            rows[symbol].append(dict(date=when["date"], close=close, high=close, low=close,
                                     raw_close=close, adjustment="splits_and_dividends", currency="USD",
                                     source_url="https://sample.example/" + symbol,
                                     source_sha256=("a" * 64)))
    return {"symbols": rows, "source_verification": "reviewed_adjusted_bundle"}


class ForwardBenchmarkTests(unittest.TestCase):
    def test_strict_entry_and_frozen_quintiles(self):
        result = report(snapshots(), CUTOFF, evidence())
        self.assertEqual(result["evaluated_count"], 6)
        self.assertEqual(result["fully_compared"], 6)
        x = next(x for x in result["results"] if x["symbol"] == "CCC" and x["horizon_sessions"] == 21)
        self.assertTrue(x["entry_close_at"].startswith("2026-12-08"))
        self.assertEqual(Decimal(x["gross_return"]), Decimal(".04"))
        self.assertEqual(Decimal(x["net_return"]), Decimal(".038"))
        self.assertEqual(Decimal(x["excess_vs_spy"]), Decimal(".028"))
        q = result["score_quintiles"][0]
        self.assertEqual(Decimal(q["top_minus_bottom_net_return"]), Decimal(".08"))
        self.assertEqual(sum(x["population"] for x in q["quintiles"]), 5)

    def test_no_adjusted_fixture_cannot_be_mature_proof(self):
        r1 = report(snapshots(), "2026-12-08T23:00:00+00:00")
        self.assertEqual(r1["status"], "nothing_matured_yet")
        r2 = report(snapshots(), CUTOFF)
        self.assertEqual(r2["status"], "market_evidence_missing")
        self.assertEqual(r2["due_count"], 6)
        self.assertEqual(r2["fully_compared"], 0)
        self.assertEqual(r2["evaluated_count"], 0)

    def test_no_survivor_only_random_benchmark(self):
        data = evidence()
        del data["symbols"]["AAA"]
        result = report(snapshots(), CUTOFF, data)
        self.assertEqual(result["evaluated_count"], 5)
        self.assertEqual(result["fully_compared"], 0)
        self.assertIsNone(result["score_quintiles"][0]["top_minus_bottom_net_return"])

    def test_equal_size_random_reproducible_and_joint_rule(self):
        x = list(map(Decimal, ("0.01", "0.03", "-0.01", "0.10")))
        self.assertEqual(draw_benchmark(x, 2), draw_benchmark(x, 2))
        self.assertFalse(compare(Decimal(".02"), Decimal(".01"), Decimal(".03"))["success"])
        self.assertFalse(compare(Decimal(".0205"), Decimal(".0200"), Decimal(".0200"))["success"])
        self.assertTrue(compare(Decimal(".04"), Decimal(".01"), Decimal(".03"))["success"])

    def test_decision_target_only_after_executable_entry(self):
        d = dict(snapshots()[2], kind="decision", target_price="103", record_price="10",
                 price_session="2026-12-07", horizon_sessions=21, hash="decision")
        data = evidence()
        data["symbols"]["CCC"][0]["high"] = 700  # pre-entry touch is ignored
        result = report(snapshots() + [d], CUTOFF, data)
        prediction = next(x for x in result["results"] if x["kind"] == "decision")
        self.assertEqual(prediction["target"]["status"], "touched")
        self.assertEqual(prediction["target"]["first_verified_touch"], "2026-12-09")
        self.assertEqual(result["decision_portfolios"][0]["decision_size"], 1)
        d["target_price"] = "250"
        prediction = next(x for x in report(snapshots() + [d], CUTOFF, data)["results"] if x["kind"] == "decision")
        self.assertEqual(prediction["target"]["status"], "not_touched")


if __name__ == "__main__":
    unittest.main()
