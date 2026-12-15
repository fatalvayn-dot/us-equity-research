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

    def test_missing_section_diagnostic_counts_and_redacts(self):
        out=a.explain("<h1>Business overview $123.45</h1><h2>Business operations 45</h2><p>Business strategy</p><p>Business fourth</p>")
        self.assertEqual(out["scan_state"],"unknown")
        self.assertEqual(out["item_token_count"],0)
        self.assertGreater(out["extracted_text_length"],0)
        self.assertEqual(len(out["business_heading_contexts"]),3)
        self.assertNotRegex(" ".join(out["business_heading_contexts"]),r"[\d$€£¥]")
        self.assertEqual(a.explain("<p>Item other business</p>")["business_heading_contexts"],[])

    def test_latest_10k_falls_back_to_same_cik_history(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        cik="0000012345"
        def page(form,acc,filed,report):
            return {"form":[form],"accessionNumber":[acc],"filingDate":[filed],
                    "reportDate":[report],"primaryDocument":["report.htm"]}
        recent=page("8-K","0000012345-26-000003","2026-12-10","2026-12-10")
        older=page("10-K","0000012345-25-000001","2025-02-01","2024-12-31")
        newer=page("10-K","0000012345-26-000001","2026-02-01","2025-12-31")
        root={"filings":{"recent":recent,"files":[{"name":"CIK"+cik+"-submissions-001.json"},{"name":"CIK"+cik+"-submissions-002.json"}]}}
        def response(obj):return SimpleNamespace(body=json.dumps(obj).encode()),None
        sec=Mock()
        sec.get.side_effect=[response(root),response(older),response(newer)]
        picked,error=a.latest_10k(sec,cik)
        self.assertIsNone(error)
        self.assertEqual(picked[0],"2025-12-31")
        self.assertEqual(sec.get.call_count,3)
        sec.get.side_effect=[response(root),response(older),(None,"offline")]
        self.assertEqual(a.latest_10k(sec,cik),(None,"submissions_history_unavailable"))
        self.assertEqual(len(a.CONTROL),20)
        self.assertNotIn("IPG",a.CONTROL)

    def test_frozen_acceptance(self):
        rows=[{"group":"core_extra2" if s in a.CORE_EXTRA else "control20","symbol":s,"scan_state":"match"} for s in a.CORE14]
        rows += [{"group":"clean_control5","symbol":s,"scan_state":"clean"} for s in a.CLEAN_CONTROL]
        rows += [{"group":"unverified11","symbol":s,"scan_state":"unknown" if i<3 else "clean"} for i,s in enumerate(a.UNVERIFIED11)]
        self.assertTrue(a.acceptance(rows)["passed"])
        rows[-1]["scan_state"]="unknown"
        self.assertFalse(a.acceptance(rows)["passed"])
        self.assertEqual(len(a.CORE14),14)


    def test_fixed_bank_controls_use_full_sic_path(self):
        rows=a.fixed_bank_controls()
        self.assertEqual([r["symbol"] for r in rows],["JPM","BAC"])
        self.assertEqual([r["status"] for r in rows],["UYGUNSUZ","UYGUNSUZ"])
        self.assertTrue(all(r["passed"] and r["exclusion_source"]=="sic" for r in rows))

    def test_baseline_comparison_and_redaction(self):
        result=a.compare_scans(doc("Named issuer produces bacon for retail customers. It sells products for $123.45."))
        self.assertEqual((result["old_state"],result["new_state"]),("clean","match"))
        self.assertIn({"category":"pork","keyword":"bacon"},result["triggers"])
        self.assertNotRegex(json.dumps(result["redacted_context"]),r"[\d$€£¥]")
        self.assertEqual(a.compare_scans(doc("Management is betting on innovation."))["new_state"],"clean")
        a.guard(result)

    def test_base_top_rrc_style_combined_section(self):
        body="The issuer explores for natural gas and develops energy assets. It operates equipment and supplies products to customers in commercial markets through its facilities."
        html="<p>Items 1 and 2. Business and Properties</p><p>"+body+"</p><p>Item 1A. Risk Factors</p>"
        row=a.compare_scans(html)
        self.assertEqual(row["old_state"],"unknown")
        self.assertEqual(row["new_state"],"clean")
        self.assertEqual(a.explain(html)["section_reason"],"combined_item_end")
    def test_top_limit_and_missing_data(self):
        rows=[{"cik":c,"old_state":"clean","new_state":"match" if i<5 else "clean",
               "triggers":[],"redacted_context":[]} for i,c in enumerate(e.BASE_TOP)]
        self.assertTrue(a.top_acceptance(rows)["passed"])
        rows[5]["new_state"]="match"
        self.assertEqual(a.top_acceptance(rows)["new_review_count"],6)
        self.assertFalse(a.top_acceptance(rows)["passed"])
        self.assertFalse(a.top_acceptance(rows[:-1])["passed"])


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
