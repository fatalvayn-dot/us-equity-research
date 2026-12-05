import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from equity_research.forward_closing import write_events
from scripts.verify_forward_close_proof import verify


class ForwardCloseProofTests(unittest.TestCase):
    def proof(self, path, *, dry=False, snapshot=True, weight=0):
        meta = {"run_id":"1-1","session":"2026-12-07","published_at_utc":"2026-12-07T23:00:05Z"}
        rows = [dict(meta, kind="shadow_prediction", direction="kararsiz", decision_weight=weight,
                     investment_order=False)]
        if snapshot:
            rows.append(dict(meta, kind="score_snapshot", symbol="AAPL", investment_order=False))
        rows.append(dict(meta, kind="closing_run"))
        sealed = write_events(path, [], b"", rows)
        return dict(meta, status="BAŞARILI", mode="dry_run" if dry else "live",
                    undecided_count=1, new_shadow_count=1, shadow_hashes=[sealed[0]["hash"]],
                    score_snapshot_count=int(snapshot), snapshot_hashes=[sealed[1]["hash"]] if snapshot else [],
                    decision_count=0, journal_head=sealed[-1]["hash"])

    def test_both_required_and_abstention_is_valid(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal)
            self.assertEqual(verify(journal, proof), 3)
            with self.assertRaisesRegex(ValueError, "prefix changed"):
                verify(journal, proof, append_prefix=b"wrong")

    def test_rejects_missing_snapshot(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal, snapshot=False)
            with self.assertRaisesRegex(ValueError, "score_snapshot"):
                verify(journal, proof)

    def test_dry_and_live_lane_are_not_interchangeable(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal, dry=True)
            with self.assertRaisesRegex(ValueError, "lane"):
                verify(journal, proof)
            self.assertEqual(verify(journal, proof, dry_run=True), 3)

    def test_rejects_nonzero_weight(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal, weight=1)
            with self.assertRaisesRegex(ValueError, "zero"):
                verify(journal, proof)


if __name__ == "__main__":
    unittest.main()
