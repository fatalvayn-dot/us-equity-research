import unittest
from scripts.atlas_lab import rehearse
from scripts.atlas_pilot import PILOT


class Rehearsal(unittest.TestCase):
    def test_two_sessions_and_scale(self):
        original = dict(PILOT)
        result = rehearse(100)
        self.assertEqual(result["companies"],100)
        self.assertEqual(result["forecasts"],400)
        self.assertEqual(result["pending"],800)
        self.assertEqual(result["blocked"],396)
        self.assertEqual(result["sectorProfiles"],7)
        self.assertEqual(result["completed"],800)
        self.assertEqual(result["forbidden"],0)
        self.assertEqual(PILOT,original)

    def test_25_and_96_retry(self):
        report = rehearse(25)
        self.assertEqual(report["blocked"],96)
        self.assertEqual(report["pending"],200)
        self.assertEqual(report["forecasts"],100)
        self.assertEqual(report["query"],1)

    def test_non_experiment_rejected(self):
        with self.assertRaises(ValueError):
            rehearse(666)
