import json
import math
import unittest
from datetime import date, timedelta

from scripts.atlas_model import (research, estimate, evaluate, trading, indicators,
                                 seal, verify, portfolios, challenger)


def market(n=540):
    return [100 * math.exp(.001 * i + .01 * math.sin(i / 4)) for i in range(n)]


class AtlasTests(unittest.TestCase):
    def test_participation_is_only_a_warning(self):
        args = dict(score=92, coverage=95, trend=90, fresh=True, confirmed=True, risk=False,
                    sector="Yazılım")
        good = research(**args, participation="uygun")
        bad = research(**args, participation="uygunsuz")
        self.assertEqual(good["action"], "AL")
        self.assertEqual(bad.pop("warning"), "Katılıma uygun değil")
        good.pop("warning")
        self.assertEqual(good, bad)
        for key, value in (("confirmed", False), ("fresh", False), ("risk", True),
                           ("coverage", 40), ("trend", None)):
            self.assertNotEqual(research(**{**args, key: value})["action"], "AL")

    def test_missing_is_not_zero(self):
        r = research(None, 0, 70, True, False, False, "Diğer")
        self.assertIsNone(r["rank"])
        self.assertEqual(r["action"], "BEKLE")
        self.assertEqual(research(74, 50, None, True, False, False, "Sanayi")["rank"], 74)

    def test_technical_and_forecast(self):
        y = market()
        ind = indicators(y, market())
        self.assertEqual(ind["relative"], 0)
        self.assertTrue(0 <= ind["rsi"] <= 100)
        for h in (5, 21, 63, 126):
            e = estimate(y, h)
            self.assertLessEqual(e["low"], e["target"])
            self.assertLessEqual(e["target"], e["high"])
            self.assertGreater(e["n"], 0)
        self.assertIsNone(estimate([1]*25, 21))
        self.assertIsNone(estimate([1]*510, 5)["target"])
        with self.assertRaises(ValueError):
            indicators([1]*400 + [float("nan")], market(401))

    def test_first_hit_separate_from_terminal_direction(self):
        days = trading("2026-12-23", 6)
        self.assertEqual(days[:2], ["2026-12-24", "2026-12-28"])
        assert len(days) == 6
        bars = dict(zip(days, [10, 11, 10, 9, 8, 9]))
        spy = dict.fromkeys(days, 100)
        p = {"h": 5, "target": 5, "direction": "Yukarı", "start": days[0]}
        r = evaluate(p, bars, spy)
        self.assertEqual(r["touch"], 1)
        self.assertFalse(r["correct"])
        self.assertLess(r["net"], -10)
        del bars[days[3]]
        self.assertIsNone(evaluate(p, bars, spy))

    def test_immutable(self):
        state = []
        seal(state, {"id": "day1"})
        seal(state, {"id": "day1"})
        self.assertEqual(len(state), 1)
        with self.assertRaises(ValueError):
            seal(state, {"id": "day1", "other": 1})
        state[0]["id"] = "tampered"
        with self.assertRaises(ValueError):
            verify(state)
