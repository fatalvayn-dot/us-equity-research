import unittest

from scripts.atlas_model import trading, seal, verify
from scripts.atlas_pilot import book_report, settle


class Paper(unittest.TestCase):
    def setUp(self):
        dates = trading("2026-12-16",22)
        self.dates = dates
        self.state = []
        p = dict(symbol="S", h=21, start=dates[0], end=dates[-1], target=5,
                 center=5, direction="Yukarı", alternative=None)
        seal(self.state, dict(id="2026-12-16", kind="day", start=dates[0], exit=dates[-1],
                              predictions=[p], books={"Temel":["S"],"Trend":[],"Karma":["S"]}))
        self.series = {s:dict.fromkeys(dates,1) for s in ("SPY","S")}

    def test_entry_then_exit_no_double_charge(self):
        self.assertEqual(book_report(self.state)[0]["phase"],"Planlandı")
        settle(self.state, self.series, self.dates[0])
        self.assertEqual(book_report(self.state)[0]["phase"],"Açık")
        self.assertIsNone(book_report(self.state)[0]["net"])
        self.series["S"][self.dates[-1]]=1.1
        settle(self.state, self.series, self.dates[-1])
        head = self.state[-1]["hash"]
        settle(self.state, self.series, self.dates[-1])
        verify(self.state)
        self.assertEqual(head,self.state[-1]["hash"])
        closed, cash, _ = book_report(self.state)
        self.assertEqual(closed["phase"],"Kapandı")
        self.assertEqual(closed["net"],1.96)
        self.assertEqual(closed["cashPct"],80)
        self.assertEqual(closed["excess"],1.96)
        self.assertEqual(cash["net"],0)

    def test_missing_close_cannot_be_shifted(self):
        del self.series["S"][self.dates[0]]
        settle(self.state,self.series,self.dates[-1])
        self.assertIsNone(book_report(self.state)[0]["net"])
        self.assertNotEqual(book_report(self.state)[0]["phase"],"Kapandı")
