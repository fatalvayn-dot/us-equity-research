import unittest
from datetime import datetime,timezone,date
from decimal import Decimal as D
from scripts import research_distance as m

class DistanceTests(unittest.TestCase):
    def test_median_and_percent_only(self):
        x=m.calculate([D(8),D(10),D(100)],D(10),D(10))
        self.assertEqual(x,{"low_pct":0.0,"base_pct":25.0,"high_pct":66.67})
        self.assertEqual(set(x),{"low_pct","base_pct","high_pct"})
    def test_gate(self):
        for a,b,c in (([D(1),D(2)],D(1),D(1)),([D(-1),D(-2),D(3)],D(1),D(1)),
                      ([D(1)]*3,D(0),D(1)),([D(1)]*3,D(1),D(0))):
            with self.assertRaises(ValueError):m.calculate(a,b,c)
        self.assertTrue(m.excluded_sic("6021"))
        self.assertTrue(m.excluded_sic("6798"))
        self.assertFalse(m.excluded_sic("7372"))
    def test_guard(self):
        result=m.result("ABC",date(2026,12,11),3,None,{"low_pct":-20.0,"base_pct":0.0,"high_pct":33.33,"fcf_yield_pct":8.0})
        m.validate_result(result)
        for k in ("price","target_price","fair_value","volume","market_cap","provider_response"):
            with self.assertRaises(ValueError):m.validate_result({**result,k:1})
        with self.assertRaises(ValueError):m.validate_result({**result,"percentages":{"low_pct":-1,"base_pct":0,"high_pct":1,"fair_value":100}})
        with self.assertRaises(ValueError):m.validate_result({**result,"reason":"USD 10"})
    def test_gap_and_same_period_proxy(self):
        obj={"facts":{"us-gaap":{}}}
        def add(tag,year,value):
            obj["facts"]["us-gaap"].setdefault(tag,{"units":{"USD":[]}})["units"]["USD"].append(
                {"start":f"{year}-01-01","end":f"{year}-12-31","filed":f"{year+1}-02-01","form":"10-K",
                 "accn":f"0000000001-{str(year+1)[2:]}-000001","val":value})
        for year in (2022,2023,2024,2025):
            add("NetCashProvidedByUsedInOperatingActivities",year,20)
            if year!=2023:add("PaymentsToAcquireProductiveAssets",year,10)
        v,ends=m.annual_fcf(obj,datetime(2026,12,14,tzinfo=timezone.utc))
        self.assertEqual(v,[D(10),D(10)])
        self.assertEqual(ends,["2025-12-31","2024-12-31"])

if __name__=="__main__":unittest.main()
