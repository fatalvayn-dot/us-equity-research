"""Closing fixture uses exact research MU proof; never writes the real journal."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from equity_research.forward_closing import read
from equity_research.forward_cycle_overlay import load
from equity_research.forward_score_policy import FROZEN_V1
from equity_research.forward_universe import load as load_universe
from scripts.forward_closing import execute
from scripts.forward_score_input import load_score_input
from scripts.verify_forward_close_proof import verify

ROOT = Path(__file__).resolve().parents[1] / "data/analyst"
NOW = datetime.fromisoformat("2026-12-07T23:00:00+00:00")


class CycleOverlayTests(unittest.TestCase):
    def test_frozen_mu_keeps_frozen_score_but_both_research_pairs_are_sealed(self):
        scores = load_score_input(ROOT / "us-forward-scored-input.json")["scores"]
        mu = next(r for r in scores if r["symbol"] == "MU")
        universe = load_universe(ROOT / "us-forward-universe-history.json", FROZEN_V1, scores, at=NOW)
        path = ROOT / "us-forward-cycle-v1-diagnostics.json"
        overlay = load(path, manifest_sha=FROZEN_V1, roster=scores, now=NOW)
        self.assertEqual(load(path, manifest_sha="b"*64, roster=scores, now=NOW), {})
        with TemporaryDirectory() as d:
            journal = Path(d) / "test.jsonl"
            out = execute(journal, NOW, "offline", scores=scores, universe=universe,
                          cycle_overlay=overlay, market=lambda _: {
                              "mode":"live_attempt", "generated_at_utc":"2026-12-07T23:00:02Z",
                              "decision_weight":0, "forecasts":[{"symbol":"SPY", "asset_group":"benchmark",
                              "as_of":"2026-12-07", "source":"yahoo_chart_daily", "direction":"kararsiz",
                              "close":100, "history_sha256":"a"*64, "investment_advice":False, "method":"fixture"}]})
            self.assertEqual(out["status"], "KISMİ")
            self.assertEqual(verify(journal,out), 668)
            with self.assertRaisesRegex(ValueError, "cyclical diagnostics"):
                verify(journal,{**out,"döngüsel_v1_araştırma_varyantı_sayı":0})
            actual = next(r for r in read(journal)[0] if r["kind"] == "score_snapshot" and r["symbol"] == "MU")
            debug = actual["döngüsel_v1_araştırma_varyantı"]
            self.assertEqual(actual["score"], mu["score"])
            self.assertEqual(debug["score_variants"]["reported"]["score"], "87")
            self.assertEqual(debug["score_variants"]["normalized"]["score"], "77")
            self.assertFalse(debug["decision_eligible"])
            self.assertFalse(debug["forward_success_eligible"])
            self.assertIsNone(actual["score_variants"]["normalized"])
