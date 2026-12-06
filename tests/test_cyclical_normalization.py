from datetime import date
from decimal import Decimal as D
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from equity_research.cyclical_normalization import FLAG, build_variants, matched_spearman, requires_review, validate_variants
from equity_research.fields import SPECS
from equity_research.sector_models import PROFIT_BANDS


class CyclicalNormalizationTests(TestCase):
    acc = '0000000012-26-000013'
    filed = date(2026, 9, 10)
    year = (date(2025, 9, 1), date(2026, 8, 31))
    fields = ('revenue', 'operating_income', 'operating_cash_flow', 'capital_expenditure')

    def setUp(self):
        # The original iXBRL parser has its own extensive isolated tests.
        # This fixture models reconciliation observations and lets each test
        # introduce source conflicts in either original or CompanyFacts data.
        def inspected(body, *, cik, concepts, period_start, period_end):
            fixture_values = {'2026-08-31': [100,80,50,20], '2025-08-31': [100,-10,10,8],
                              '2024-08-31': [100,20,30,10]}
            chosen = fixture_values[period_end.isoformat()]
            return {'concepts': [dict(status='exact_original_value',value=str(x)) for x in chosen]}
        shim = patch('equity_research.cyclical_normalization.inspect_concepts', side_effect=inspected)
        self.addCleanup(shim.stop)
        self.shim = shim.start()

    def case(self, competitors=3):
        facts = {}
        annual = SimpleNamespace(accession=self.acc, filed_on=self.filed, form='10-K',
                                 report_end=self.year[1], source_url='https://www.sec.gov/Archives/edgar/data/12/mu.htm')
        rows = {}
        base = [100, 80, 50, 20]
        old = [100, -10, 10, 8]
        prior = [100, 20, 30, 10]
        for j, field in enumerate(self.fields):
            spec = SPECS[field]
            facts[field] = SimpleNamespace(period_start=self.year[0], period_end=self.year[1], value=D(base[j]),
                                           currency='USD', field=field, accounting_definition=spec.accounting_definition, issuer_id='0000000012')
            values = []
            for offset, numbers in enumerate([base, old, prior][:competitors]):
                values.append({"accn": self.acc,"filed":self.filed.isoformat(),"form":"10-K",
                               "start":f"{2025-offset}-09-01","end":f"{2026-offset}-08-31","val":numbers[j]})
            rows[spec.tag] = {"units": {"USD": values}}
        data = {'facts':{'us-gaap':rows}}
        points = {'financial_strength':D(20),'valuation':D(20),'growth':D(20),
                  'profitability':D(15),'cash_flow':D(15),'risk':D(7)}
        kwargs = dict(annual=annual, revenue=facts['revenue'], operating_income=facts['operating_income'],
                      operating_cash_flow=facts['operating_cash_flow'], capex=facts['capital_expenditure'],
                      reported_points=points, profit_bands=PROFIT_BANDS['semiconductors_v1'],
                      stressed_capitalization=D(320), source_sha256='a'*64, original_body=b'original annual fixture')
        return data,kwargs

    def test_exact_years_and_rescore(self):
        payload,k = self.case()
        v=build_variants(payload,**k)
        assert validate_variants(v,97) is v
        normalized=v['normalized']
        self.assertEqual(D(normalized['operating_margin']),D('.30'))
        self.assertAlmostEqual(D(normalized['fcf_margin']),D('.52')/3)
        self.assertEqual(normalized['components']['valuation'],'10')
        self.assertEqual(normalized['components']['cash_flow'],'10')
        self.assertEqual(normalized['components']['growth'],'20')
        self.assertEqual(normalized['score'],'82')
        self.assertEqual(len(normalized['fiscal_periods']),3)

    def test_collision_wrong_scope_or_missing_third_year(self):
        for reason in ('collision','dimension','partial_history'):
            p,k = self.case(2 if reason=='partial_history' else 3)
            group = p['facts']['us-gaap'][SPECS['capital_expenditure'].tag]['units']['USD']
            if reason=='collision':
                group.append({**group[-1], 'val':13})
            elif reason=='dimension':
                group[-1]['segment']='Not consolidated'
            with self.subTest(reason=reason):
                v=build_variants(p,**k)
                self.assertEqual(v['reason'],'fewer_than_three_contiguous_exact_annual_years')
                self.assertEqual(v['available_full_years'],2)
                self.assertTrue(requires_review({'risk_flags':[FLAG],'score':97,'score_variants':v},
                                                {'decision_label':'YATIRIMA UYGUN','decision_category':'watch'}))
        self.assertFalse(requires_review({'risk_flags':[FLAG]}, {'decision_label':'İZLE','decision_category':'watch'}))

    def test_requires_valuation_in_trusted_score_row_and_same_reported_total(self):
        p,k = self.case()
        v=build_variants(p,**k)
        source={'risk_flags':[FLAG],'score':97,'score_variants':v}
        self.assertFalse(requires_review(source,{'decision_category':'buy'},decision_date='2026-12-07'))
        self.assertTrue(requires_review(source,{'decision_category':'buy'},decision_date='2026-09-10'))
        self.assertTrue(requires_review({'risk_flags':[FLAG],'score':97},
                                        {'decision_category':'buy','score_variants':v}))
        self.assertTrue(requires_review({**source,'score':96},{'decision_category':'buy'}))

    def test_matched_rankings_same_pairs_and_no_duplicate_samples(self):
        p,k = self.case()
        source=[]
        for i in range(1,4):
            v=build_variants(p,**k)
            v['reported']['score']=str(91+i)
            v['normalized']['components']['risk']=str(10-i)
            v['normalized']['score']=str(85-i)
            source.append({'issuer_id':f'{i:010d}','symbol':str(i), 'score':91+i,
                           'risk_flags':[FLAG],'score_variants':v})
        immature=matched_spearman(source,lambda x:self.fail('future data request'),mature=False)
        self.assertEqual(immature['pending_price'],3)
        mature=matched_spearman(source+[source[-1]],lambda x:{'return_value':D(x)/10},mature=True)
        self.assertEqual(mature['paired_issuers'],3)
        self.assertEqual(mature['reported_spearman'],'1')
        self.assertEqual(mature['normalized_spearman'],'-1')
        self.assertEqual(mature['delta_normalized_minus_reported'],'-2')

    def test_original_history_conflict_is_not_usable(self):
        p,k = self.case()
        self.shim.side_effect = None
        self.shim.return_value = {'concepts': [dict(status='dimensional_only', value=None)] * 4}
        v=build_variants(p,**k)
        self.assertIsNone(v['normalized'])
        self.assertEqual(v['reason'],'original_filing_does_not_reconcile_three_full_years')
