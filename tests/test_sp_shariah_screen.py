import unittest
from datetime import date
from decimal import Decimal as D
from scripts import sp_shariah_screen as m

class ScreenTests(unittest.TestCase):
    def test_exact_thresholds_and_unknown_history(self):
        self.assertEqual(m.accounting_state(D("33"),True,None,0),"UYGUNSUZ")
        self.assertEqual(m.accounting_state(D("30"),True,None,0),"BELİRSİZ")
        self.assertEqual(m.accounting_state(D("30"),True,"UYGUN",1),"UYGUN")
        self.assertEqual(m.accounting_state(D("30"),True,"UYGUN",3),"UYGUNSUZ")
        self.assertEqual(m.accounting_state(D("29"),True,"UYGUNSUZ",2),"UYGUNSUZ")
        self.assertEqual(m.accounting_state(D("29"),True,"UYGUNSUZ",3),"UYGUN")
        self.assertEqual(m.accounting_state(D("1"),False,"UYGUN",3),"BELİRSİZ")
        self.assertEqual(m.income_state(D("5"),True),"UYGUNSUZ")
        self.assertEqual(m.income_state(D("4.99"),True),"UYGUN")
        self.assertEqual(m.income_state(D("0"),False),"BELİRSİZ")
    def test_unknown_never_passes(self):
        criteria={k:"BELİRSİZ" for k in m.CRITERIA}
        self.assertEqual(m.overall(criteria),"BELİRSİZ")
        self.assertEqual(m.overall({**criteria,"activity":"UYGUNSUZ"}),"UYGUNSUZ")
        self.assertEqual(m.overall(dict.fromkeys(criteria,"UYGUN")),"UYGUN")
    def test_memory_denominator_rejects_missing_or_split(self):
        days=["2026-12-10","2026-12-11"]
        a={d:D(10) for d in days}
        pts=[(date(2026,12,1),date(2026,12,2),D(100))]
        self.assertEqual(m.disclosed_average(days,a,a,pts),D(1000))
        self.assertIsNone(m.disclosed_average(days,a,{**a,days[0]:D(5)},pts))
        self.assertIsNone(m.disclosed_average(days,a,a,[(date(2025,1,1),date(2025,1,2),D(100))]))
    def test_publication_guard(self):
        row=m.empty("ABC","0000000001",["fresh201"])
        m.validate_row(row)
        for k in ("price","target_price","fair_value","market_cap","volume","provider_response"):
            with self.assertRaises(ValueError):m.validate_row({**row,k:1})
        with self.assertRaises(ValueError):m.validate_row({**row,"status":"UYGUN"})
    def test_source_pinned(self):
        self.assertEqual(m.PROFILE["text_sha256"],"da93aab514350950e4e19eaffb766cf9656fec24ed7c42ef386116c22053db4b")
        self.assertIsNone(m.PROFILE["pdf_sha256"])
if __name__=="__main__":unittest.main()
