"""Use the real frozen roster but synthetic prices; never writes a production ref."""
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from equity_research.forward_benchmarks import validated_identity
from equity_research.forward_closing import read
from equity_research.forward_score_policy import FROZEN_V1, KNOWN_FLAG, VERSION, load, metadata
from equity_research.forward_universe import load as load_universe
from scripts.forward_closing import execute
from scripts.forward_score_input import load_score_input
from scripts.verify_forward_close_proof import verify

ROOT = Path(__file__).resolve().parents[1] / "data/analyst"
V1 = ROOT / "us-forward-scored-input.json"
SIDE = ROOT / "us-forward-v1-known-mapping-differences.json"
UNIVERSE = ROOT / "us-forward-universe-history.json"
NOW = datetime.fromisoformat("2026-12-07T23:00:00+00:00")


class ForwardScorePolicyTests(unittest.TestCase):
    def test_frozen_snapshot_labels_and_proof_with_actual_roster(self):
        scores = load_score_input(V1)["scores"]
        self.assertEqual(sha256(V1.read_bytes()).hexdigest(), FROZEN_V1)
        u = load_universe(UNIVERSE, FROZEN_V1, scores, at=NOW)
        policy = load(SIDE, None, manifest_sha=FROZEN_V1, roster=scores, now=NOW)
        x = json.loads(SIDE.read_bytes())
        flags = {r["symbol"] for r in x["records"] if r["v1_member"]}
        self.assertGreaterEqual(len(flags), 97)
        self.assertIn("DUK", {r["symbol"] for r in x["records"]})
        def fixture(_):
            # 1 observation sufficient for durable partial records, not to prove market coverage.
            return dict(generated_at_utc="2026-12-07T23:00:02Z", mode="live_attempt", decision_weight=0,
                        forecasts=[dict(symbol="SPY", asset_group="benchmark", as_of="2026-12-07",
                                        source="yahoo_chart_daily", direction="kararsiz", close=100,
                                        method="fixture", history_sha256="a"*64, investment_advice=False)])
        with TemporaryDirectory() as directory:
            journal = Path(directory) / "journal.jsonl"
            proof = execute(journal, NOW, "test", scores=scores, market=fixture, universe=u, score_policy=policy)
            self.assertEqual(proof["status"], "KISMİ")
            self.assertEqual(verify(journal, proof), 668)
            rows = [r for r in read(journal)[0] if r["kind"] == "score_snapshot"]
            self.assertEqual(len(rows), 666)
            self.assertEqual({r["symbol"] for r in rows if r[KNOWN_FLAG]}, flags)
            self.assertTrue(all(r[VERSION] == "v1" and r["kohort_uygun"] is False for r in rows))
            reasons = {validated_identity(r)[1] for r in rows}
            self.assertEqual(reasons, {KNOWN_FLAG, "score_release_transition_diagnostic_only"})
            with self.assertRaisesRegex(ValueError, "score input version"):
                verify(journal, {**proof, "v1_bilinen_eşleme_farkı_sayı":0})

    def test_rejects_sidecar_changed_issuer(self):
        roster = load_score_input(V1)["scores"]
        x = json.loads(SIDE.read_bytes())
        next(r for r in x["records"] if r["v1_member"])["symbol"] = "WRONG"
        with TemporaryDirectory() as directory:
            side = Path(directory) / "bad.json"
            side.write_text(json.dumps(x))
            with self.assertRaisesRegex(ValueError, "invalid known"):
                load(side, None, manifest_sha=FROZEN_V1, roster=roster, now=NOW)

    def test_v2_requires_after_acceptance_and_on_time_freeze(self):
        row = {"schema":"us-forward-score-release-v2", VERSION:"v2", "score_input_sha256":"a"*64,
               "first_cohort":"2027-01-04", "frozen_at":"2026-12-28T18:00:00+03:00",
               "v1_first_close_accepted_at":"2026-12-08T02:20:00+03:00",
               "acceptance_receipt_sha256":"b"*64, "version_note":"v2 known corrections"}
        now = datetime.fromisoformat("2027-01-04T23:00:00Z")
        with TemporaryDirectory() as directory:
            release = Path(directory) / "release.json"
            with self.assertRaisesRegex(ValueError, "no reviewed V2"):
                load(SIDE, release, manifest_sha="a"*64, roster=[], now=now)
            release.write_text(json.dumps(row))
            p = load(SIDE, release, manifest_sha="a"*64, roster=[], now=now)
            self.assertTrue(metadata(p, "0000320193", date(2027, 1, 3))["kohort_geçiş_kaydı"])
            self.assertFalse(metadata(p, "0000320193", date(2027, 1, 4))["kohort_geçiş_kaydı"])
            release.write_text(json.dumps({**row, "frozen_at":"2026-12-29T00:00:00+03:00"}))
            with self.assertRaisesRegex(ValueError, "freeze date"):
                load(SIDE, release, manifest_sha="a"*64, roster=[], now=now)
