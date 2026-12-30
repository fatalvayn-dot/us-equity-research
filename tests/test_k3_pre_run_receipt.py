"""Offline receipt verification; never request provider or market data."""
import hashlib
import json
from datetime import date,timedelta,time
from pathlib import Path
import unittest
from equity_research import k3_backtest as k

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs/operations/K3_PRE_RUN_RECEIPT_DRAFT.md"

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")).hexdigest()

class K3PreRunReceiptTests(unittest.TestCase):
    def setUp(self):
        self.r=json.loads(DOC.read_text(encoding="utf-8").split("\x60\x60\x60json\n",1)[1].split("\n\x60\x60\x60",1)[0])
    def test_receipt_and_frozen_inputs(self):
        r=self.r
        self.assertFalse(r["real_run_authorized"])
        self.assertFalse(r["coverage_probe_authorized"])
        self.assertEqual(r["approval"],"required")
        self.assertEqual(r["receipt_sha256"],digest({a:b for a,b in r.items() if a!="receipt_sha256"}))
        for path,key in ((r["model_path"],"model_sha256"),(r["score_manifest_path"],"score_manifest_sha256"),(r["universe_path"],"universe_sha256")):
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),r[key])
        self.assertEqual(digest(r["policy_files"]),r["policy_sha256"])
        for row in r["policy_files"]:
            self.assertEqual(hashlib.sha256((ROOT/row["path"]).read_bytes()).hexdigest(),row["sha256"])
        self.assertEqual(digest(r["pit_matrix"]),r["pit_matrix_sha256"])
        self.assertEqual({row["name"]:row["weight_pct"] for row in r["pit_matrix"]},{"financial_strength":20,"valuation":20,"growth":20,"profitability":15,"cash_flow":15,"risk":10})
        self.assertFalse(r["pit_verified"])
        self.assertFalse(r["historical_universe_verified"])
    def test_calendar_formation_and_embargo(self):
        r=self.r;c=r["calendar"]
        start=date.fromisoformat(c["calendar_start"]);end=date.fromisoformat(c["calendar_end"])
        holidays=set(c["excluded_weekdays"])
        cal=tuple(d for i in range((end-start).days+1) if (d:=start+timedelta(days=i)).weekday()<5 and d.isoformat() not in holidays)
        self.assertEqual(len(cal),c["session_count"])
        self.assertEqual(digest([d.isoformat() for d in cal]),c["calendar_sha256"])
        spans=tuple(k.Span(x["name"],x["start"],x["stop"]) for x in c["spans"])
        self.assertTrue(all(b.start-a.stop==21 for a,b in zip(spans,spans[1:])))
        fs=k.formations(cal,spans,c["horizon_sessions"])
        self.assertEqual(digest([[x.partition,x.decision_index,x.entry_index,x.due_index,x.overlapping_previous] for x in fs]),c["formation_sha256"])
        self.assertEqual([sum(x.partition==s.name for x in fs) for s in spans],[35,21,21])
        self.assertEqual(c["horizon_sessions"],21)
        self.assertEqual(c["embargo_sessions"],21)
        self.assertEqual(c["cutoff_utc"],"14:00:00")
    def test_scope_measurement_does_not_authorize_backtest_or_prove_pit(self):
        r=self.r;s=r["source_scope"]
        self.assertEqual(s["feed"],"sip")
        self.assertEqual(s["account_plan"],"unknown")
        self.assertEqual(s["basic_sip_end_delay_minutes"],15)
        self.assertEqual(s["scope_symbols"],667)
        self.assertEqual(s["issuer_count"],666)
        self.assertIsNone(s["actual_coverage_pct"])
        self.assertTrue(all(x["coverage_pct"] is None for x in r["pit_matrix"]))
        e=r["coverage_probe"]["evidence"]
        self.assertTrue(r["coverage_probe"]["workflow_created"])
        self.assertEqual(r["coverage_probe"]["status"],"completed_one_time_counts_only")
        self.assertEqual(e["sec_annual"]+e["sec_quarterly"],e["sec_original_filings"])
        self.assertEqual(e["sec_acceptance_count"],e["sec_original_filings"])
        self.assertEqual(e["sip_completed"],s["scope_symbols"])
        self.assertEqual(e["sec_completed"],s["issuer_count"])
        self.assertEqual(e["spy_bar_count"],r["calendar"]["session_count"])
        self.assertIsNone(r["calendar"]["eligible_formation_months"])
        self.assertEqual(sum(x["count"] for x in r["calendar"]["spans"]),r["calendar"]["proposed_formation_months"])
        self.assertCountEqual([x["status"] for x in r["pit_matrix"]],["partial"]*5+["not_reproduced"])
        self.assertFalse(r["publication"]["raw_persistence"])
        self.assertFalse(r["publication"]["provider_response_persistence"])
        self.assertEqual(r["gates"]["current_status"],"BELIRSIZ_PILOT")
        self.assertEqual(r["statistics"]["null_algorithm"],k.NULL_ALGORITHM)
        self.assertEqual(r["statistics"]["null_count"],1000)
        self.assertEqual(r["statistics"]["roundtrip_cost_bps"],r["statistics"]["roundtrip_slippage_bps"]+r["statistics"]["roundtrip_other_cost_bps"])
