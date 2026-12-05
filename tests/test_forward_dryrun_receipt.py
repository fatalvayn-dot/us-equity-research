from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest

from equity_research.forward_closing import write_events
from scripts.forward_dryrun_receipt import create, find_valid


class DryReceiptTests(unittest.TestCase):
    def setup_run(self, root):
        run_dir = root / "runs" / "123-1"
        run_dir.mkdir(parents=True)
        event = {"run_id":"123-1","published_at_utc":"2026-12-04T23:00:01Z","session":"2026-12-04"}
        rows = write_events(run_dir / "journal.jsonl", [], b"", [
            dict(event, kind="shadow_prediction", symbol="SPY", direction="kararsiz", decision_weight=0),
            dict(event, kind="score_snapshot", symbol="AAPL"),
            dict(event, kind="closing_run"),
        ])
        proof = dict(event, mode="dry_run", status="KISMİ", target_shadow_count=2,
            observed_shadow_count=1, shadow_universe_symbols=["SPY","AAPL"], shadow_coverage_pct=50,
            new_shadow_count=1, shadow_hashes=[rows[0]["hash"]], score_snapshot_count=1,
            snapshot_hashes=[rows[1]["hash"]], journal_head=rows[-1]["hash"], undecided_count=1, decision_count=0)
        (run_dir / "proof.json").write_text(json.dumps(proof))
        return run_dir

    def test_only_valid_in_window_chain_suppresses_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); run = self.setup_run(root)
            self.assertIsNone(find_valid(root))
            args = {"dry_commit":"a"*40,"live_before":"","live_after":""}
            receipt_path = run / "verification.json"
            receipt_path.write_text(json.dumps(create(run, observed_at=datetime.fromisoformat("2026-12-05T12:20+03:00"), **args)))
            self.assertIsNone(find_valid(root))
            receipt = create(run, observed_at=datetime.fromisoformat("2026-12-06T12:20+03:00"), **args)
            receipt_path.write_text(json.dumps(receipt))
            self.assertEqual(find_valid(root), receipt)
            (run / "proof.json").write_text((run / "proof.json").read_text() + "\n")
            self.assertIsNone(find_valid(root))

    def test_live_ref_change_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.setup_run(Path(tmp))
            with self.assertRaisesRegex(ValueError, "live ref changed"):
                create(run, observed_at=datetime.fromisoformat("2026-12-06T12:20+03:00"),
                       dry_commit="a"*40, live_before="", live_after="b"*40)


if __name__ == "__main__":
    unittest.main()
