import json
import re
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from equity_research.forward_closing import close_for, closing_deadline, latest_completed_normal_session

ROOT = Path(__file__).resolve().parents[1] / ".github" / "workflows"
NY = ZoneInfo("America/New_York")


class CloseScheduleTest(unittest.TestCase):
    def setUp(self):
        self.workflow = (ROOT / "us-close-forward-journal.yml").read_text()
        cron_match = re.search(r"contains\(fromJSON\('([^']+)'\), github\.event\.schedule\)", self.workflow.split("  live:", 1)[1])
        self.crons = json.loads(cron_match.group(1))

    def test_live_slots_match_only_the_live_event_guard(self):
        self.assertEqual(self.crons, ["7 23 * * 1-5", "30 23 * * 1-5", "30 0 * * 2-6",
                                     "30 1 * * 2-6", "30 2 * * 2-6",
                                     "37 7 * * 1-6", "7 11 * * 1-6"])
        schedules = re.findall(r"- cron: '([^']+)'", self.workflow)
        self.assertEqual(schedules[:7], self.crons)
        label_guard = re.search(r"contains\(fromJSON\('([^']+)'\), github\.event\.schedule\)", self.workflow.split("on:", 1)[0])
        self.assertEqual(json.loads(label_guard.group(1)), self.crons)
        dry = self.workflow.split("  dry-run:", 1)[1]
        self.assertEqual(schedules[7:], ["20 9 6 12 *", "20 10 6 12 *", "20 9 7 12 *", "20 13 7 12 *"])
        self.assertTrue(all(f"== '{expr}'" in dry for expr in schedules[7:]))
        self.assertTrue(all(f"== '{expr}'" not in dry for expr in self.crons))
        self.assertIn("workflow_dispatch' && !inputs.dry_run", self.workflow)
        self.assertIn("workflow_dispatch' && inputs.dry_run", dry)
        self.assertIn("cancel-in-progress: false", self.workflow)
        self.assertIn("queue: max", self.workflow)

    def test_utc_overnight_slots_map_to_monday_and_friday_nyse_seats(self):
        # Winter and summer regular Monday/Friday; Saturday UTC is still Friday in New York.
        for day in (date(2026, 12, 7), date(2026, 12, 11), date(2027, 6, 7), date(2027, 6, 11)):
            for cron in self.crons[:5]:
                minute, hour, _, _, weekdays = cron.split()
                slot_day = day + timedelta(days=int(hour) < 12)
                wall = datetime(slot_day.year, slot_day.month, slot_day.day,
                                int(hour), int(minute), tzinfo=timezone.utc)
                low, high = map(int, weekdays.split("-"))
                self.assertTrue(low <= (slot_day.weekday() + 1) % 7 <= high)
                self.assertEqual(wall.astimezone(NY).date(), day)
                self.assertGreater(wall, close_for(day))

    def test_morning_slots_target_previous_completed_session_before_deadline(self):
        # Monday recovery targets Friday; Tuesday and Saturday target Monday
        # and Friday. In both NY offsets the new UTC slots precede 08:30 NY.
        for target, slot_day in ((date(2026,12,11),date(2026,12,14)),
                                 (date(2026,12,7),date(2026,12,8)),
                                 (date(2026,12,11),date(2026,12,12)),
                                 (date(2027,6,11),date(2027,6,14)),
                                 (date(2027,6,7),date(2027,6,8)),
                                 (date(2027,6,11),date(2027,6,12))):
            for cron in self.crons[5:]:
                minute,hour,_,_,weekdays = cron.split()
                wall = datetime(slot_day.year,slot_day.month,slot_day.day,int(hour),int(minute),tzinfo=timezone.utc)
                lo,hi = map(int,weekdays.split("-"))
                self.assertTrue(lo <= (slot_day.weekday()+1)%7 <= hi)
                self.assertEqual(latest_completed_normal_session(wall),target)
                self.assertLess(wall,closing_deadline(target))

    def test_watchdog_issue_body_has_requested_manual_deadline(self):
        watchdog = (ROOT / "us-close-forward-watchdog.yml").read_text()
        issue=(ROOT.parents[1] / "scripts" / "forward_closing_issue.sh").read_text()
        self.assertIn("bir sonraki işlem günü 08:30 New York", issue)
        self.assertIn('--body "$body"', issue)
        self.assertEqual(re.findall(r"- cron: '([^']+)'",watchdog),
                         ["7 3 * * 2-6","25 3 * * 2-6","5 4 * * 2-6"])
        self.assertIn('missing_expected_run|invalid_ledger)',watchdog)
        self.assertIn('exit 1 ;;',watchdog)
        self.assertIn('group: us-forward-issue-',watchdog)
        self.assertNotIn('group: us-forward-issue-',self.workflow)
        self.assertNotIn('issues: write', self.workflow)
        self.assertIn('window_open', watchdog)
        self.assertIn('--live-no-write-proof close-proof.json',self.workflow)
        self.assertIn('prova / CI (canlı kayıt değil)',self.workflow)


if __name__ == "__main__":
    unittest.main()
