import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from equity_research.forward_closing import write_events
from scripts.verify_forward_close_proof import verify


class ForwardCloseProofTests(unittest.TestCase):
    def proof(self, path, *, dry=False, snapshot=True, weight=0, targets=("SPY",), observed=None):
        meta = {"run_id":"1-1","session":"2026-12-07","published_at_utc":"2026-12-07T23:00:05Z"}
        observed = targets if observed is None else observed
        rows = [dict(meta, kind="shadow_prediction", symbol=s, source="yahoo_chart_daily", direction="kararsiz", decision_weight=weight,
                     investment_order=False) for s in observed]
        if snapshot:
            rows.append(dict(meta, kind="score_snapshot", symbol="AAPL", investment_order=False))
        rows.append(dict(meta, kind="closing_run"))
        sealed = write_events(path, [], b"", rows)
        return dict(meta, status="BAŞARILI" if len(observed) * 10 >= len(targets) * 9 else "KISMİ",
                    mode="dry_run" if dry else "live",
                    undecided_count=len(observed), new_shadow_count=len(observed),
                    shadow_hashes=[row["hash"] for row in sealed[:len(observed)]],
                    observed_shadow_count=len(observed), target_shadow_count=len(targets),
                    shadow_universe_symbols=list(targets), shadow_coverage_pct=100 * len(observed) / len(targets),
                    score_snapshot_count=int(snapshot),
                    snapshot_hashes=[sealed[len(observed)]["hash"]] if snapshot else [],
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

    def test_below_ninety_is_persistable_but_cannot_claim_full_success(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal, targets=("SPY","AAPL"), observed=("SPY",))
            self.assertEqual(proof["status"], "KISMİ")
            self.assertEqual(verify(journal, proof), 3)
            with self.assertRaisesRegex(ValueError, "threshold"):
                verify(journal, {**proof,"status":"BAŞARILI"})

    def test_exact_ninety_is_not_partial_and_counts_are_independently_checked(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            targets = ("SPY", *tuple(f"T{i}" for i in range(9)))
            proof = self.proof(journal, targets=targets, observed=targets[:9])
            self.assertEqual(proof["status"], "BAŞARILI")
            self.assertEqual(verify(journal, proof), 11)
            with self.assertRaisesRegex(ValueError, "counts"):
                verify(journal, {**proof, "observed_shadow_count": 10})

    def test_live_provider_telemetry_matches_sealed_shadow_source(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal)
            counts = {"yahoo_chart_daily": {"429": 1, "403": 0}, "stooq_daily": {"429": 0, "403": 0}}
            proof.update(market_source_by_symbol={"SPY": "yahoo_chart_daily"}, market_provider_http_counts=counts)
            self.assertEqual(verify(journal, proof), 3)
            with self.assertRaisesRegex(ValueError, "source map"):
                verify(journal, {**proof, "market_source_by_symbol": {"SPY": "stooq_daily"}})
            with self.assertRaisesRegex(ValueError, "not sealed"):
                verify(journal, proof, require_market_telemetry=True)
            counts["stooq_daily"]["403"] = True
            with self.assertRaisesRegex(ValueError, "HTTP telemetry"):
                verify(journal, proof)

    def test_rejects_nonzero_weight(self):
        with TemporaryDirectory() as work:
            journal = Path(work) / "journal.jsonl"
            proof = self.proof(journal, weight=1)
            with self.assertRaisesRegex(ValueError, "zero"):
                verify(journal, proof)


if __name__ == "__main__":
    unittest.main()
