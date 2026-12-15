import unittest
from datetime import datetime,timezone
from scripts import report_day_gate as g
from scripts import research_distance as r
class ReportGateTests(unittest.TestCase):
    def test_summary(self):
        s='2026-12-14T08:43:51Z {"appended_runs":0,"archived_runs":2,"head_hash":"'+"a"*64+'","missing_run_ids":[],"records":268,"status":"verified","verified_skip_runs":1}'
        self.assertEqual(g.ledger_summary(s)["appended_runs"],0)
        self.assertEqual(g.ledger_summary(s.replace('"appended_runs":0','"appended_runs":1'))["appended_runs"],1)
        with self.assertRaises(ValueError):g.ledger_summary(s+"\n"+s)
        with self.assertRaises(ValueError):g.ledger_summary(s.replace('"records":268','"records":1'))
    def test_noop_report_is_not_production(self):
        def j(s):return {"total_count":1,"jobs":[{"name":"report","conclusion":"success","steps":[{"name":"Publish daily research report","conclusion":s}]}]}
        self.assertTrue(g.report_produced(j("success")))
        self.assertFalse(g.report_produced(j("skipped")))
    def test_full_universe_requires_ever_scored(self):
        data={str(i):{"issuer_id":str(i),"symbol":"X"+str(i),"score":1 if i!=0 else None,"run_started_at":"2026-12-13T06:00:00Z"} for i in range(666)}
        now=datetime(2026,12,14,tzinfo=timezone.utc)
        self.assertEqual(r.comparison_cohort(data,now,set(data)-{"0"})[1],[])
        day,rows,scope=r.comparison_cohort(data,now,set(data))
        self.assertEqual(scope,"full");self.assertEqual(len(rows),665)
    def test_workflow_gate(self):
        from pathlib import Path
        y=Path(".github/workflows/daily-research-r.yml").read_text()
        self.assertIn('workflows: ["US permanent derived score ledger"]',y)
        self.assertIn("50 4 * * 1-5",y)
        self.assertIn("steps.report_gate.outputs.publish == 'true'",y)
        self.assertNotIn("contents: write",y)
    def test_gate_failure_logs_only_stage_and_exception_class(self):
        import io,os
        from contextlib import redirect_stdout
        from unittest.mock import patch
        out=io.StringIO()
        env={"GITHUB_REPOSITORY":g.REPO,"GITHUB_REF":"refs/heads/main",
             "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ID":"1"}
        with patch.dict(os.environ,env,clear=True), patch.object(g,"already_reported",side_effect=ValueError("PRIVATE_SENTINEL")), redirect_stdout(out):
            self.assertEqual(g.main(),1)
        self.assertEqual(out.getvalue(),"stage=already_reported ValueError\n")
    def test_gh_failure_safe_first_line(self):
        import subprocess
        cmd=["gh","api",f"repos/{g.REPO}/actions/jobs/123/logs"]
        exc=subprocess.CalledProcessError(1,cmd,stderr=b"gh: Resource not accessible by integration (HTTP 403)\nPRIVATE_SENTINEL")
        self.assertEqual(g.safe_gh_failure(exc),("repos/{repo}/actions/jobs/{job_id}/logs","gh: Resource not accessible by integration (HTTP 403)"))
        exc=subprocess.CalledProcessError(1,cmd,stderr=b"gh: PRIVATE_SENTINEL (HTTP 401)\nSECOND_SECRET")
        self.assertEqual(g.safe_gh_failure(exc),("repos/{repo}/actions/jobs/{job_id}/logs","redacted (HTTP 401)"))
        self.assertEqual(g.safe_gh_failure(subprocess.CalledProcessError(1,["gh","api","SECRET"],stderr=b"SECRET")),("unknown","redacted"))
if __name__=="__main__":unittest.main()
