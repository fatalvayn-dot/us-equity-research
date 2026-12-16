"""K3 contract tests: invented fixtures only; no provider or real market data."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json
import math
import unittest
from unittest.mock import patch

from equity_research import k3_backtest as k

UTC=timezone.utc

def calendar():
    # Deliberately synthetic weekday calendar, not an exchange calendar.
    start=date(2020,1,1)
    return tuple(d for i in range(1600) if (d:=start+timedelta(days=i)).weekday()<5)

def cutoff(d):
    return datetime(d.year,d.month,d.day,16,tzinfo=UTC)

def filing(published, accepted=None, accession="0000000001-20-000001"):
    return k.Filing("0000000001",accession,"10-K",date(2019,12,31),published,accepted,"a"*64)

class K3PointInTimeTests(unittest.TestCase):
    def test_timestamp_and_date_only_are_distinct(self):
        cal=calendar()
        d=cal[3]
        known=filing(d,cutoff(d)-timedelta(seconds=1))
        unknown=filing(d)
        self.assertTrue(k.filing_available(known,cutoff(d),cal))
        self.assertFalse(k.filing_available(unknown,cutoff(d),cal))
        self.assertTrue(k.filing_available(unknown,cutoff(cal[4]),cal))
        after=filing(d,cutoff(d)+timedelta(seconds=1))
        self.assertFalse(k.filing_available(after,cutoff(d),cal))
        self.assertTrue(k.filing_available(after,cutoff(cal[4]),cal))

    def test_latest_filing_never_backdates_restatement(self):
        cal=calendar()
        a=filing(cal[2],cutoff(cal[2]))
        b=filing(cal[6],cutoff(cal[6]),"0000000001-20-000002")
        self.assertEqual(k.latest_filing([b,a],"0000000001",a.period_end,cutoff(cal[4]),cal),a)
        self.assertEqual(k.latest_filing([a,b],"0000000001",a.period_end,cutoff(cal[7]),cal),b)

    def test_invalid_identity_or_timezone_rejected(self):
        with self.assertRaises(ValueError):
            k.filing_available(filing(calendar()[3],datetime(2020,1,6,12)),cutoff(calendar()[3]),calendar())
        with self.assertRaises(ValueError):
            k.filing_available(filing(calendar()[3],accession="bad"),cutoff(calendar()[3]),calendar())

    def test_audit_cannot_treat_unproven_component_as_complete(self):
        a=k.Component("fundamental","v1","SEC","acceptance","original","verified",None,10,10)
        b=k.Component("technical","v1","synthetic","decision","original","partial","missing_history",5,10)
        self.assertTrue(k.component_audit(("fundamental",),(a,)))
        self.assertFalse(k.component_audit(("fundamental","technical"),(a,b)))
        self.assertFalse(k.component_audit(("fundamental","technical"),(a,)))
        with self.assertRaises(ValueError):k.component_audit(("fundamental",),(a,a))

class K3SplitTests(unittest.TestCase):
    def test_embargo_and_windows_stay_within_each_partition(self):
        cal=calendar()
        ranges=(k.Span("development",0,260),k.Span("validation",281,430),k.Span("test",451,900))
        result=k.formations(cal,ranges,21)
        self.assertEqual(set(x.partition for x in result),{"development","validation","test"})
        for x in result:
            s=next(s for s in ranges if s.name==x.partition)
            self.assertTrue(s.start<=x.decision_index<x.entry_index<x.due_index<s.stop)
            self.assertEqual(x.due_index-x.entry_index,21)
            self.assertEqual(cal[x.decision_index].day<=7,True)
            self.assertTrue(x.decision_index==0 or cal[x.decision_index-1].month!=cal[x.decision_index].month)
        self.assertEqual(len({(cal[x.decision_index].year,cal[x.decision_index].month) for x in result}),len(result))

    def test_longer_horizon_requires_longer_embargo(self):
        cal=calendar()
        ranges=(k.Span("development",0,260),k.Span("validation",281,430),k.Span("test",451,900))
        with self.assertRaises(ValueError):k.formations(cal,ranges,22)
        with self.assertRaises(ValueError):k.formations(cal[::-1],ranges,21)
        with self.assertRaises(ValueError):k.formations(cal,(ranges[1],ranges[0],ranges[2]),21)

    def test_month_is_not_substituted_at_split_boundary(self):
        cal=calendar()
        ranges=(k.Span("development",1,260),k.Span("validation",281,430),k.Span("test",451,900))
        result=k.formations(cal,ranges,21)
        self.assertNotIn((2020,1),{(cal[x.decision_index].year,cal[x.decision_index].month) for x in result})

class K3NullTests(unittest.TestCase):
    def test_null_draws_are_deterministic_unique_within_and_order_independent(self):
        pool=tuple("S"+str(i) for i in range(35))
        d=date(2020,1,2)
        a=k.null_portfolios(pool,d,123)
        self.assertEqual(len(a),1000)
        self.assertTrue(all(len(x)==5 and len(set(x))==5 and set(x)<=set(pool) for x in a))
        self.assertEqual(a,k.null_portfolios(pool[::-1],d,123))
        self.assertNotEqual(a,k.null_portfolios(pool,d,124))
        self.assertNotEqual(a,k.null_portfolios(pool,date(2020,2,3),123))
        with self.assertRaises(ValueError):k.null_portfolios(pool[:4],d,123)
        with self.assertRaises(ValueError):k.null_portfolios(pool+(pool[0],),d,123)

    def test_economic_comparison_does_not_drop_missing_historical_members(self):
        pool=tuple("S"+str(i) for i in range(35))
        scores={s:float(i) for i,s in enumerate(pool)}
        net={s:float(i)/10 for i,s in enumerate(pool)}
        a=k.compare_null(pool,scores,net,date(2020,1,2),123,1.0)
        self.assertEqual(a["null_count"],1000)
        self.assertEqual(a["observed_count"],35)
        self.assertGreater(a["top5_net_pct"],a["null_median_pct"])
        self.assertGreaterEqual(a["tail_probability"],1/1001)
        self.assertLessEqual(a["tail_probability"],1)
        self.assertAlmostEqual(a["benchmark_excess_pp"],a["top5_net_pct"]-1)
        net[pool[0]]=None
        b=k.compare_null(pool,scores,net,date(2020,1,2),123,1.0)
        self.assertEqual(b["reason"],"missing_outcome")
        self.assertEqual(b["observed_count"],34)
        self.assertIsNone(b["top5_net_pct"])
        self.assertEqual(b["null_count"],0)

class K3StatisticsTests(unittest.TestCase):
    def test_spearman_ties_and_constant_series(self):
        self.assertAlmostEqual(k.spearman([1,2,2,4],[4,2,2,1]),-1)
        self.assertAlmostEqual(k.spearman([1,2,3],[1,3,2]),.5)
        self.assertIsNone(k.spearman([1,1,1],[1,2,3]))
        self.assertIsNone(k.spearman([1,2],[1,2]))

    def test_cross_section_coverage_does_not_hide_missing_rows(self):
        pool=tuple("S"+str(i) for i in range(40))
        scores={s:float(i) for i,s in enumerate(pool)}
        net={s:float(i) for i,s in enumerate(pool)}
        for s in pool[:9]:net[s]=None
        out=k.monthly_ic(pool,scores,net)
        self.assertEqual(out["matched"],31)
        self.assertEqual(out["reason"],"insufficient_coverage")
        self.assertIsNone(out["ic"])
        net[pool[0]]=0.0
        self.assertAlmostEqual(k.monthly_ic(pool,scores,net)["ic"],1)

    def test_monthly_standard_error_and_t_interval(self):
        months=[("2020-01",.1),("2020-02",.2),("2020-03",.3)]
        result=k.ic_summary(months,1)
        self.assertEqual(result["valid_months"],3)
        self.assertAlmostEqual(result["mean_ic"],.2)
        self.assertAlmostEqual(result["sample_std"],.1)
        self.assertAlmostEqual(result["se"],.1/math.sqrt(3))
        self.assertAlmostEqual(k.t_critical_95(2),4.3026527297,places=7)
        self.assertAlmostEqual(k.t_critical_95(35),2.030107928,places=7)
        self.assertAlmostEqual(result["ci_low"],.2-4.3026527297*.1/math.sqrt(3),places=7)
        self.assertIsNotNone(result["hac_se"])

    def test_missing_month_is_not_silently_compressed(self):
        with self.assertRaises(ValueError):k.ic_summary([("2020-01",.1),("2020-03",.3)],1)
        result=k.ic_summary([("2020-01",.1),("2020-02",None),("2020-03",.3)],1)
        self.assertEqual(result["scheduled_months"],3)
        self.assertEqual(result["valid_months"],2)
        self.assertIsNone(result["hac_se"])
        self.assertIsNone(k.ic_summary([("2020-01",.1)],0)["se"])

class K3PublicationTests(unittest.TestCase):
    def test_projection_is_closed_and_has_no_raw_fields_or_arbitrary_strings(self):
        summary=k.ic_summary([("2020-01",.1),("2020-02",.2),("2020-03",.3)],1)
        out=k.synthetic_receipt(summary,36,False,True,"a"*64)
        self.assertEqual(out["mode"],"synthetic_only")
        self.assertEqual(out["decision"],"synthetic_only")
        self.assertTrue(out["survivorship_bias"])
        self.assertFalse(out["real_run_authorized"])
        self.assertEqual(set(out),{"schema","mode","decision","real_run_authorized","plan_sha256","calendar_months","survivorship_bias","pit_verified","statistics"})
        self.assertEqual(json.loads(json.dumps(out,allow_nan=False)),out)
        for unexpected in ("price","provider_response","target_price","arbitrary"):
            with self.assertRaises(ValueError):k.synthetic_receipt({**summary,unexpected:1},36,False,True,"a"*64)
        with self.assertRaises(ValueError):k.synthetic_receipt({**summary,"mean_ic":float("nan")},36,False,True,"a"*64)
        with self.assertRaises(ValueError):k.synthetic_receipt(summary,36,False,True,"not-a-digest")

    def test_synthetic_evaluation_cannot_access_network_or_write(self):
        with patch("socket.create_connection",side_effect=AssertionError("network")), \
             patch("socket.socket",side_effect=AssertionError("network")), \
             patch("builtins.open",side_effect=AssertionError("file IO")):
            summary=k.ic_summary([("2020-01",.1),("2020-02",.2)],1)
            receipt=k.synthetic_receipt(summary,12,False,False,"a"*64)
            self.assertFalse(receipt["real_run_authorized"])
            self.assertEqual(receipt["mode"],"synthetic_only")

    def test_draft_receipt_binds_frozen_plan_and_never_authorizes(self):
        from datetime import time
        cal=calendar()
        spans=(k.Span("development",0,260),k.Span("validation",281,430),k.Span("test",451,900))
        args=(cal,spans,21,123,time(16),"a"*40,"b"*64,"c"*64,"d"*64,"e"*64,1,10)
        out=k.draft_plan_receipt(*args)
        self.assertEqual(out["approval"],"required")
        self.assertFalse(out["real_run_authorized"])
        self.assertEqual(out["embargo_sessions"],21)
        self.assertEqual(out["null_count"],1000)
        self.assertEqual(out["plan_sha256"],k.digest({x:y for x,y in out.items() if x!="plan_sha256"}))
        other=k.draft_plan_receipt(*args[:3],124,*args[4:])
        self.assertNotEqual(out["plan_sha256"],other["plan_sha256"])

    def test_no_live_entry_point_or_provider_import(self):
        import ast,inspect
        source=ast.parse(inspect.getsource(k))
        for node in ast.walk(source):
            if isinstance(node,ast.Import):
                self.assertTrue(all(x.name.split(".")[0] not in ("requests","http","urllib","socket","subprocess","os","pathlib","alpaca") for x in node.names))
            if isinstance(node,ast.ImportFrom):
                self.assertNotIn((node.module or "").split(".")[0],("requests","http","urllib","socket","subprocess","os","pathlib","alpaca"))
        self.assertFalse(hasattr(k,"main"))
        self.assertFalse(Path(".github/workflows/k3-backtest.yml").exists())

if __name__=="__main__":unittest.main()
