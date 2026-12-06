from datetime import datetime, timezone
from io import BytesIO
import json
import unittest
from zipfile import ZipFile

from scripts.forward_yahoo_cooldown import KEY, lookup, resolve


class CooldownArtifactTest(unittest.TestCase):
    def runner(self, *, deadline, attempt="2", volume=False):
        def fake(endpoint):
            if endpoint.endswith("per_page=10") and ("us-forward-volume-probe" in endpoint) != volume:
                return '{"workflow_runs":[]}'
            if endpoint.endswith("per_page=10"):
                return json.dumps({"workflow_runs": [{"id": 42, "updated_at": "2026-12-07T23:12:00Z",
                    "head_branch": "main", "event": "schedule", "run_attempt": 2},
                    {"id": 43, "updated_at": "2026-12-07T23:36:00Z",
                     "head_branch": "main", "event": "schedule", "run_attempt": 1}]})
            if endpoint.endswith("per_page=15"):
                self.assertIn("/42/", endpoint)
                return json.dumps({"artifacts": [{"name": "us-forward-volume-probe" if volume else "us-close-forward-proof", "id": 50, "expired": False}]})
            self.assertTrue(endpoint.endswith("/50/zip"))
            b = BytesIO()
            with ZipFile(b, "w") as archive:
                archive.writestr("us-forward-volume-probe.json" if volume else "close-proof.json",
                     json.dumps({"mode":"provider_probe" if volume else "live", "actions_run_id":"42",
                    "actions_run_attempt": attempt, KEY: deadline, "status": "BAŞARISIZ"}))
            return b.getvalue()
        return fake

    def test_previous_failure_artifact_still_carries_provider_deadline(self):
        deadline, run = lookup("o/r", "43", api=self.runner(deadline="2026-12-08T01:12:00Z"))
        self.assertEqual(deadline.isoformat(), "2026-12-08T01:12:00+00:00")
        self.assertEqual(run, "42-2")
        self.assertEqual(lookup("o/r", "43", api=self.runner(deadline=None)), (None, "42-2"))

    def test_read_only_volume_receipt_can_yield_a_hard_yahoo_deadline(self):
        deadline, run = lookup("o/r", "43", api=self.runner(deadline="2026-12-08T04:12:00Z", volume=True))
        self.assertEqual((deadline.hour, run), (4, "42-2"))

    def test_wrong_attempt_cannot_authorize_yahoo(self):
        now = datetime(2026, 12, 8, tzinfo=timezone.utc)
        deadline, basis = resolve("o/r", "43", now, api=self.runner(deadline=None, attempt="1"))
        self.assertEqual(deadline.hour, 1)
        self.assertEqual(basis, "prior_rate_limit_state_unavailable")

    def test_github_unavailability_keeps_yahoo_out_of_this_slot(self):
        def unavailable(_):
            raise TimeoutError
        now = datetime(2026, 12, 8, tzinfo=timezone.utc)
        deadline, basis = resolve("o/r", "43", now, api=unavailable)
        self.assertEqual(deadline.hour, 1)
        self.assertEqual(basis, "prior_rate_limit_state_unavailable")


if __name__ == "__main__":
    unittest.main()
