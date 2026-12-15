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

    def test_valid_ledger_receipt_reuse_avoids_dispatch(self):
        from unittest.mock import patch
        b=k.Backend("2026-12-15",1,1,"a"*40,{})
        proof={"stage":"ledger","run_id":2,"scope":134,"result":"reused"}
        with patch.object(k,"check_session"),patch.object(b,"batches",return_value=[]),patch.object(b,"prior_ledger",return_value=proof),patch.object(b,"dispatch") as dispatch:
            self.assertEqual(b.ledger({"run_id":1}),proof)
            dispatch.assert_not_called()

    def test_active_child_blocks_new_dispatch_before_post(self):
        from unittest.mock import patch
        b=k.Backend("2026-12-15",1,1,"a"*40,{})
        with patch.object(k,"check_session"),patch.object(k,"active_children",return_value=True),patch.object(k.subprocess,"run") as post:
            with self.assertRaises(ValueError):b.dispatch("rotation",0)
            post.assert_not_called()

    def test_child_identity_mismatch_is_rejected(self):
        run={"id":1,"workflow_id":2,"head_repository":{"full_name":k.REPO},"head_branch":"main",
             "head_sha":"a"*40,"event":"workflow_dispatch","display_title":"K2 fixture","run_attempt":1}
        k.check_child_identity(run,1,2,"a"*40,"K2 fixture")
        for changed in ({"id":3},{"run_attempt":2},{"head_sha":"b"*40},{"display_title":"other"},{"event":"schedule"}):
            with self.assertRaises(ValueError):k.check_child_identity({**run,**changed},1,2,"a"*40,"K2 fixture")

    def test_child_proof_failure_identifies_only_the_mismatched_field(self):
        run={"id":1,"workflow_id":2,"head_repository":{"full_name":k.REPO},"head_branch":"main",
             "head_sha":"a"*40,"event":"workflow_dispatch","display_title":"K2 fixture","run_attempt":1}
        for field,value,code in (("id",3,"child_id"),("workflow_id",3,"child_workflow"),
                                 ("head_sha","b"*40,"child_commit"),("display_title","other","child_title"),
                                 ("run_attempt",2,"child_attempt"),("event","schedule","child_event")):
            with self.assertRaises(k.ProofError) as err:
                k.check_child_identity({**run,field:value},1,2,"a"*40,"K2 fixture")
            self.assertEqual(err.exception.code,code)
            self.assertEqual(str(err.exception),code)

    def test_pending_title_can_settle_without_relaxing_final_proof(self):
        from unittest.mock import patch
        child={"id":3,"workflow_id":2,"head_repository":{"full_name":k.REPO},"head_branch":"main",
               "head_sha":"a"*40,"event":"workflow_dispatch","display_title":"K2 fixture","run_attempt":1,
               "status":"completed","conclusion":"success"}
        queued={**child,"status":"queued","display_title":"workflow name","conclusion":None}
        with patch.object(k,"api",side_effect=[queued,child]),patch.object(k,"sleep") as wait:
            self.assertEqual(k.wait_child(3,2,"a"*40,"K2 fixture",60),child)
            wait.assert_called_once()

    def test_running_wrong_title_fails_closed(self):
        from unittest.mock import patch
        child={"id":3,"workflow_id":2,"head_repository":{"full_name":k.REPO},"head_branch":"main",
               "head_sha":"a"*40,"event":"workflow_dispatch","display_title":"wrong","run_attempt":1,
               "status":"in_progress","conclusion":None}
        with patch.object(k,"api",return_value=child),patch.object(k,"sleep") as wait:
            with self.assertRaises(k.ProofError) as err:
                k.wait_child(3,2,"a"*40,"K2 fixture",60)
            self.assertEqual(err.exception.code,"child_title")
            wait.assert_not_called()

    def test_dispatch_id_accepts_exact_decimal_string_only(self):
        self.assertEqual(k.dispatch_run_id({"workflow_run_id":3}),3)
        self.assertEqual(k.dispatch_run_id({"workflow_run_id":"3"}),3)
        for obj in ({},{"workflow_run_id":True},{"workflow_run_id":"03"},{"workflow_run_id":"x"},
                    {"workflow_run_id":0},{"workflow_run_id":3.0}):
            with self.assertRaises(k.ProofError) as err:k.dispatch_run_id(obj)
            self.assertEqual(err.exception.code,"dispatch_run_id")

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
