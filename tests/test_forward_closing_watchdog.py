import json
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from equity_research.forward_closing import write_events
from scripts.forward_closing_watchdog import check_live_no_write, exempt_session, inspect
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
SESSION = "2026-12-07"


class ClosingWatchdogTests(unittest.TestCase):
    def status(self, journal, timestamp):
        return inspect(journal, datetime.fromisoformat(timestamp))["status"]

    def seed(self, ledger, *, missing_children=False, mode="closing_run", status="BAŞARILI", actual=SESSION):
        common = {"session":actual, "run_id":"fixture", "published_at_utc":actual+"T23:01:00+00:00"}
        rows = [] if missing_children else [
            dict(common, kind="score_snapshot", symbol="AAPL"),
            dict(common, kind="shadow_prediction", symbol="AAPL")]
        rows.append(dict(common, kind="closing_run", event_type=mode,
                         status=status, target_shadow_count=2, observed_shadow_count=1,
                         shadow_universe_symbols=["AAPL","SPY"]))
        write_events(ledger, [], b"", rows)

    def test_before_first_or_before_0700_does_not_flag(self):
        for t in ("2026-12-08T06:59:59+03:00","2026-12-07T07:00:00+03:00"):
            self.assertEqual(self.status(Path("absent"),t),"not_due")

    def test_normal_session_fails_at_deadline(self):
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-08T07:00:00+03:00")),
                         {"status": "window_open", "session": SESSION})
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-08T13:29:59+00:00")),
                         {"status": "window_open", "session": SESSION})
        self.assertEqual(inspect(Path("absent"), datetime.fromisoformat("2026-12-08T13:30:00+00:00")),
                         {"status": "missing_expected_run", "session": SESSION})

    def test_holiday_weekend_and_early_close_are_exempt(self):
        for d in ("2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27"):
            self.assertTrue(exempt_session(date.fromisoformat(d)))
        with tempfile.TemporaryDirectory() as work:
            ledger = Path(work) / "journal.jsonl"
            self.seed(ledger, actual="2026-12-23")
            for t in ("2026-12-26T07:00:00+03:00","2026-12-27T07:00:00+03:00","2026-12-25T07:00:00+03:00"):
                result = inspect(ledger, datetime.fromisoformat(t))
                self.assertEqual(result, {"status": "recorded", "session": "2026-12-23"})

    def test_hash_valid_record_and_partial_are_durable(self):
        for state in ("BAŞARILI","KISMİ"):
            with tempfile.TemporaryDirectory() as work:
                ledger = Path(work) / "journal.jsonl"
                self.seed(ledger,status=state)
                self.assertEqual(self.status(ledger,"2026-12-08T07:00:00+03:00"),"recorded")
                ledger.write_text(ledger.read_text().replace("fixture", "tampered"))
                self.assertEqual(self.status(ledger,"2026-12-08T13:30:00+00:00"),"invalid_ledger")

    def test_bare_marker_or_wrong_session_not_durable(self):
        with tempfile.TemporaryDirectory() as work:
            ledger = Path(work) / "journal.jsonl"
            self.seed(ledger,missing_children=True)
            self.assertEqual(self.status(ledger,"2026-12-08T13:30:00+00:00"),"invalid_ledger")
            other = Path(work) / "other.jsonl"
            self.seed(other,actual="2026-12-04")
            self.assertEqual(self.status(other,"2026-12-08T13:30:00+00:00"),"missing_expected_run")

    def test_synthetic_shape_cannot_validate_live(self):
        with tempfile.TemporaryDirectory() as work:
            ledger = Path(work) / "journal.jsonl"
            self.seed(ledger,mode="dry_run")
            self.assertEqual(self.status(ledger,"2026-12-08T13:30:00+00:00"),"missing_expected_run")

    def test_skip_is_not_green_on_regular_session(self):
        proof={"status":"ATLANDI","reason":"normal_seans_kapanisi_yok"}
        self.assertFalse(check_live_no_write(proof,Path("absent"),datetime.fromisoformat("2026-12-07T23:07:00+00:00")))
        for t in ("2026-12-24T23:07:00+00:00","2026-12-25T23:07:00+00:00","2026-12-26T23:07:00+00:00"):
            self.assertTrue(check_live_no_write(proof,Path("absent"),datetime.fromisoformat(t)))

    def test_no_change_requires_sealed_same_session(self):
        now=datetime.fromisoformat("2026-12-07T23:30:00+00:00")
        proof={"status":"DEGISIKLIK_YOK","session":SESSION}
        with tempfile.TemporaryDirectory() as work:
            ledger=Path(work)/"journal.jsonl"
            self.assertFalse(check_live_no_write(proof,ledger,now))
            self.seed(ledger)
            self.assertTrue(check_live_no_write(proof,ledger,now))
            self.assertFalse(check_live_no_write({"status":"DEGISIKLIK_YOK"},ledger,now))
            self.assertFalse(check_live_no_write({**proof,"session":"2026-12-04"},ledger,now))

    def test_watchdog_checks_previous_expired_session_even_if_newer_window_open(self):
        now = datetime.fromisoformat("2026-12-09T07:35:45+00:00")
        self.assertEqual(inspect(Path("absent"), now),
                         {"status": "missing_expected_run", "session": SESSION})

    def test_late_no_write_checks_selected_sealed_session_not_current_ny_date(self):
        now = datetime.fromisoformat("2026-12-09T14:00:00+00:00")
        with tempfile.TemporaryDirectory() as work:
            ledger = Path(work) / "journal.jsonl"
            self.seed(ledger, actual="2026-12-08")
            proof = {"status": "DEGISIKLIK_YOK", "session": "2026-12-08"}
            self.assertTrue(check_live_no_write(proof, ledger, now))
            self.assertTrue(check_live_no_write({"status": "ATLANDI", "reason": "bekleyen_seans_yok"}, Path("absent"), now))
            self.assertFalse(check_live_no_write({"status": "ATLANDI", "reason": "bekleyen_seans_yok"},
                                                Path("absent"), datetime.fromisoformat("2026-12-09T07:35:45+00:00")))

    @unittest.skipUnless(shutil.which("jq"), "requires jq as on GitHub Actions")
    def test_issue_creation_once_and_legacy_issue_reuse(self):
        with tempfile.TemporaryDirectory() as work:
            w=Path(work)
            gh=w/"gh"
            gh.write_text("""#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
p=Path(os.environ['FAKE_STATE'])
state=json.loads(p.read_text())
if sys.argv[1]=='api':
 assert 'state=all' in sys.argv[-1]
 print(json.dumps([state]))
elif sys.argv[1:3]==['issue','create']:
 title=sys.argv[sys.argv.index('--title')+1]
 state.append(dict(title=title,state='open'))
 p.write_text(json.dumps(state))
else:
 raise SystemExit(2)
""")
            gh.chmod(0o700)
            state=w/"issues.json"
            state.write_text("[]")
            env={**os.environ,"PATH":work+os.pathsep+os.environ["PATH"],"FAKE_STATE":str(state),
                 "GITHUB_REPOSITORY":"fixture/radar","GITHUB_RUN_ID":"1","ISSUE_SESSION":SESSION}
            def run(status):
                subprocess.run(["bash",str(ROOT/"scripts/forward_closing_issue.sh")],
                               env={**env,"ISSUE_STATUS":status},check=True)
            run("missing_expected_run")
            run("missing_expected_run")
            run("failed")
            run("partial")
            self.assertEqual(len(json.loads(state.read_text())),1)
            state.write_text(json.dumps([{"title":f"ABD kapanış BAŞARISIZ: {SESSION}","state":"closed"}]))
            run("invalid_ledger")
            self.assertEqual(len(json.loads(state.read_text())),1)


if __name__ == "__main__":
    unittest.main()
