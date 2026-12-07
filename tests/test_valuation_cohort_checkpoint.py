import tempfile
import unittest
from pathlib import Path

from equity_research.evidence_bundle import write_bundle
from equity_research.response_archive import ResponseArchive
from scripts.select_valuation_cohort_checkpoint import select
from scripts.valuation_cohort_checkpoint import SOURCE_RUN, bootstrap, digest, pairing, read, verify, write


def companies(start=0, size=100):
    return {"companies": [{"issuer_id": str(i).zfill(10), "symbol": f"S{i}"} for i in range(start, start + size)]}


class CohortGateTests(unittest.TestCase):
    def test_same_size_wrong_set_reports_exact_zero(self):
        actual = companies()
        report = actual | {"candidate_plan": actual}
        with self.assertRaisesRegex(ValueError, '"finansal": 0.*"hepsi_eslesen": 0'):
            pairing(actual, companies(100), report)

    def test_partial_match_wrong_symbol_or_cik_stops(self):
        actual = companies()
        report = actual | {"candidate_plan": companies(1)}
        with self.assertRaisesRegex(ValueError, '"devam_plani": 99.*"hepsi_eslesen": 99'):
            pairing(actual, actual, report)

    def test_no_duplicate_or_99_company_acceptance(self):
        actual = companies(size=99)
        with self.assertRaisesRegex(ValueError, "Kohort"):
            pairing(actual, actual, actual | {"candidate_plan": actual})
        actual["companies"].append(actual["companies"][0])
        with self.assertRaisesRegex(ValueError, "yinelenen"):
            pairing(actual, actual, actual)

    def test_rebuild_and_no_state_written_for_invalid_binding(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            c, f, archive = root / "c.json", root / "f.json", root / "archive"
            archive.mkdir()
            data = companies()
            write(c, data)
            write(f, data)
            db = ResponseArchive(root / "temporary.sqlite")
            try:
                manifest = write_bundle(db, archive / "source-bundle")
            finally:
                db.close()
            report = data | {"candidate_plan": data, "source_bundle": manifest}
            write(archive / "report.json", report)
            write(archive / "financial-source-run.json", {"run_id": SOURCE_RUN})
            lock = dict(purpose="fresh100_same_run_score_handoff", source_run_id=SOURCE_RUN,
                        companies=100, cohort_match=True, candidate_sha256=digest(c),
                        financial_batch_sha256=digest(f), valuation_report_sha256=digest(archive / "report.json"),
                        valuation_source_manifest_sha256=digest(archive / "source-bundle/manifest.json"))
            write(archive / "cohort-handoff.json", lock)
            state = root / "state"
            built = bootstrap(c, f, archive, state, SOURCE_RUN)
            self.assertEqual(verify(c, f, state, SOURCE_RUN), built)
            self.assertEqual((state / "report.json").read_bytes(), (archive / "report.json").read_bytes())
            write(state / "financial-source-run.json", {"run_id": 3})
            with self.assertRaisesRegex(ValueError, "run kimliği"):
                verify(c, f, state, SOURCE_RUN)
            rejected = root / "rejected"
            write(f, companies(100))
            with self.assertRaisesRegex(ValueError, '"hepsi_eslesen": 0'):
                bootstrap(c, f, archive, rejected, SOURCE_RUN)
            self.assertFalse(rejected.exists())


class SelectionTests(unittest.TestCase):
    def fetch(self, bad=False):
        def get(url):
            if "workflows" in url:
                runs = [dict(id=i, head_branch="main", event="schedule", status="completed",
                             conclusion="success") for i in (3, 2, 1)]
                return dict(workflow_runs=runs, total_count=len(runs))
            if "/3/" in url:
                return dict(artifacts=[], total_count=0)
            if "/2/" in url:
                return dict(total_count=1, artifacts=[dict(id=20, name="valuation-source-state", expired=bad,
                    digest="sha256:" + "f" * 64, created_at="2026-12-08T09:17:00Z")])
            self.fail("Older checkpoint may never be read")
        return get

    def test_only_latest_published_checkpoint(self):
        self.assertEqual(select(9, fetch=self.fetch())["run_id"], 2)
        with self.assertRaisesRegex(ValueError, "eski duruma dönülmedi"):
            select(9, "1", fetch=self.fetch())

    def test_corrupt_latest_never_falls_back(self):
        with self.assertRaisesRegex(ValueError, "eski duruma dönülmedi"):
            select(9, fetch=self.fetch(bad=True))
