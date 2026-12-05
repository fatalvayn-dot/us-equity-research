"""Offline acceptance of the same closing entry point used by GitHub Actions."""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from equity_research.forward_closing import close_for, read, append_correction, PENDING_PRICE_RULE
from scripts.forward_closing import collect, execute, fetch_market_observation
from scripts.forward_score_input import load_scores

NOW = datetime.fromisoformat("2026-12-07T23:00:00+00:00")
SEEN = "2026-12-07T23:00:02+00:00"


def sample(direction="yukari", session="2026-12-07"):
    return {"generated_at_utc": SEEN, "mode": "live_attempt", "decision_weight": 0,
            "forecasts": [{"symbol": "AAPL", "asset_group": "ABD_HISSE", "as_of": session,
                           "source": "yahoo_chart_daily", "direction": direction, "close": 100,
                           "method": "momentum", "history_sha256": "a"*64, "investment_advice": False}]}


def score(**changes):
    row = {"symbol": "AAPL", "issuer_id": "0000320193", "model_version": "test",
           "score_type": "full", "score": 90, "coverage_pct": 100, "confidence": "high",
           "risk_flags": [], "score_source": "fixture:score", "ranking_eligible": True,
           "decision_eligible": True}
    return dict(row, **changes)


def decision(**changes):
    row = {"decision_eligible": True, "confidence": "high", "score_type": "full", "horizon_sessions": 21,
           "symbol": "AAPL", "decision_label": "BEKLE", "decision_category": "wait", "score": 90,
           "price_session": "2026-12-07", "record_price": 100, "price_source": "test-provenance",
           "target_price": 110, "reason": "test-valid-research-reason", "signal_layers": [],
           "coverage_pct": 100, "risk_flags": [], "model_version": "test"}
    return dict(row, **changes)


class ForwardClosingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "forward.jsonl"

    def run_with(self, report=None, **kwargs):
        kwargs.setdefault("scores", [score()])
        return execute(self.path, NOW, "acceptance", market=lambda _: report or sample(), **kwargs)

    def test_first_close_writes_shadow_decision_and_run_proof(self):
        result = self.run_with(decisions=[decision()])
        self.assertEqual(result["status"], "BAŞARILI")
        self.assertEqual(result["new_shadow_count"], 1)
        rows, _ = read(self.path)
        self.assertEqual([r["kind"] for r in rows], ["shadow_prediction", "score_snapshot", "decision", "closing_run"])
        self.assertEqual(result["shadow_hashes"], [rows[0]["hash"]])
        self.assertEqual(result["journal_head"], rows[-1]["hash"])
        self.assertEqual(rows[0]["entry_rule"], PENDING_PRICE_RULE)
        self.assertEqual(rows[0]["entry_price_status"], "pending")
        self.assertNotIn("entry_price", rows[0])
        self.assertEqual(rows[0]["decision_weight"], 0)
        self.assertEqual(result["snapshot_hashes"], [rows[1]["hash"]])
        self.assertEqual(rows[1]["horizons_sessions"], [21, 63, 126])
        self.assertIsNone(rows[1]["target_price"])
        self.assertTrue(rows[2]["research_hypothesis"])
        self.assertFalse(rows[1]["investment_order"])

    def test_zero_shadows_or_missing_scores_fail_without_create(self):
        for sample_row in (dict(sample(), forecasts=[]), sample(session="2026-12-04")):
            with self.subTest(sample_row=sample_row):
                result = self.run_with(sample_row)
                self.assertEqual(result["status"], "BAŞARISIZ")
                self.assertEqual(result["new_shadow_count"], 0)
                self.assertFalse(self.path.exists())
        self.assertEqual(self.run_with(scores=[])["status"], "BAŞARISIZ")
        self.assertFalse(self.path.exists())

    def test_fixture_and_nonzero_decision_weight_cannot_count(self):
        for wrong in (dict(sample(), mode="historical_fixture"), dict(sample(), decision_weight=1)):
            self.assertEqual(self.run_with(wrong)["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    def test_earliest_time_holiday_and_early_close(self):
        def no_market(_):
            self.fail("premature/closed session must not request public data")
        for stamp in ("2026-12-07T22:59:59+00:00", "2026-12-25T23:00:00+00:00"):
            self.assertEqual(execute(self.path, stamp, "test", market=no_market)["status"], "ATLANDI")
        self.assertEqual(close_for(date(2026, 12, 24)), datetime(2026, 12, 24, 18, tzinfo=timezone.utc))

    def test_publication_at_close_before_close_or_before_run_cannot_count(self):
        for stamp in ("2026-12-07T21:00:00+00:00", "2026-12-07T20:59:59+00:00",
                      "2026-12-07T22:59:59+00:00"):
            report = dict(sample(), generated_at_utc=stamp)
            self.assertEqual(self.run_with(report)["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    def test_dedup_does_not_fetch_same_session_or_append(self):
        first = self.run_with()
        before = self.path.read_bytes()
        result = execute(self.path, NOW, "repeat", market=lambda _: self.fail("duplicate fetched data"))
        self.assertEqual(result["status"], "DEGISIKLIK_YOK")
        self.assertEqual(result["data_sha256"], first["data_sha256"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_decision_rejects_very_low_confidence_unverified_buy_and_bad_horizon(self):
        for row in (decision(confidence="very_low"), decision(decision_eligible=False),
                    decision(horizon_sessions=30), decision(decision_label="AL", decision_category="buy")):
            self.assertEqual(self.run_with(decisions=[row])["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    def test_append_correction_preserves_previous_bytes_and_detects_tampering(self):
        self.run_with(decisions=[decision()])
        before = self.path.read_bytes()
        original = read(self.path)[0][2]
        correction = append_correction(self.path, original["hash"], decision(target_price=120),
                          recorded_at="2026-12-08T14:00:00+00:00", reason="public input corrected")
        self.assertTrue(self.path.read_bytes().startswith(before))
        self.assertEqual(correction["replacement"]["target_price"], "120")
        self.path.write_bytes(self.path.read_bytes().replace(b'"target_price":"110"', b'"target_price":"109"'))
        with self.assertRaises(ValueError):
            read(self.path)

    def test_abstention_and_spy_are_observations_and_very_low_snapshot_for_every_company(self):
        report = sample("kararsiz")
        report["forecasts"].append(dict(report["forecasts"][0], symbol="SPY", asset_group="benchmark"))
        listed = score(symbol="MSFT", issuer_id="0000789019", score_type="preliminary",
                       confidence="very_low", decision_eligible=False, ranking_eligible=False)
        proof = self.run_with(report, scores=[score(), listed])
        self.assertEqual(proof["status"], "BAŞARILI")
        self.assertEqual(proof["undecided_count"], 2)
        self.assertEqual(proof["new_shadow_count"], 2)
        self.assertEqual(proof["score_snapshot_count"], 2)
        self.assertEqual(proof["shadow_universe_symbols"], ["AAPL", "MSFT", "SPY"])
        self.assertEqual(proof["missing_shadow_symbols"], ["MSFT"])
        self.assertTrue(proof["decision_input_missing"])
        events, _ = read(self.path)
        flags = next(e for e in events if e.get("symbol") == "MSFT")
        self.assertFalse(flags["decision_eligible"])
        self.assertFalse(flags["ranking_eligible"])
        self.assertEqual(flags["entry_rule"], PENDING_PRICE_RULE)
        self.assertTrue(any(e.get("benchmark") for e in events))

    def test_explicit_offline_bypass_does_not_open_live_launch_gate(self):
        earlier = datetime.fromisoformat("2026-12-04T23:00:00+00:00")
        fixture = dict(sample(session="2026-12-04"), mode="dry_run",
                       generated_at_utc="2026-12-04T23:00:02+00:00")
        live = execute(self.path, earlier, "prerelease", scores=[score()],
                       market=lambda _: self.fail("live source called before launch"))
        self.assertEqual(live["status"], "ATLANDI")
        self.assertFalse(self.path.exists())
        dry = execute(self.path, earlier, "isolated-dry", scores=[score()],
                      market=lambda _: fixture, dry_run=True)
        self.assertEqual(dry["mode"], "dry_run")
        self.assertEqual(dry["status"], "BAŞARILI")
        self.assertEqual(dry["score_snapshot_count"], 1)

    def test_approved_review_requires_matched_existing_score(self):
        good = {"review_complete": True, "approved": True, "review_source": "fixture",
                "decisions": [decision()]}
        result = self.run_with(manual_reviews=[good])
        self.assertEqual(result["decision_count"], 1)
        self.assertEqual(result["approved_review_decisions"], [decision()])
        self.assertFalse(result["decision_input_missing"])

    def test_default_archives_project_560_scores_without_new_fundamental_claim(self):
        roster = load_scores()
        self.assertEqual(len(roster), 560)
        self.assertEqual(sum(r["confidence"] == "very_low" for r in roster), 95)
        self.assertEqual(sum(r["score_type"] == "full" for r in roster), 8)
        self.assertEqual(len({r["issuer_id"] for r in roster}), 560)
        self.assertNotIn("SPY", [r["symbol"] for r in roster])

    def test_production_adapter_retries_without_fetching_valid_symbol_again(self):
        attempts = []
        def fetch(symbol, session):
            attempts.append(symbol)
            if symbol == "AAPL" and attempts.count("AAPL") == 1:
                raise ValueError("missing")
            return {"symbol": symbol, "as_of": session}
        delays = []
        result = collect(NOW, ["AAPL", "SPY"], retry_delays=(1, 5, 15), sleep_fn=delays.append,
                         clock=lambda: datetime.fromisoformat(SEEN), fetch=fetch, max_workers=1, pace_seconds=0)
        self.assertEqual(delays, [1])
        self.assertEqual(attempts, ["SPY", "AAPL", "AAPL"])
        self.assertEqual(result["pending_symbols"], {})
        self.assertEqual(len(result["forecasts"]), 2)


if __name__ == "__main__":
    unittest.main()
