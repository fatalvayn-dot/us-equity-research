import copy
import hashlib
import json
from pathlib import Path
import unittest

from scripts.plan_us_scale import MILESTONES, build_plan

ROOT = Path(__file__).resolve().parents[1]


class UsScalePlanTests(unittest.TestCase):
    def setUp(self):
        self.roster = json.loads((ROOT / "data/expansion/us-200-research-roster-2026-12-04.json").read_bytes())

    def test_separates_active_excluded_archived_and_current(self):
        plan = build_plan(self.roster)
        self.assertEqual(plan["research_candidates"], 200)
        self.assertEqual(plan["evidence_counts"], {
            "full": 8, "preliminary": 93, "archived_financial_evidence": 65,
            "needs_financial_evidence": 34})
        self.assertEqual([len(b["companies"]) for b in plan["batches"]], [25, 9])
        for path, sha in self.roster["source_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), sha)
        self.assertEqual(MILESTONES, (200, 500, 1000, 2000))

    def test_next_milestones_and_resume_do_not_requeue_known_rows(self):
        first = build_plan(self.roster)["batches"]
        completed = first[0]["companies"]
        resumed = build_plan(self.roster, completed=completed)
        self.assertEqual(resumed["queued"], 9)
        self.assertEqual(resumed["batches"], first[1:])
        for target in MILESTONES[1:]:
            r = copy.deepcopy(self.roster)
            # Other milestones are accepted only with their actual number of rows.
            r["milestone"] = target
            with self.assertRaisesRegex(ValueError, "milestone count"):
                build_plan(r)

    def test_duplicate_identity_and_wrong_checkpoint_fail_closed(self):
        with self.assertRaises(ValueError):
            build_plan(self.roster, completed=[{"symbol": "NVDA", "issuer_id": "0001045810"}])
        r = copy.deepcopy(self.roster)
        r["excluded"][0]["issuer_id"] = r["research"][0]["issuer_id"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build_plan(r)


if __name__ == "__main__":
    unittest.main()
