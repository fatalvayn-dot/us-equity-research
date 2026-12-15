"""Offline contracts for the independent permanent derived score ledger."""
import copy
import json
import unittest
from scripts import score_ledger as m
from scripts.rotating_preliminary_v3 import make_report, public_row

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.members={str(i).zfill(10):"X"+str(i) for i in range(1,135)}
        self.rows=[public_row(s,None,["sec_unavailable"]) for s in self.members.values()]
        self.report=make_report(self.rows,134,"2026-12-11",False,120)
        self.meta={"run_id":101,"run_attempt":1,"run_started_at":"2026-12-12T12:00:00Z",
                   "artifact_id":201,"artifact_sha256":"a"*64}
    def batch(self, prior=(), meta=None):
        return m.append_batch(list(prior),self.report,meta or self.meta,self.members)
    def test_append_and_verify_two_runs(self):
        a=self.batch()
        b=self.batch([a],{**self.meta,"run_id":102,"artifact_id":202})
        self.assertEqual(len(a["rows"]),134)
        self.assertEqual(b["rows"][0]["previous_hash"],a["rows"][-1]["hash"])
        self.assertEqual(m.verify([a,b],self.members),b["rows"][-1]["hash"])
        self.assertIsNone(a["rows"][0]["score"])
        self.assertEqual(a["rows"][0]["issuer_id"],"0000000001")
    def test_duplicate_run_id_no_write_even_when_attempt_changes(self):
        a=self.batch()
        self.assertIsNone(self.batch([a]))
        self.assertIsNone(self.batch([a],{**self.meta,"run_attempt":2,"artifact_id":203}))
    def test_tampering_or_missing_interior_batch_rejected(self):
        a=self.batch()
        b=self.batch([a],{**self.meta,"run_id":102,"artifact_id":202})
        c=self.batch([a,b],{**self.meta,"run_id":103,"artifact_id":203})
        for field,value in (("score",18),("issuer_id","0000000134"),("previous_hash","f"*64),("hash","f"*64),("reasons",["scored"])):
            broken=copy.deepcopy(a);broken["rows"][0][field]=value
            with self.assertRaises(ValueError):m.verify([broken,b],self.members)
        with self.assertRaises(ValueError):m.verify([a,c],self.members)
        with self.assertRaises(ValueError):m.verify([a,a],self.members)
    def test_leak_guard_source_and_persistent_record(self):
        a=self.batch()
        for key in ("price","target_price","absolute_price","volume","market_cap","provider_response"):
            bad=copy.deepcopy(self.report);bad["rows"][0][key]=12.3
            with self.assertRaises(ValueError):m.append_batch([],bad,self.meta,self.members)
            broken=copy.deepcopy(a);broken["rows"][0][key]=12.3
            with self.assertRaises(ValueError):m.verify([broken],self.members)
        bad=copy.deepcopy(self.report);bad["rows"][0]["reasons"]=["USD 12.3"]
        with self.assertRaises(ValueError):m.append_batch([],bad,self.meta,self.members)
    def test_wrong_identity_and_incomplete_batch_rejected(self):
        bad=copy.deepcopy(self.report);bad["rows"][0]["symbol"]="OUTSIDE"
        with self.assertRaises(ValueError):m.append_batch([],bad,self.meta,self.members)
        bad=copy.deepcopy(self.report);bad["rows"].pop()
        with self.assertRaises(ValueError):m.append_batch([],bad,self.meta,self.members)
    def test_source_workflow_gate(self):
        run={"id":101,"run_attempt":1,"run_started_at":"2026-12-12T12:00:00Z",
             "workflow_id":m.SOURCE_ID,"head_branch":"main","status":"completed",
             "conclusion":"success","event":"schedule","head_repository":{"full_name":m.REPO}}
        self.assertTrue(m.source_ok(run))
        for patch in ({"workflow_id":9},{"head_branch":"other"},{"conclusion":"failure"},
                      {"event":"pull_request"},{"head_repository":{"full_name":"other/repo"}}):
            self.assertFalse(m.source_ok({**run,**patch}))
    def test_verified_receipt_contains_only_derived_run_proof(self):
        summary={"status":"verified","archived_runs":1,"appended_runs":1,"records":134,
                 "missing_run_ids":[],"verified_skip_runs":0,"head_hash":"a"*64}
        receipt=m.make_receipt(summary,m.GENESIS,123,1)
        self.assertEqual(set(receipt),{"schema","ledger_run_id","ledger_run_attempt","prior_head_hash","summary"})
        self.assertEqual(receipt["ledger_run_id"],123)
        self.assertEqual(receipt["summary"],summary)
        with self.assertRaises(ValueError):m.make_receipt({**summary,"missing_run_ids":[1]},m.GENESIS,123,1)
    def test_workflow_write_boundary(self):
        from pathlib import Path
        s=Path(".github/workflows/us-score-ledger.yml").read_text()
        self.assertNotIn("  workflow_run:",s)
        self.assertNotIn("  schedule:",s)
        self.assertIn("python -m scripts.k2_orchestrator guard",s)
        self.assertIn("workflow_dispatch:",s)
        self.assertIn("K2_SOURCE_RUN: ${{ inputs.source_run }}",s)
        parent=Path(".github/workflows/k2-orchestrator.yml").read_text()
        self.assertIn("python -m scripts.k2_orchestrator",parent)
        self.assertIn("actions: read",s)
        self.assertIn("contents: write",s)
        self.assertIn("K2_STAGE: ${{ inputs.stage }}",s)
        self.assertEqual(s.count("uses: actions/upload-artifact@v4"),1)
        self.assertIn("name: us-score-ledger-receipt-${{ github.run_attempt }}",s)
        self.assertIn("path: ${{ runner.temp }}/ledger-receipt.json",s)
        self.assertIn("if-no-files-found: error",s)
        self.assertNotIn("GITHUB_STEP_SUMMARY",s)

if __name__=="__main__":unittest.main()
