"""Offline K3 coverage contract. All provider fixtures are invented metadata."""
from datetime import date,datetime,timezone
from pathlib import Path
import json
import unittest
from unittest.mock import patch

from scripts import k3_coverage_probe as k

def page(days,token=None):
    return {"bars":{"TEST":[{"t":d+"T05:00:00Z","ignored_payload":"synthetic-canary"} for d in days]},"next_page_token":token}

def filings(forms,dates,acceptance,ids=None):
    return {"form":forms,"filingDate":dates,"acceptanceDateTime":acceptance,
            "accessionNumber":ids or [f"0000000001-20-{i+1:06d}" for i in range(len(forms))]}

class CoverageProbeTests(unittest.TestCase):
    def test_market_pagination_count_dates_and_no_payload(self):
        pages=iter([page(["2020-01-02"],"synthetic-token"),page(["2020-01-03"])])
        result=k.market_batch(["TEST"],lambda q:next(pages))
        self.assertEqual(result["TEST"],{"status":"complete","bar_count":2,"first_session":"2020-01-02","last_session":"2020-01-03","error_code":None})
        self.assertNotIn("synthetic",json.dumps(result))
    def test_market_incomplete_never_becomes_zero_or_partial_count(self):
        pages=iter([page(["2020-01-02"],"synthetic-token"),page(["2020-01-02"])])
        with self.assertRaises(k.ProbeError):k.market_batch(["TEST"],lambda q:next(pages))
        self.assertIsNone(k.market_failure("invalid_metadata")["bar_count"])
        self.assertEqual(k.market_batch(["TEST"],lambda q:{"bars":{},"next_page_token":None})["TEST"]["bar_count"],0)
    def test_repeated_token_and_unexpected_symbol_fail(self):
        with self.assertRaises(k.ProbeError):k.market_batch(["TEST"],lambda q:page([],"same"))
        with self.assertRaises(k.ProbeError):k.market_batch(["TEST"],lambda q:{"bars":{"OTHER":[]},"next_page_token":None})
        with self.assertRaises(k.ProbeError):k.market_batch(["TEST"],lambda q:{"bars":{}})
    def test_sec_older_pages_and_acceptance_denominator(self):
        a=filings(["10-K","10-Q/A","10-Q"],["2020-03-02","2020-05-04","2020-08-03"],
                  ["2020-03-02T16:00:00Z","","2020-08-03"])
        b=filings(["10-Q","8-K","10-K"],["2019-05-01","2019-06-01","2018-12-01"],
                  ["2019-05-01T16:00:00-04:00","",""],["0000000001-19-000001","0000000001-19-000002","0000000001-18-000003"])
        root={"cik":1,"filings":{"recent":a,"files":[{"name":"CIK0000000001-submissions-001.json","filingFrom":"2018-01-01","filingTo":"2019-12-31"}]}}
        seen=[]
        def request(name):
            seen.append(name)
            return root if len(seen)==1 else b
        out=k.sec_issuer("0000000001",request)
        self.assertEqual(len(seen),2)
        self.assertEqual(out["filing_count"],3)
        self.assertEqual(out["annual_count"],1)
        self.assertEqual(out["quarterly_count"],2)
        self.assertEqual(out["amendment_count"],1)
        self.assertEqual(out["acceptance_count"],2)
        self.assertAlmostEqual(out["acceptance_pct"],66.666667)
    def test_sec_missing_acceptance_column_is_missing_not_false_complete_timestamp(self):
        a=filings(["10-K"],["2020-03-02"],[""])
        del a["acceptanceDateTime"]
        out=k.sec_issuer("0000000001",lambda _:{"cik":"1","filings":{"recent":a,"files":[]}})
        self.assertEqual(out["filing_count"],1)
        self.assertEqual(out["acceptance_count"],0)
        self.assertEqual(out["acceptance_pct"],0)
    def test_sec_conflicting_duplicate_and_unsafe_older_reference_fail(self):
        a=filings(["10-K"],["2020-03-02"],[""])
        b=filings(["10-Q"],["2020-03-02"],[""])
        for filename in ("CIK0000000001-submissions-001.json","../untrusted.json"):
            root={"cik":1,"filings":{"recent":a,"files":[{"name":filename,"filingFrom":"2019-01-01","filingTo":"2020-12-31"}]}}
            with self.assertRaises(k.ProbeError):k.sec_issuer("0000000001",lambda n:root if n=="CIK0000000001.json" else b)
    def test_projection_strict_and_benchmark_not_in_sec_denominator(self):
        roster={"TEST":"0000000001","SPY":None}
        market={"TEST":k.market_failure("access_denied"),"SPY":k.market_batch(["SPY"],lambda q:{"bars":{},"next_page_token":None})["SPY"]}
        sec={"TEST":k.sec_failure("transport_error"),"SPY":k.sec_failure(None)}
        out=k.build_report(roster,market,sec)
        self.assertEqual(out["summary"]["issuer_count"],1)
        self.assertEqual(out["summary"]["sec_complete_count"],0)
        self.assertEqual(out["summary"]["market_complete_count"],1)
        self.assertFalse(out["real_run_authorized"])
        self.assertIsNone(out["summary"]["sec_acceptance_pct"])
        self.assertNotIn("synthetic-canary",k.serialize_report(out,roster))
        bad=json.loads(json.dumps(out))
        bad["rows"][0]["market"]["unexpected"]="canary"
        with self.assertRaises(k.ProbeError):k.serialize_report(bad,roster)
        bad=json.loads(json.dumps(out))
        bad["rows"][0]["sec"]["error_code"]="provider prose"
        with self.assertRaises(k.ProbeError):k.serialize_report(bad,roster)
    def test_roster_exact_frozen_identity(self):
        roster=k.load_roster()
        self.assertEqual(len(roster),667)
        self.assertEqual(sum(v is not None for v in roster.values()),666)
        self.assertIsNone(roster["SPY"])
    def test_fixed_scope_and_manual_workflow_only(self):
        self.assertEqual(k.START.isoformat(),"2019-01-01")
        self.assertEqual(k.END.isoformat(),"2026-12-16")
        query=k.market_query(["TEST"],None)
        self.assertEqual(query["feed"],"sip")
        self.assertEqual(query["timeframe"],"1Day")
        self.assertEqual(query["adjustment"],"raw")
        path=Path(__file__).resolve().parents[1]/".github/workflows/k3-coverage-probe.yml"
        content=path.read_text()
        self.assertIn("  workflow_dispatch:",content)
        self.assertIn("permissions:\n  contents: read\n",content)
        self.assertNotIn("  schedule:",content)
        self.assertNotIn("  push:",content)
        self.assertNotIn("  pull_request:",content)
        self.assertNotIn("contents: write",content)
        self.assertIn("persist-credentials: false",content)
        self.assertIn("python -m scripts.k3_coverage_probe",content)
    def test_providers_fail_closed_without_payload(self):
        with patch("scripts.k3_coverage_probe.urlopen_safe",side_effect=RuntimeError("synthetic-canary")):
            request=k.MemoryClient("alpaca",{"User-Agent":"offline"},deadline=k.monotonic()+30)
            with self.assertRaises(k.ProbeError) as e:request("https://data.alpaca.markets/v2/stocks/bars")
            self.assertEqual(str(e.exception),"transport_error")

if __name__=="__main__":unittest.main()
