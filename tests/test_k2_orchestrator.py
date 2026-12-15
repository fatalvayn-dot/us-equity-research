"""Offline K2 contract: only verified stages can advance the chain."""
import unittest
from pathlib import Path
from datetime import datetime,timezone
from scripts import k2_orchestrator as k

class Fake:
    def __init__(self,fail=None):
        self.calls=[];self.fail=fail
    def stage(self,name,*args):
        self.calls.append(name)
        if name==self.fail:raise ValueError("fixture failure")
        return {"stage":name,"run_id":len(self.calls),"scope":1,"result":"verified"}
    def rotation(self):return self.stage("rotation")
    def ledger(self,rotation):return self.stage("ledger",rotation)
    def report(self,ledger):return self.stage("report",ledger)
    def registration(self,report):return self.stage("registration",report)
    def maturity(self,registration):return self.stage("maturity",registration)

class ChainTests(unittest.TestCase):
    def test_strict_sequence(self):
        io=Fake();receipt={"stages":[]}
        k.execute(io,receipt)
        self.assertEqual(io.calls,list(k.STAGES))
        self.assertEqual([x["stage"] for x in receipt["stages"]],list(k.STAGES))
        self.assertEqual(receipt["result"],"verified")

    def test_failed_stage_stops_all_later_work(self):
        io=Fake("ledger");receipt={"stages":[]}
        with self.assertRaises(ValueError):k.execute(io,receipt)
        self.assertEqual(io.calls,["rotation","ledger"])
        self.assertEqual(len(receipt["stages"]),1)
        self.assertEqual(receipt["stage"],"ledger")

    def test_bad_receipt_blocks_next_stage(self):
        io=Fake()
        io.rotation=lambda:{"stage":"rotation","run_id":1,"scope":1,"result":"failed"}
        with self.assertRaises(ValueError):k.execute(io,{"stages":[]})
        self.assertEqual(io.calls,[])

    def test_duplicate_session_and_registration_selection(self):
        batches=[{"meta":{"run_id":10},"rows":[{"session":"2026-12-14"}]},
                 {"meta":{"run_id":11},"rows":[{"session":"2026-12-15"}]}]
        self.assertEqual(k.session_batch(batches,"2026-12-15")["meta"]["run_id"],11)
        self.assertIsNone(k.session_batch(batches,"2026-12-16"))
        with self.assertRaises(ValueError):k.session_batch(batches,"2026-12-13")
        event={"kind":"registration","report":{"run_id":25,"report_sha256":"a"*64},"rows":[]}
        self.assertEqual(k.registration_event([event],25,"a"*64),event)
        self.assertIsNone(k.registration_event([event],26,"a"*64))
        with self.assertRaises(ValueError):k.registration_event([event],25,"b"*64)

    def test_stage_proof_cannot_include_unexpected_data(self):
        x={"stage":"rotation","run_id":1,"scope":134,"result":"verified"}
        k.check_stage("rotation",x)
        with self.assertRaises(ValueError):k.check_stage("rotation",{**x,"extra":1})
        with self.assertRaises(ValueError):k.check_stage("rotation",{**x,"run_id":True})

    def test_single_automatic_owner_and_preserved_child_groups(self):
        y=Path(".github/workflows/k2-orchestrator.yml").read_text()
        self.assertIn("workflow_dispatch:",y)
        self.assertIn("cron: '11 6 * * 1-5'",y)
        self.assertIn("group: k2-research-chain",y)
        self.assertIn("cancel-in-progress: false",y)
        self.assertIn("actions: write",y)
        self.assertNotIn("contents: write",y)
        for file,group in (("rotating-preliminary-v3.yml","rotating-preliminary-v3"),
                           ("us-score-ledger.yml","us-score-ledger"),
                           ("daily-research-r.yml","phase-r-daily-report"),
                           ("research-candidate-ledger.yml","us-research-candidate-ledger")):
            child=Path(".github/workflows",file).read_text()
            self.assertIn("workflow_dispatch:",child)
            self.assertNotIn("  schedule:",child)
            self.assertNotIn("  workflow_run:",child)
            self.assertIn("group: "+group,child)
            self.assertIn("python -m scripts.k2_orchestrator guard",child)
            self.assertIn("K2_PARENT: ${{ inputs.parent_run }}",child)

if __name__=="__main__":unittest.main()
