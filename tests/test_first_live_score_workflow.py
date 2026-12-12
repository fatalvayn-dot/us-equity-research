"""Live score workflow must use real source artifacts and original score engine."""
import json
import unittest
from pathlib import Path

FILE=Path(__file__).resolve().parents[1]/".github/workflows/first-live-score.yml"


class FirstLiveScoreWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text=FILE.read_text(encoding="utf-8")

    def test_live_source_handoff_and_main_guard(self):
        self.assertIn("workflow_run:",self.text)
        self.assertIn("'Canlı değerleme kaynakları'", self.text)
        self.assertIn("'Yeni farkli 100 ABD sirketi canli finansal ve degerleme taramasi'", self.text)
        triggers = self.text.split('    workflows:', 1)[1].split('\n', 1)[0]
        self.assertNotIn('Fresh100 aynı-kohort artifact kurtarma', triggers)
        self.assertIn("types: [completed]",self.text)
        self.assertIn("head_branch == 'main'",self.text)
        self.assertIn("head_repository.full_name == github.repository",self.text)
        self.assertIn("conclusion == 'success'",self.text)
        self.assertIn("cancel-in-progress: false",self.text)
        self.assertIn("name: valuation-source-state",self.text)
        self.assertIn("name: live-acceptance-state",self.text)
        self.assertIn("name: live-acceptance-evidence",self.text)

    def test_score_download_requires_the_latest_safe_valuation_run(self):
        selector = 'RUN=$(RESUME_RUN_INPUT="$RUN" python -m scripts.select_valuation_resume)'
        self.assertIn(selector, self.text)
        self.assertLess(self.text.index(selector),
                        self.text.index('echo "ready=true" >> "$GITHUB_OUTPUT"'))
        self.assertLess(self.text.index(selector),
                        self.text.index('name: Değerleme kaynak paketini indir'))

    def test_fresh100_trigger_is_same_run_only_and_not_rerunnable(self):
        self.assertIn("TRIGGER_WORKFLOW: ${{ github.event.workflow_run.name }}", self.text)
        self.assertIn("TRIGGER_ATTEMPT: ${{ github.event.workflow_run.run_attempt }}", self.text)
        self.assertIn('if [ "$TRIGGER_ATTEMPT" != "1" ]; then', self.text)
        self.assertIn("fresh100 veya kurtarma yeniden çalıştırması skor girdisi olamaz", self.text)
        self.assertIn('[ "$TRIGGER_WORKFLOW" = "Fresh100 aynı-kohort artifact kurtarma" ]', self.text)

    def test_financial_evidence_must_be_exactly_linked(self):
        self.assertIn("financial-source-run.json",self.text)
        self.assertIn("steps.financial.outputs.source_run",self.text)
        self.assertIn("prepare_first_score_plans.py",self.text)
        self.assertIn("--companyfacts-dir data/financial/companyfacts",self.text)
        self.assertIn("--cache-dir data/financial/companyfacts",self.text)
        self.assertIn("if 'recovered_from_artifact_id' in raw:", self.text)

    def test_run_provenance_is_written_after_successful_score_without_push_trigger(self):
        self.assertNotIn("  push:", self.text)
        self.assertLess(self.text.index("python scripts/build_current_scores.py"),
                        self.text.index("python -m scripts.write_score_run_provenance"))
        self.assertIn('--valuation-run "$VALUATION_RUN" --financial-run "$FINANCIAL_RUN"', self.text)
        self.assertIn("VALUATION_RUN: ${{ steps.select.outputs.valuation_run }}", self.text)
        self.assertIn("FINANCIAL_RUN: ${{ steps.financial.outputs.source_run }}", self.text)

    def test_comparison_plan_does_not_cap_eligible_companies(self):
        self.assertNotIn("--maximum ", self.text)
        self.assertIn("--report data/first-score-work/selection.json", self.text)

    def test_source_gap_trace_runs_only_after_successful_official_score(self):
        self.assertIn("name: Skor engellerini özgün değerleme kaynaklarına bağla",self.text)
        self.assertIn("if: steps.score.outcome == 'success'",self.text)
        self.assertIn("scripts/audit_score_valuation_gaps.py",self.text)
        self.assertIn("--valuation-report data/valuation/report.json",self.text)
        self.assertIn("--provenance data/first-score-work/run-provenance.json",self.text)
        self.assertIn('--score-run "$GITHUB_RUN_ID" --valuation-run "$VALUATION_RUN"',self.text)
        self.assertIn("--output data/first-score-work/score-valuation-gaps.json",self.text)
        self.assertLess(self.text.index("scripts/build_current_scores.py"),
                        self.text.index("scripts/audit_score_valuation_gaps.py"))
        self.assertLess(self.text.index("scripts/audit_score_valuation_gaps.py"),
                        self.text.index("audit=json.loads(gaps.read_text())"))

    def test_no_comparison_candidates_skip_collection_but_still_build_report(self):
        self.assertEqual(self.text.count("if: steps.plan.outputs.has_candidates == 'true'"), 2)
        self.assertIn("if: steps.plan.outputs.ready == 'true'\n        id: score", self.text)
        self.assertIn('if [ "$HAS_COMPARISON_CANDIDATES" = false ]; then', self.text)
        self.assertIn('generated_at=sys.argv[1], companies=[]', self.text)

    def test_normal_resolver_and_official_scoring_are_used(self):
        self.assertIn("research-batch",self.text)
        self.assertIn("build_current_scores.py",self.text)
        self.assertIn("--current data/first-score-work/current.json",self.text)
        self.assertIn("--prior data/first-score-work/prior.json",self.text)
        self.assertIn("--financial-sources data/financial-evidence/live-sources",self.text)
        self.assertIn("name: first-live-score-derived-research",self.text)
        self.assertIn("path: public-research.json",self.text)
        self.assertNotIn("path: data/first-score-work\n",self.text)
        self.assertIn("steps.score.outcome != 'success'",self.text)
        self.assertNotIn("git push",self.text)
        self.assertNotIn("mvp_accepted: true",self.text)


if __name__=="__main__":
    unittest.main()

