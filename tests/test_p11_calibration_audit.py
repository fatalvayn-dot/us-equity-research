import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts import estimated_shariah as e
from scripts import p11_calibration_audit as a


def doc(body):
    return ("<html><body><p>Item 1. Business</p><p>" + body + "</p><p>Item 1A. Risk Factors</p>"
            "<p>None.</p></body></html>")


class ExplainTests(unittest.TestCase):
    def test_positive_pork_sentence_is_accepted_and_counted(self):
        html = doc("We produce pork products and bacon for retail customers.")
        out = a.explain(html)
        self.assertEqual(out["scan_state"], "match")
        self.assertGreaterEqual(out["reasons"].get("pork:accepted", 0), 1)
        self.assertTrue(out["accepted"])

    def test_negative_generic_insurance_expense_is_clean(self):
        html = doc("We pay insurance premiums and advertising expenses each year.")
        out = a.explain(html)
        self.assertEqual(out["scan_state"], "clean")
        self.assertEqual(out["accepted"], [])

    def test_reason_counters_agree_with_scan(self):
        for body in ("We sell beer and wine to distributors.", "Our suppliers provide pork.",
                     "Hormel Foods Corporation produces bacon and ham for retail customers."):
            out = a.explain(doc(body))
            accepted = sum(v for k, v in out["reasons"].items() if k.endswith(":accepted"))
            self.assertEqual(accepted > 0, out["scan_state"] == "match", body)

    def test_named_subject_sentence_is_review_signal(self):
        # Strong activity matches bypass the commercial filter.
        out = a.explain(doc("Hormel Foods Corporation produces bacon and ham for retail customers."))
        self.assertGreaterEqual(out["strong_raw"].get("pork", 0), 1)
        self.assertGreaterEqual(out["reasons"].get("pork:accepted", 0), 1)
        self.assertEqual(out["scan_state"], "match")

    def test_missing_item_one_section_is_unknown(self):
        self.assertEqual(a.explain("<html><body>nothing</body></html>")["scan_state"], "unknown")


    def test_unknown_context_is_redacted(self):
        out=a.explain("<p>Item 1. OTHER $1,234.56 and 75 percent</p>")
        self.assertEqual(out["scan_state"],"unknown")
        self.assertEqual(out["section_reason"],"item_one_heading_unrecognized")
        self.assertEqual(out["item_one_heading_count"],1)
        self.assertNotRegex(" ".join(out["item_one_contexts"]),r"[\d$€£¥]")

    def test_frozen_acceptance(self):
        rows=[{"group":"control21","symbol":s,"scan_state":"match"} for s in a.CORE14]
        rows += [{"group":"clean_control5","symbol":s,"scan_state":"clean"} for s in a.CLEAN_CONTROL]
        rows += [{"group":"unverified11","symbol":s,"scan_state":"unknown" if i<3 else "clean"} for i,s in enumerate(a.UNVERIFIED11)]
        self.assertTrue(a.acceptance(rows)["passed"])
        rows[-1]["scan_state"]="unknown"
        self.assertFalse(a.acceptance(rows)["passed"])
        self.assertEqual(len(a.CORE14),14)


class GuardTests(unittest.TestCase):
    def test_guard_rejects_forbidden_key(self):
        with self.assertRaises(ValueError):
            a.guard({"rows": [{"close": 1}]})
        a.guard({"rows": [{"named_fields": 1}]})


class GitAuditTests(unittest.TestCase):
    def test_git_audit_counts_without_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run = lambda *args: subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)
            run("init", "-q")
            run("config", "user.email", "t@example.com")
            run("config", "user.name", "t")
            (repo / "bad.json").write_text('{"close": 12.5, "c": 99.25}')
            (repo / "good.json").write_text('{"score": 4}')
            run("add", ".")
            run("commit", "-qm", "x")
            (repo / "bad.json").unlink()
            run("commit", "-qam", "remove")
            result = a.git_audit(repo)
        self.assertEqual(result["blobs_with_hits"], 1)
        self.assertEqual(result["tip_blobs_with_hits"], 0)
        self.assertEqual(len(result["branch_groups"]), 1)
        self.assertEqual(result["branch_groups"][0]["blob_count"], 1)
        self.assertEqual(result["branch_groups"][0]["path_pattern"], "(root)/*")
        dumped = json.dumps(result)
        self.assertNotIn("12.5", dumped)
        self.assertNotIn("99.25", dumped)


class DebtCompositionTests(unittest.TestCase):
    def test_percentages_only(self):
        def rows(tag, value):
            return {tag: {"units": {"USD": [{"form": "10-K", "end": "2026-10-25", "val": value}]}}}
        facts = {"facts": {"us-gaap": {**rows("Liabilities", 1000), **rows("Assets", 2000),
                                       **rows("LongTermDebtNoncurrent", 100), **rows("LongTermDebtCurrent", 20)}}}
        out = a.debt_composition(facts)
        self.assertEqual(out["debt_sum_pct_of_liabilities"], 12.0)
        self.assertEqual(out["debt_sum_pct_of_assets"], 6.0)
        self.assertEqual(out["components_missing"], ["ShortTermBorrowings"])
        a.guard(out)
        self.assertNotIn("1000", json.dumps(out))


if __name__ == "__main__":
    unittest.main()
