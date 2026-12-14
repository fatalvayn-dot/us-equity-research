import unittest
from datetime import date,datetime,timezone
from decimal import Decimal as D
from scripts import research_distance as m

class PercentileTests(unittest.TestCase):
    def test_yield_direct_not_rounded_scenario(self):
        p=m.calculate_indicators([D(8),D(10),D(100)],D(10),D(10))
        self.assertEqual(p["fcf_yield_pct"],10.0)
        self.assertEqual(p["base_pct"],25.0)
    def test_cohort_excludes_stale_and_null(self):
        def r(s,d,score):return {"symbol":s,"issuer_id":s,"run_started_at":d+"T06:00:00Z","score":score}
        now=datetime(2026,12,14,tzinfo=timezone.utc)
        day,rows=m.daily_cohort({"a":r("A","2026-12-14",1),"b":r("B","2026-12-14",None),"c":r("C","2026-12-12",99)},now)
        self.assertEqual(day,"2026-12-14");self.assertEqual([x["symbol"] for x in rows],["A"])
    def test_percentiles_include_nonleaders_and_ties(self):
        def row(s,y):return m.result(s,date(2026,12,11),3,None,{"low_pct":y*10-100,"base_pct":y*12.5-100,"high_pct":round(y/0.06-100,2),"fcf_yield_pct":y})
        a,b,c,d=[row(s,y) for s,y in (("A",1),("B",3),("C",3),("D",7))]
        ranks=m.percentiles([a,b,c,d],{"A","B","C","D"})
        self.assertEqual(ranks,{"A":12.5,"B":50.0,"C":50.0,"D":87.5})
        self.assertNotIn("D",m.percentiles([a,b,c,d],{"A","B","C"}))
    def test_publication_and_warning(self):
        row=m.result("ABC",date(2026,12,11),3,None,m.calculate_indicators([D(8),D(10),D(100)],D(10),D(10)))
        md=m.render([row],{"ABC":50.0},cohort_day="2026-12-14",cohort_count=1,applicable_count=1)
        self.assertIn("Büyümesiz tutucu alt sınır farkı (%)",md)
        self.assertIn("hedef veya beklenen getiri DEĞİLDİR",md)
        self.assertNotIn("Hedefe uzaklık",md)
        for k in ("price","fair_value","target_price","volume","market_cap","provider_response"):
            with self.assertRaises(ValueError):m.validate_result({**row,k:1})
            with self.assertRaises(ValueError):m.validate_result({**row,"percentages":{**row["percentages"],k:1}})
        with self.assertRaises(ValueError):m.render([row],{"ABC":101},cohort_day="2026-12-14",cohort_count=1,applicable_count=1)
if __name__=="__main__":unittest.main()
