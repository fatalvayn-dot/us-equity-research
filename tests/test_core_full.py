import json
import unittest
from dataclasses import replace

from equity_research.core_full import POLICY
from equity_research.scoring import V3_MODEL_VERSION, build_score_report, render_score_markdown
from equity_research.score_html import render_score_html
from test_scoring import ASOF, companyfacts, comparisons, financial, history, metadata
from test_valuation import filing, identity, price


def make_meta(sic='3841', entity='operating', *, hazard=None, with_items=True):
    result = metadata(sic=sic, entity=entity)
    obj = json.loads(result.body)
    recent = obj["filings"]["recent"]
    if hazard:
        form, codes = hazard
        for key, val in dict(accessionNumber='0000320193-26-000008', form=form,
                             filingDate='2026-10-12', reportDate='2026-09-30',
                             primaryDocument='report.htm', acceptanceDateTime='2026-10-12T16:00:00Z').items():
            recent[key].append(val)
    if with_items:
        recent["items"] = [""] * len(recent["form"])
        if hazard:
            recent["items"][-1] = codes
    return replace(result, body=json.dumps(obj).encode())


def build(*, b=None, meta=None, hist=True, quote=True, opt=True, provider_history=None, cf=None):
    b = financial() if b is None else b
    cur, prev = comparisons(b)
    responses = [companyfacts() if cf is None else cf, meta if meta is not None else make_meta(), filing(), identity()]
    if quote:
        responses.append(price())
    if hist:
        responses.append(provider_history or history())
    return build_score_report(b, cur, prev, responses, as_of=ASOF, model_version=V3_MODEL_VERSION, core_research=opt)


class CoreFullTests(unittest.TestCase):
    def test_explicit_only_and_distinct_research_rank(self):
        old = build(opt=False)
        self.assertEqual(old['companies'][0]['blockers'], ['specialized_or_unmodeled_sector'])
        self.assertNotIn('core_policy', old)
        report = build()
        company, = report['companies']
        self.assertEqual(report['core_policy'], POLICY)
        self.assertEqual(report['ranking'], [])
        self.assertEqual(report['summary']['full_score_companies'], 0)
        self.assertEqual(report['core_ranking'][0]['symbol'], 'AAPL')
        self.assertEqual(company['score_type'], 'core_full')
        self.assertEqual(company['confidence'], 'medium')
        self.assertEqual(company['observed_component_count'], 6)
        self.assertIn('no_sector_model', company['risk_flags'])
        self.assertFalse(company['ranking_eligible'])
        self.assertFalse(company['decision_eligible'])
        self.assertFalse(company['model_scope_eligible'])
        self.assertFalse(company['investment_approved'])
        self.assertFalse(company['approved_for_live'])
        for render in (render_score_markdown, render_score_html):
            body = render(report)
            self.assertIn('Çekirdek-tam (ayrı araştırma sırası, karar dışı)', body)
            self.assertIn('no_sector_model', body)

    def test_existing_sector_model_keeps_same_score_and_primary_ranking(self):
        opt = build(meta=make_meta('3571'))
        original = build(meta=make_meta('3571'), opt=False)
        self.assertEqual(opt['ranking'], original['ranking'])
        self.assertEqual(opt['core_ranking'], [])
        self.assertEqual(opt['companies'][0]['score_type'], 'full')

    def test_existing_inputs_cannot_be_skipped(self):
        for result, reason in (
            (build(quote=False), 'valuation_source_evidence_required'),
            (build(hist=False), 'market_history_required'),
            (build(provider_history=history(split=True)), 'split_since_disclosed_count_requires_review'),
            (build(provider_history=history(volume=1)), 'insufficient_observed_trading_liquidity'),
            (build(b=financial(net_income=None)), 'complete_financial_review_required'),
            (build(b=financial(assets='200')), 'critical_financial_review'),
            (build(cf=companyfacts(operating_income=999)), 'source_period_definition_class_or_market_contract_failed'),
        ):
            with self.subTest(reason=reason):
                self.assertIn(reason, result['companies'][0]['blockers'])
                self.assertEqual(result['core_ranking'], [])

    def test_industry_and_filing_risk_guards_fail_closed(self):
        for meta, reason in (
            (make_meta('2085'), 'alcohol_activity_confirmed_by_specific_sec_sic'),
            (make_meta('6021'), 'bank_or_insurance_policy'),
            (make_meta('6798'), 'specialized_or_unmodeled_sector'),
            (make_meta(entity='other'), 'specialized_or_unmodeled_sector'),
            (make_meta(hazard=('8-K', '1.03,9.01')), 'core_critical_filing_risk'),
            (make_meta(hazard=('8-K', '4.02,9.01')), 'core_critical_filing_risk'),
            (make_meta(hazard=('NT 10-Q', '')), 'core_late_filing_notice_requires_review'),
            (make_meta(with_items=False), 'core_qualitative_screen_evidence_unavailable'),
        ):
            with self.subTest(reason=reason):
                r = build(meta=meta)
                self.assertIn(reason, r['companies'][0]['blockers'])
                self.assertEqual(r['core_ranking'], [])


class CoreFullPriorityTests(unittest.TestCase):
    def test_weighted_priority_and_holds_reproduce_exact_archive(self):
        import contextlib
        import gzip
        import io
        from pathlib import Path
        from scripts.audit_core_full_priority import main

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main()
        report = json.loads(out.getvalue())
        archive = gzip.decompress(Path(
            "docs/evidence/us-core-full-priority-round11-2026-12-06.json.gz").read_bytes())
        self.assertEqual(report, json.loads(archive))
        self.assertEqual((report['scored'], report['rankable'], report['first_quintile_size']), (666, 549, 110))
        self.assertEqual([r['sic'] for r in report['SIC_priority'][:3]], ['7374','3841','8731'])
        self.assertEqual(report['residual_review']['remaining_core_holds_primary'], {'diğer':2,'fiyat_geçmişi':1})
        self.assertEqual(report['core_full_actual_promotions'], 0)
