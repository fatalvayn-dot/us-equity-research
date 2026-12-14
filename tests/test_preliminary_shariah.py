import unittest
from decimal import Decimal as D
from scripts import preliminary_shariah as m
class PreliminaryTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(m.upper_pct(D(29),D(100)),D(29))
        self.assertIsNone(m.upper_pct(D(29),None))
        self.assertFalse(m.pass_bound(D(30),D(30)))
        self.assertFalse(m.pass_bound(None,D(30)))
    def test_gate(self):
        self.assertEqual(m.status(False,"clean",D(29),D(29),D("4.9")),"ÖN UYGUN")
        self.assertEqual(m.status(False,"match",D(1),D(1),D(1)),"BELİRSİZ")
        self.assertEqual(m.status(False,"clean",None,D(1),D(1)),"BELİRSİZ")
        self.assertEqual(m.status(True,"clean",D(1),D(1),D(1)),"UYGUNSUZ")
    def test_item1(self):
        text="<p>Item 1. Business</p><p>Our company manufactures semiconductor equipment.</p><p>Item 1A. Risk Factors</p>"
        self.assertEqual(m.scan_item1(text)[0],"clean")
        self.assertEqual(m.scan_item1(text.replace("semiconductor equipment","alcoholic beverages"))[0],"match")
        self.assertEqual(m.scan_item1("alcohol")[0],"unknown")
    def test_no_unproved_al(self):
        self.assertFalse(m.al_candidate("ÖN UYGUN",True,False))
        self.assertFalse(m.al_candidate("BELİRSİZ",True,True))
        self.assertTrue(m.al_candidate("ÖN UYGUN",True,True))
if __name__=="__main__":unittest.main()
