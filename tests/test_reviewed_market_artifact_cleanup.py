import unittest
from pathlib import Path
from scripts import reviewed_market_artifact_cleanup as c

def a(i,name,created="2026-12-01T00:00:00Z",expired=False):
    return dict(id=i,name=name,created_at=created,expired=expired,size_in_bytes=123,
                workflow_run={"id":99,"head_branch":"main"})

class CleanupTests(unittest.TestCase):
    def test_only_exact_names(self):
        rows=[a(1,"first-live-score-evidence"),a(2,"us-close-forward-proof"),
              a(3,"us-close-forward-benchmarks"),a(4,"journal"),a(5,"watchdog"),
              a(6,"valuation-source-state-extra"),a(7,"market-radar-123"),
              a(8,"valuation-source-state"),a(9,"valuation-cohort-rebuild-proof")]
        self.assertEqual([x["id"] for x in c.inventory(rows)],[1,8,9])

    def test_default_is_list_only(self):
        calls=[]
        result=c.execute([a(1,"first-live-score-evidence")],False,"1",
                         get=lambda _:self.fail("GET"),delete=lambda i:calls.append(i))
        self.assertEqual(calls,[])
        self.assertEqual(result["deleted"],[])

    def test_delete_requires_explicit_ids_and_all_are_validated_before_write(self):
        rows=[a(1,"first-live-score-evidence"),a(2,"us-close-forward-proof")]
        for ids in ("","1,2","1,1","1,../../2","-1"):
            with self.assertRaises(ValueError):
                c.execute(rows,True,ids,get=lambda i:rows[0],delete=lambda i:self.fail("DELETE"))
        calls=[]
        result=c.execute(rows,True,"1",get=lambda i:rows[0],delete=calls.append)
        self.assertEqual(calls,[1])
        self.assertEqual(result["deleted"],[1])

    def test_reject_metadata_change(self):
        with self.assertRaises(ValueError):
            c.execute([a(1,"first-live-score-evidence")],True,"1",
                      get=lambda i:a(1,"us-close-forward-proof"),delete=lambda i:self.fail("DELETE"))

    def test_pinned_and_latest_checkpoint_protection(self):
        rows=[a(14825474340,"fresh100-first-live-financial-valuation-evidence"),
              a(15700838071,"first-live-score-evidence"),
              a(10,"valuation-source-state","2026-12-01T00:00:00Z"),
              a(11,"valuation-source-state","2026-12-12T00:00:00Z")]
        for i in (14825474340,15700838071,11):
            with self.assertRaises(ValueError):
                c.execute(rows,True,str(i),get=lambda i:self.fail("GET"),delete=lambda i:self.fail("DELETE"))

    def test_workflow_is_manual_read_default(self):
        s=(Path(__file__).resolve().parents[1]/".github/workflows/reviewed-market-artifact-cleanup.yml").read_text()
        self.assertIn("workflow_dispatch:",s)
        self.assertNotIn("schedule:",s)
        self.assertIn("default: false",s)
        self.assertEqual(s.count("actions: write"),1)
        self.assertIn("inputs.delete == true",s)
        self.assertNotIn("contents: write",s)
