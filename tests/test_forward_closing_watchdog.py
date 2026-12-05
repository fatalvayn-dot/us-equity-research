import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from equity_research.forward_closing import write_events
from scripts.forward_closing_watchdog import inspect


class ClosingWatchdogTests(unittest.TestCase):
    def test_before_first_or_before_0600_does_not_flag(self):
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-08T05:59:00+03:00"))["status"], "not_due")
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-07T06:00:00+03:00"))["status"], "not_due")

    def test_expected_session_resolves_yesterday_new_york_date(self):
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-08T06:00:00+03:00")),
                         {"status": "missing_expected_run", "session": "2026-12-07"})

    def test_holiday_and_early_close_distinct(self):
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-26T06:00:00+03:00"))["status"],
                         "no_us_session")
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-25T06:00:00+03:00"))["status"],
                         "missing_expected_run")

    def test_durable_valid_closing_row_exists(self):
        with tempfile.TemporaryDirectory() as work:
            ledger = Path(work) / "journal.jsonl"
            write_events(ledger, [], b"", [{"kind":"closing_run","session":"2026-12-07",
                "run_id":"fixture","published_at_utc":"2026-12-07T23:01:00+00:00"}])
            when = datetime.fromisoformat("2026-12-08T06:00:00+03:00")
            self.assertEqual(inspect(ledger, when)["status"], "recorded")
            ledger.write_text(ledger.read_text().replace("fixture", "tampered"))
            self.assertEqual(inspect(ledger, when)["status"], "invalid_ledger")


if __name__ == "__main__":
    unittest.main()
