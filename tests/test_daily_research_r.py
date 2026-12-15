import copy
import unittest
from datetime import datetime, timezone
from scripts import daily_research_r as m

def row(symbol, score, confidence="Orta", coverage=80, when="2026-12-12T12:00:00Z"):
    return dict(symbol=symbol, issuer_id="0001045810" if symbol=="NVDA" else "0000000001",
                score=score, confidence=confidence, coverage_pct=coverage, component_count=4,
                very_low=False, ranking_eligible=True, decision_eligible=False,
                reasons=["financial_review_pending","valuation_missing"], run_started_at=when,
                session="2026-12-11", model="fresh100-common-core-preliminary-v3", run_id=1)

class ReportTests(unittest.TestCase):
    def test_latest_attempt_not_stale_success(self):
        old=row("AAA",90)
        new={**old,"score":None,"run_started_at":"2026-12-13T12:00:00Z","run_id":2}
        self.assertIsNone(m.latest([{"rows":[old,new]}])["0000000001"]["score"])
    def test_threshold_and_risk_downgrade_only_report(self):
        a=row("NVDA",90,"Yüksek")
        b=m.project(a,[],m.NVDA_RECEIPT,"confirmed")
        self.assertEqual(a["confidence"],"Yüksek")
        self.assertEqual(b["confidence"],"Orta")
        self.assertIn("SEC_MATERIAL_WEAKNESS_ACTIVE",b["risks"])
        self.assertEqual(b["al"],m.NO_BUY)
        self.assertIsNone(b["distance_pct"])
        self.assertTrue(m.eligible(b))
        self.assertFalse(m.eligible(m.project(row("NVDA",90,"Orta"),[],m.NVDA_RECEIPT,"confirmed")))
        self.assertFalse(m.eligible(m.project(row("AAA",90,coverage=59),[],None,"unknown")))
    def test_actual_item_not_toc_or_risk_factor(self):
        html="<p>Item 4. Controls and Procedures</p><p>Part II. Other Information</p><p>Item 4. Controls and Procedures</p><p>Our disclosure controls were not effective due to the material weaknesses in our internal control over financial reporting.</p><p>Part II. Other Information</p>"
        self.assertTrue(m.active_weakness(html,"10-Q"))
        self.assertTrue(m.active_weakness("<p>Item 4. Controls and Procedures</p><p>Our controls were ineffective due to a material weakness.</p><p>Part II. Other Information</p>","10-Q"))
        self.assertFalse(m.active_weakness("<p>Item 4. Controls and Procedures</p><p>No material weaknesses were identified.</p><p>Part II. Other Information</p><p>We might identify material weaknesses and controls may be ineffective.</p>","10-Q"))
        self.assertFalse(m.active_weakness("<p>Item 9A. Controls and Procedures</p><p>Previously identified material weaknesses have been fully remediated. Controls were not effective last year.</p><p>Item 9B. Other Information</p>","10-K"))
        self.assertFalse(m.active_weakness("<p>Item 4. Controls and Procedures</p><p>We may identify material weaknesses in future.</p><p>Part II. Other Information</p>","10-Q"))
    def test_publication_guard(self):
        p=m.project(row("NVDA",90,"Yüksek"),[],m.NVDA_RECEIPT,"confirmed")
        m.validate_candidate(p)
        for key in ("price","target_price","volume","market_cap","provider_response","absolute_price"):
            with self.assertRaises(ValueError):m.validate_candidate({**p,key:12.34})
        for patch in ({"reasons":["USD 12.34"]},{"distance_pct":34},{"al":"AL"},{"filings":[{"title":"price 12.34"}]}):
            with self.assertRaises(ValueError):m.validate_candidate({**p,**patch})
    def test_report_ranking_and_missing_coverage(self):
        data={str(i):{**row("X"+str(i),float(i)), "issuer_id":str(i).zfill(10)} for i in range(1,25)}
        now=datetime(2026,12,13,tzinfo=timezone.utc)
        report=m.build(data,lambda r:([],None,"unknown"),now,universe_count=666)
        self.assertEqual(len(report["candidates"]),20)
        self.assertEqual(report["candidates"][0]["symbol"],"X24")
        self.assertEqual(report["unobserved"],642)
        md=m.render(report)
        self.assertIn("hesaplanmadı",md)
        self.assertIn("AL YOK",md)
    def test_workflow_is_read_only(self):
        from pathlib import Path
        y=Path(".github/workflows/daily-research-r.yml").read_text()
        self.assertNotIn("  schedule:",y)
        self.assertNotIn("  workflow_run:",y)
        self.assertIn("workflow_dispatch:",y)
        self.assertIn("python -m scripts.k2_orchestrator guard",y)
        self.assertIn("K2_STAGE: ${{ inputs.stage }}",y)
        parent=Path(".github/workflows/k2-orchestrator.yml").read_text()
        self.assertIn("cron: '11 6 * * 1-5'",parent)
        self.assertNotIn("contents: write",y)
        self.assertIn("retention-days: 7",y)

if __name__=="__main__":unittest.main()
