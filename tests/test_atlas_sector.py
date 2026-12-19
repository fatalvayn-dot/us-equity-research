from datetime import date
from decimal import Decimal
import unittest

from scripts.atlas_sector import sector_view
from scripts.atlas_acceptance import publication_guard


class Sector(unittest.TestCase):
    def setUp(self):
        self.facts = {k:dict(value=Decimal(v), currency="USD", issuer_id="0000000001",
                            filing_accession="0000000001-26-000001",
                            period_start=date(2025,1,1), period_end=date(2025,12,31),
                            filed_on=date(2026,2,10))
                      for k,v in dict(net_income=4, operating_cash_flow=8, capital_expenditure=2,
                                      revenue=80).items()}
        self.args = (self.facts, Decimal(100), "0000000001", date(2026,12,16))

    def test_method_and_projection(self):
        a = sector_view("Yazılım", *self.args)
        b = sector_view("Sağlık", *self.args)
        self.assertEqual(a["metrics"][0]["ratioPct"], 6)
        self.assertEqual(b["metrics"][0]["ratioPct"], 4)
        self.assertTrue(a["metrics"][0]["accession"])
        publication_guard([a,b])
        self.assertFalse(sector_view("Diğer", *self.args)["metrics"])

    def test_no_imputation_or_future_facts(self):
        for key,value in (("issuer_id","other"),("filed_on",date(2026,12,16)),
                          ("currency","EUR"),("period_end",date(2024,12,31))):
            old=self.facts["capital_expenditure"][key]
            self.facts["capital_expenditure"][key]=value
            self.assertIsNone(sector_view("Yazılım", *self.args)["metrics"][0]["ratioPct"])
            self.facts["capital_expenditure"][key]=old
        del self.facts["operating_cash_flow"]
        self.assertIsNone(sector_view("Yazılım", *self.args)["metrics"][0]["ratioPct"])

    def test_losses_stay_negative(self):
        self.facts["net_income"]["value"]=Decimal(-2)
        self.assertEqual(sector_view("Sağlık", *self.args)["metrics"][0]["ratioPct"], -2)

    def test_separate_basis_only_and_no_operand_publication(self):
        from scripts import atlas_sector as sector
        from unittest.mock import Mock, patch
        row = dict(symbol="MSFT", sector="Yazılım", cik="0000000001")
        day = "2026-12-16"
        sec = Mock()
        sec.get.return_value = (object(), None)
        data = {"fields":[{"query":{"field":key}, "fact":v} for key,v in self.facts.items()]}
        proof = {"price":{"value":Decimal(1)}, "disclosed_shares":{"value":100}}
        def basis(symbols, session, mode):
            self.assertIn(mode, ("raw", "split"))
            return {s:{session:(Decimal(1),)} for s in symbols}
        with patch.object(sector,"disclosed_shares",return_value=dict(
                accession="0000000001-26-000003",value=100,filed=date(2026,10,1))), \
                patch.object(sector, "financial_inputs", return_value=(data,None,[])), \
                patch.object(sector, "valuation_operand", side_effect=[
                    (None,"share_class_unverified"),(proof,None)]):
            sector.enrich([row], day, basis, sec)
            self.assertEqual(row["sectorView"]["basisStatus"], "Pay veya bölünme teyidi eksik")
            self.assertTrue(row["sectorView"]["waiting"])
            sector.enrich([row], day, basis, sec)
        publication_guard(row)
        self.assertEqual(row["sectorView"]["metrics"][0]["ratioPct"], 6)
        with self.assertRaises(ValueError):
            publication_guard(proof)

    def test_all_sector_requirements_are_mandatory(self):
        from scripts.atlas_sector import PROFILES, FIELDS, coverage
        rows=[]
        for sector,labels in PROFILES.items():
            required={key for label in labels for key in FIELDS[label]}
            good=sector_view(sector,*self.args)
            self.assertFalse(good["waiting"])
            self.assertEqual(len(good["requirements"]),len(required))
            for k in required:
                reduced={key:v for key,v in self.facts.items() if key!=k}
                bad=sector_view(sector,reduced,*self.args[1:])
                self.assertTrue(bad["waiting"])
                self.assertTrue(any(m["reason"] for m in bad["metrics"]))
            rows.extend(dict(sector=sector,sectorView=v) for v in [good,bad])
        receipt=coverage(rows)
        self.assertEqual(len(receipt),7)
        self.assertTrue(all(r["total"]==2 and r["ready"]==1 and r["waiting"]==1 for r in receipt))
        publication_guard(receipt)

    def test_cross_metric_period_and_aborted_market(self):
        from scripts.atlas_sector import enrich
        from unittest.mock import Mock
        self.facts["net_income"]["filing_accession"]="0000000001-26-000009"
        self.assertTrue(sector_view("Yazılım",*self.args)["waiting"])
        rows=[dict(sector="Yazılım",cik=self.args[2],symbol="SIM")]
        enrich(rows,"2026-12-16",Mock(side_effect=TimeoutError()),Mock())
        self.assertTrue(rows[0]["sectorView"]["waiting"])
        self.assertFalse(any(m["ratioPct"] is not None for m in rows[0]["sectorView"]["metrics"]))
