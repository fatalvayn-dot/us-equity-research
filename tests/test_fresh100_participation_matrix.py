import tempfile
import unittest
from pathlib import Path

from equity_research.advice_ledger import _append
from scripts.build_fresh100_participation_matrix import build


class Fresh100ParticipationMatrixTests(unittest.TestCase):
    def test_100_issuer_rows_remain_unknown_without_verified_standard_or_sources(self):
        with tempfile.TemporaryDirectory() as root:
            ledger = Path(root) / "ledger.jsonl"
            for i in range(100):
                _append(ledger, dict(kind="research_snapshot", id=f"R{i:03d}",
                    symbol=f"T{i:03d}", issuer_id=f"{i + 1:010d}", source={
                        "run_id": 47063947786, "artifact_id": 15700838071,
                        "cohort_sha256": "da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34"}))
            out = Path(root) / "matrix.json"
            report = build(ledger, out, generated_at="2026-12-03T13:45:00+00:00")
            rows = report["companies"]
            self.assertEqual(len(rows), 100)
            self.assertEqual(len({r["symbol"] for r in rows}), 100)
            self.assertEqual(len({r["issuer_key"] for r in rows}), 100)
            self.assertEqual(report["counts"], {
                "kosullu_esik_gecisi": 0, "uygunsuz": 0, "bilinmiyor": 100})
            self.assertTrue(all(r["activity_screen"]["status"] == "bilinmiyor" for r in rows))
            self.assertTrue(all(r["financial_screen"]["status"] == "bilinmiyor" for r in rows))
            self.assertTrue(all(r["investment_approved"] is False for r in rows))
            self.assertEqual(report["reusable_evidence_inventory"][0]["cohort_match"],
                             "not_in_fresh100_run9")

    def test_duplicate_or_tampered_identity_ledger_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            ledger = Path(root) / "ledger.jsonl"
            for i in range(100):
                _append(ledger, dict(kind="research_snapshot", id=f"R{i:03d}",
                    symbol="DUP" if i in (0, 1) else f"T{i:03d}", issuer_id=f"{i + 1:010d}", source={
                        "run_id": 47063947786, "artifact_id": 15700838071,
                        "cohort_sha256": "da247df01fb924960fa8a78fe8fd7c7a7075bbdf8f56c37393d8ae416d9e1a34"}))
            with self.assertRaisesRegex(ValueError, "unique symbols"):
                build(ledger, Path(root) / "matrix.json", generated_at="2026-12-03T13:45:00+00:00")


if __name__ == "__main__":
    unittest.main()
