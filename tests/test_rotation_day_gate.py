import unittest
from datetime import datetime,timezone
from pathlib import Path
from scripts import rotation_day_gate as g

def jobs(skip=False):
    return {"total_count":1,"jobs":[{"name":"research","conclusion":"success","steps":[
      {"name":"Skip: existing successful UTC rotation","conclusion":"success" if skip else "skipped"},
      {"name":"Publish derived results only","conclusion":"skipped" if skip else "success"},
      {"name":"Publish rotation dates and CIKs only","conclusion":"skipped" if skip else "success"}]}]}

class DayGateTests(unittest.TestCase):
    def test_classify_skip_and_production(self):
        self.assertEqual(g.kind(jobs()),"production")
        self.assertEqual(g.kind(jobs(True)),"skip")
        bad=jobs();bad["jobs"][0]["steps"][1]["conclusion"]="failure"
        with self.assertRaises(ValueError):g.kind(bad)
    def test_day_boundary_and_previous_actual(self):
        now=datetime(2026,12,14,6,tzinfo=timezone.utc)
        runs=[{"id":1,"run_started_at":"2026-12-13T22:00:00Z"},
              {"id":2,"run_started_at":"2026-12-14T03:17:00Z"},
              {"id":3,"run_started_at":"2026-12-14T04:00:00Z"}]
        self.assertEqual(g.prior_actual(runs,lambda x:"skip" if x["id"]==3 else "production",now,True)["id"],2)
        self.assertIsNone(g.prior_actual(runs[:1],lambda x:"production",now,True))
        self.assertEqual(g.prior_actual(runs[:1],lambda x:"production",now,False)["id"],1)
    def test_backup_and_artifact_gates(self):
        y=Path(".github/workflows/rotating-preliminary-v3.yml").read_text()
        self.assertNotIn("  schedule:",y)
        self.assertIn("K2_STAGE: ${{ inputs.stage }}",y)
        self.assertIn("python -m scripts.k2_orchestrator guard",y)
        self.assertIn("Skip: existing successful UTC rotation",y)
        self.assertEqual(y.count("if: steps.day_gate.outputs.skip == 'false'"),3)
    def test_unproven_skip_is_not_a_source(self):
        from scripts import score_ledger as l
        batch={"meta":{"run_id":1,"run_started_at":"2026-12-14T03:17:00Z"}}
        run={"id":2,"run_started_at":"2026-12-14T06:11:00Z"}
        self.assertTrue(l.proven_skip(run,[batch],lambda _: "skip"))
        self.assertFalse(l.proven_skip(run,[],lambda _: "skip"))
        self.assertFalse(l.proven_skip({**run,"run_started_at":"2026-12-15T06:11:00Z"},[batch],lambda _: "skip"))
        self.assertFalse(l.proven_skip(run,[batch],lambda _: "production"))
if __name__=="__main__":unittest.main()
