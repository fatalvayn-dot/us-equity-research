import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from scripts.investment_decision_log import append_event, canonical, verify_log

THESIS = {"event": "thesis", "decision_id": "20261112-MSFT-01",
          "as_of": "2026-11-12T18:00:00+00:00",
          "due_at": "2027-02-12T18:00:00+00:00",
          "action": "BEKLE", "market": "ABD", "symbol": "MSFT",
          "rationale": "Alım için yeterli net risk getiri üstünlüğü bulunmadı.",
          "invalidation": "Yeni bilanço beklentileri değiştirirse tekrar değerlendir.",
          "participation_status": "unknown"}
OUTCOME = {"event": "outcome", "decision_id": "20261112-MSFT-01",
           "as_of": "2027-02-12T18:00:00+00:00",
           "result": "inconclusive",
           "evidence_url": "https://www.sec.gov/edgar/search/",
           "analysis": "Mevcut kanıtlar belirli bir tahmin doğruluğu ispatlamıyor."}


class JournalTests(unittest.TestCase):
    def test_immutable_event_chain_and_private_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "decisions.json"
            first = append_event(path, THESIS)
            second = append_event(path, OUTCOME)
            records = json.loads(path.read_text())
            self.assertEqual(verify_log(records), second["sha256"])
            self.assertEqual(first["index"], 0)
            records[0]["rationale"] = "Ardından değiştirilmiş."
            with self.assertRaises(ValueError):
                verify_log(records)

    def test_no_unverified_buy(self):
        with tempfile.TemporaryDirectory() as root:
            bad = dict(THESIS, action="AL")
            with self.assertRaises(ValueError):
                append_event(Path(root) / "log.json", bad)

    def test_no_result_without_prior_thesis_and_no_duplicate(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "log.json"
            with self.assertRaises(ValueError):
                append_event(path, OUTCOME)
            append_event(path, THESIS)
            with self.assertRaises(ValueError):
                append_event(path, THESIS)


    def test_outcome_timestamp_and_horizon(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "log.json"
            append_event(path, THESIS)
            original = path.read_bytes()
            for timestamp, pattern in (
                ("2026-11-12T17:59:00+00:00", "must follow decision"),
                ("2027-02-12T20:59:00+03:00", "horizon has not been reached"),
            ):
                with self.subTest(timestamp=timestamp), self.assertRaisesRegex(ValueError, pattern):
                    append_event(path, dict(OUTCOME, as_of=timestamp))
                self.assertEqual(path.read_bytes(), original)
            append_event(path, dict(OUTCOME, as_of="2027-02-12T21:00:00+03:00"))
            with self.assertRaisesRegex(ValueError, "outcome already recorded"):
                append_event(path, dict(OUTCOME, as_of="2027-02-13T18:00:00+00:00"))

    def test_new_thesis_requires_a_future_aware_horizon(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "log.json"
            for deadline in (None, "2027-02-12T18:00:00", THESIS["as_of"]):
                with self.subTest(deadline=deadline), self.assertRaisesRegex(ValueError, "review date"):
                    append_event(path, dict(THESIS, due_at=deadline))
            self.assertFalse(path.exists())

    def test_legacy_thesis_readable_but_cannot_gain_retroactive_horizon(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "log.json"
            old = {k: v for k, v in THESIS.items() if k != "due_at"}
            old.update(index=0, previous_sha256="0" * 64)
            old["sha256"] = hashlib.sha256(canonical(old).encode()).hexdigest()
            path.write_text(json.dumps([old]))
            self.assertEqual(verify_log([old]), old["sha256"])
            with self.assertRaisesRegex(ValueError, "no predetermined review horizon"):
                append_event(path, OUTCOME)

    def test_valid_hash_does_not_make_early_outcome_valid(self):
        with tempfile.TemporaryDirectory() as root:
            first = append_event(Path(root) / "log.json", THESIS)
            early = dict(OUTCOME, as_of="2026-11-13T18:00:00+00:00",
                         index=1, previous_sha256=first["sha256"])
            early["sha256"] = hashlib.sha256(canonical(early).encode()).hexdigest()
            with self.assertRaisesRegex(ValueError, "horizon has not been reached"):
                verify_log([first, early])


if __name__ == "__main__":
    unittest.main()
