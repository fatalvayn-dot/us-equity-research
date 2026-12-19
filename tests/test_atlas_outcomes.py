from copy import deepcopy
import unittest

from scripts.atlas_model import trading, seal
from scripts.atlas_pilot import settle
from scripts.atlas_outcomes import reconcile, scorecard


class Outcomes(unittest.TestCase):
    def setUp(self):
        self.days = trading("2026-12-16",6)
        self.state = []
        p = dict(symbol="A",h=5,target=5,center=5,alternative=3,start=self.days[0],
                 end=self.days[-1],direction="Yukarı")
        seal(self.state,dict(id="2026-12-16",kind="day",start=self.days[0],predictions=[p],books={}))
        self.bars = {"A":dict(zip(self.days,[1,1.1,1,1,1,.99])), "SPY":dict.fromkeys(self.days,1)}

    def test_realization_only_after_maturity(self):
        settle(self.state,self.bars,self.days[-2])
        self.assertEqual(reconcile(self.state,self.days[-2]), (1,0,[]))
        self.assertEqual(reconcile(self.state,self.days[-1]), (1,1,[]))
        settle(self.state,self.bars,self.days[-1])
        count,late,results = reconcile(self.state,self.days[-1])
        self.assertEqual((count,late),(0,0))
        summary = scorecard(results)[0]
        self.assertEqual(summary["hit"],1)
        self.assertEqual(summary["right"],0)
        self.assertEqual(summary["deltaMean"],-2)
        with self.assertRaises(ValueError):
            reconcile(self.state,self.days[-2])

    def test_invalid_labels_never_enter_training(self):
        settle(self.state,self.bars,self.days[-1])
        for change in [dict(origin="other"),dict(symbol="B"),dict(target=4),dict(correct=True),
                       dict(delta_error=2),dict(touch=6),dict(net=1)]:
            bad = deepcopy(self.state)
            bad[-1].update(change)
            with self.assertRaises(ValueError):
                reconcile(bad,self.days[-1])
        with self.assertRaises(ValueError):
            reconcile(self.state+[self.state[-1]],self.days[-1])

    def test_abstention_not_a_miss_and_all_history_counts(self):
        sample = dict(h=5, correct=None, start="2026-12-17", end="2026-12-24", touch=None,
                      actual=1, center=0, delta_error=None, benchmark=0)
        summary = scorecard([sample]*301)[0]
        self.assertEqual(summary["samples"],301)
        self.assertEqual(summary["calls"],0)
        self.assertEqual(summary["cohorts"],1)
        self.assertIsNone(summary["deltaMean"])
