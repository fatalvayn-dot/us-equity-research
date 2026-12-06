from datetime import date, timedelta
from decimal import Decimal as D
import json
from types import SimpleNamespace
import unittest

from equity_research.forward_valuation import RISK_CHECKS, annual_cells, gate, market_check, ratios
from equity_research.policy import SCORE_WEIGHTS
from scripts.forward_alpaca import collect_bars
from scripts import us_forward_valuation_v2 as lane


class ForwardValuation(unittest.TestCase):
    def test_valuation_outputs_allowlist_and_negative_earnings(self):
        fields = dict(revenue=D(1000), net_income=D(-20), operating_cash_flow=D(70),
                      capital_expenditure=D(20), cash=D(100), debt_current=D(20), debt_noncurrent=D(180))
        got = ratios(D("23.3"), D(100), fields)
        self.assertEqual(got, dict(fcf_yield_pct="2.15", price_to_earnings=None, price_to_sales="2.33",
                                   enterprise_value_to_sales="2.43", enterprise_value_to_fcf="48.60"))
        self.assertNotIn("23.3", json.dumps(got))
        del fields["debt_current"]
        self.assertIsNone(ratios(D("23.3"), D(100), fields)["enterprise_value_to_sales"])

    def test_gate_cannot_turn_preliminary_or_unknown_risk_into_full(self):
        clean = dict.fromkeys(RISK_CHECKS, "clear")
        params = dict(valuation_ok=True, financial_missing=[], sic="3674", component_scores=dict(SCORE_WEIGHTS))
        self.assertEqual(gate(**params,risk_states=clean)["score"], "100")
        self.assertEqual(gate(**params,risk_states={})["status"], "review_pending")
        self.assertEqual(gate(**params,risk_states=clean | {"share_classes":"flagged"})["status"], "review_pending")
        self.assertEqual(gate(**(params | {"component_scores":{"valuation":20}}),risk_states=clean)["status"], "blocked")

    def test_matching_latest_annual_usd_accession_only(self):
        annual = SimpleNamespace(accession="0000000001-26-000123", form="10-K", filed_on=date(2026,2,1),
                                 report_end=date(2025,12,31))
        good = dict(accn=annual.accession, form=annual.form, filed=str(annual.filed_on),
                    start="2025-01-01", end=str(annual.report_end), val=12)
        cases = [dict(good,val=1,segment="US"), dict(good,val=2,start="2025-10-01"),
                 dict(good,val=3,accn="0000000001-26-000124")]
        rows = [good, *cases]
        payload = {"facts":{"us-gaap":{"RevenueFromContractWithCustomerExcludingAssessedTax":
                   {"units":{"USD":rows,"CAD":[dict(good,val=50)]}}}}}
        self.assertEqual(annual_cells(payload, annual)[0]["revenue"], D(12))
        rows.append(dict(good,val=13))
        self.assertEqual(annual_cells(payload, annual)[1]["revenue"], "conflicting_annual_cells")

    def test_market_checks_exact_session_volume_and_splits(self):
        days = [(date(2026,1,1)+timedelta(days=i)).isoformat() for i in range(251)]
        raw = dict.fromkeys(days,(100,100_000))
        adjusted = dict.fromkeys(days,98)
        split = dict.fromkeys(days,100)
        inputs = ("ABC",days[-1],date.fromisoformat(days[-50]),raw,split,adjusted,adjusted,())
        self.assertEqual(market_check(*inputs),(None,D(100)))
        split[days[-40]] = 50
        self.assertEqual(market_check(*inputs)[0],"split_since_disclosed_count_requires_review")
        self.assertEqual(market_check(*inputs[:-1],({"ABC":"ALPACA_HTTP_429"},))[0],"ALPACA_HTTP_429")

    def test_request_uses_raw_and_sip_and_volume_is_never_rounded(self):
        from datetime import datetime, timezone
        seen = []
        def fetch(query, headers, timeout):
            seen.append(query.copy())
            return {"bars":{"ABC":[{"t":"2026-12-04T05:00:00Z","v":456,"c":12.34}]}}
        rows,errors,_,_ = collect_bars(["ABC"],"2026-12-04",request=fetch,include_volume=True,adjustment="raw",
            clock=lambda:datetime(2026,12,6,tzinfo=timezone.utc),pause=lambda _:None,credentials=("a","b"))
        self.assertEqual(seen[0]["feed"],"sip")
        self.assertEqual(seen[0]["adjustment"],"raw")
        self.assertEqual(rows["ABC"]["2026-12-04"],(12.34,456))
        self.assertFalse(errors)

    def test_previous_analyst_totals_are_reference_not_automated_inputs(self):
        self.assertEqual(len(lane.PRIOR_SCORES),5)
        self.assertEqual(len(lane.PRIOR_CROSSCHECK_FCF_YIELD_PCT),5)
        self.assertFalse(set(lane.PRIOR_SCORES) & set(lane.PRIOR_CROSSCHECK_FCF_YIELD_PCT))
