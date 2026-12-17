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

    def test_three_books_no_hidden_leverage(self):
        rows = [dict(symbol=str(i), risk=False, fresh=True, coverage=90, score=65+i, rank=80,
                     technical={"trend": 70-i}, forecasts=[{"h": 21}]) for i in range(10)]
        rows[-1]["risk"] = True
        books = portfolios(rows)
        self.assertEqual(len(books), 3)
        self.assertEqual(books["Trend"], list("01234"))
        self.assertEqual(books["Temel"], list("87654"))
        self.assertNotIn("9", books["Karma"])

    def test_shadow_calibration_does_not_modify_old_forecast(self):
        data = [dict(start=i//5, center=4, h=21, actual=0) for i in range(50)]
        self.assertIsNone(challenger(data[:-1], 21))
        self.assertIsNone(challenger(data, 5))
        self.assertEqual(challenger(data, 21), -2)
        self.assertEqual(data[0]["center"], 4)

    def test_frozen_cutoff_and_evaluation(self):
        from scripts.atlas_pilot import analyze, freeze, settle, book_report
        from datetime import datetime, timezone
        now = datetime(2026, 12, 17, 4, tzinfo=timezone.utc)
        session = "2026-12-16"
        dates = [str(date.fromisoformat(session)-timedelta(days=i)) for i in range(539,-1,-1)]
        bars = {s:dict(zip(dates, market())) for s in ("MSFT", "SPY")}
        score = dict(score=89, session=session, coverage_pct=90, ranking_eligible=True)
        def scan():
            return analyze("MSFT", "0000789019", score, {}, bars, session, None, [], None)
        r = scan()
        self.assertEqual(len(r["forecasts"]), 4)
        self.assertNotEqual(r["action"], "AL")
        state = []
        from scripts.atlas_pilot import PILOT
        rows = [dict(r, symbol=s) for s in PILOT]
        freeze(state, rows, session, now, {})
        freeze(state, rows, session, now, {})
        self.assertEqual(len(state), 1)
        days = trading(session, 22)
        for series in bars.values():
            series.update(dict(zip(days, market(22))))
        self.assertEqual(scan(), r)
        settle(state, bars, days[-1])
        settle(state, bars, days[-1])
        self.assertEqual(sum(e['kind']=='result' for e in state), 2)
        verify(state)
        self.assertEqual(len(book_report(state)), 3)
        self.assertNotIn('"close"', json.dumps(state))

    def test_ai_is_advisory_and_allowlisted(self):
        from scripts.atlas_pilot import ai_focus
        r = dict(symbol="MSFT", sector="Yazılım", coverage=95, score=78, missing=[], risk=False,
                 trend=75, events=[], secret="sensitive", focus=None)
        def ask(role, data):
            self.assertNotIn("sensitive", str(data))
            return '{"MSFT":"cash"}'
        ai_focus([r], ask)
        self.assertIn("Nakit", r["focus"])
        r["focus"] = None
        ai_focus([r], lambda *_: '{"MSFT":"<script>"}')
        self.assertIsNone(r["focus"])

    def test_unknown_gap_and_invalid_series_do_not_create_synthetic_target(self):
        from scripts.atlas_pilot import analyze
        days = [str(date(2026,12,16)-timedelta(days=i)) for i in range(520,-1,-1)]
        series = dict(zip(days, market()))
        bars = {"SPY":series, "MSFT":dict(series)}
        del bars["MSFT"][days[-3]]
        r = analyze("MSFT", "0000789019", None, {}, bars, days[-1], None, [], None)
        self.assertIsNone(r["technical"])
        self.assertFalse(r["forecasts"])
        self.assertIsNone(r["rank"])

    def test_render_does_not_terminate_json_block(self):
        from scripts.atlas_pilot import render
        self.assertNotIn("</script><img", render({"text":"</script><img>"}))

    def test_corrupt_or_conflicting_inputs(self):
        from scripts.atlas_model import check
        for value in (True, -1, 0, float("inf")):
            with self.assertRaises(ValueError):
                check([value])
        with self.assertRaises(ValueError):
            estimate(market(), 0)

    def test_seed_must_match_initial_published_cohort(self):
        from scripts.atlas_restore import check_seed
        with self.assertRaises(ValueError):
            check_seed([])
        wrong = []
        seal(wrong, {"id": "2026-12-16"})
        with self.assertRaises(ValueError):
            check_seed(wrong)
