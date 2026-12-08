"""Synthetic boundary checks. Actual SEC receipts are separate from these."""
from datetime import datetime, timezone
import unittest

from equity_research.forward_capex_review import review, url
from equity_research.transport import Response


def statement(facts, cik="0001034842", **kwargs):
    body = f'''<html xmlns:us-gaap="http://fasb.org/us-gaap/2025"
    xmlns:rigl="http://www.rigel.com/20251231"
    xmlns:iso4217="http://www.xbrl.org/2003/iso4217"
    xmlns:ixt="http://www.xbrl.org/inlineXBRL/transformation/2020-02-12">
    <xbrli:context id="p1"><xbrli:entity>
      <xbrli:identifier scheme="http://www.sec.gov/CIK">{cik}</xbrli:identifier>
      {kwargs.get("dimension", "")}</xbrli:entity>
      <xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate>
      <xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period>
    </xbrli:context><xbrli:unit id="USD"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
    {facts}</html>'''
    return body.encode()


def fact(anchor, name, value, scale=3, attrs=""):
    return (f'<ix:nonFraction id="{anchor}" name="{name}" contextRef="p1" unitRef="USD" '
            f'scale="{scale}" decimals="-{scale}" {attrs}>{value}</ix:nonFraction>')


class ExactCapexReviewTests(unittest.TestCase):
    def run_review(self, sym, source, **opts):
        return review(sym, Response(url(sym), statement(source, **opts), datetime.now(timezone.utc)))

    def test_rigl_zero_is_explicit_and_does_not_generalize(self):
        name = "rigl:PaymentsToAcquireCapitalExpenditures"
        good = fact("f-312", name, "—", attrs='format="ixt:fixed-zero"')
        self.assertEqual(self.run_review("RIGL", good)["usd"], "0")
        for bad in (fact("f-312", name, "—"),
                    fact("f-312", name, "9", attrs='format="ixt:fixed-zero"'),
                    good.replace('unitRef="USD"', 'unitRef="EUR"'),
                    good.replace('format=', 'xsi:nil="true" format='),
                    good + good,
                    good.replace("f-312", "f-313")):
            with self.subTest(input=bad), self.assertRaises(ValueError):
                self.run_review("RIGL", bad)
        with self.assertRaises(ValueError):
            self.run_review("RIGL", good, dimension="<xbrli:segment></xbrli:segment>")

    def test_eog_only_nonoverlapping_cash_rows(self):
        o = fact("f-377", "us-gaap:PaymentsToAcquireOilAndGasPropertyAndEquipment", "6115", 6)
        p = fact("f-380", "us-gaap:PaymentsToAcquireOtherPropertyPlantAndEquipment", "479", 6)
        overlap = fact("f-1103", "eog:PaymentsToAcquireOilAndGasPropertyAndEquipmentExcludingDryHoleCosts", "12741", 6)
        self.assertEqual(self.run_review("EOG", o+p+overlap, cik="0000821189")["usd"], "6594000000")
        with self.assertRaises(ValueError):
            self.run_review("EOG", o+overlap, cik="0000821189")

    def test_broader_tag_is_evidence_not_exact_ppe(self):
        for sym, cik, anchor, usd in (("AUPH","0001600620","f-332","252"),("INCY","0000879169","f-346","58867")):
            value = self.run_review(sym, fact(anchor,"us-gaap:PaymentsToAcquireOtherProductiveAssets",usd), cik=cik)
            self.assertFalse(value["eligible_as_exact_capex"])

    def test_wrong_source_url_fails(self):
        with self.assertRaisesRegex(ValueError, "URL"):
            review("RIGL", Response(url("EOG"), b"", datetime.now(timezone.utc)))
