import json
from datetime import datetime, timezone, timedelta
import unittest
from unittest.mock import Mock, patch

from scripts import atlas_sec_ratios as m
from equity_research.transport import Response

NOW = datetime(2026,12,30, tzinfo=timezone.utc)
CIK = "0000000001"


def response(cik=CIK, **values):
    fields = {}
    for name, value in values.items():
        if value is None:
            continue
        row = dict(start="2025-01-01",end="2025-12-31",form="10-K",filed="2026-02-01",
                   accn="0000000001-26-000001",val=value)
        fields[m.SPECS[name].tag] = {"units":{"USD":[row]}}
    body = json.dumps({"cik":cik,"entityName":"Fixture","facts":{"us-gaap":fields}}).encode()
    return Response(m.companyfacts_url(cik),body,NOW)


class SecRatios(unittest.TestCase):
    def setUp(self):
        self.data = response(revenue=200,operating_income=0,operating_cash_flow=20,
                             capital_expenditure=25,net_income=7)
        self.entry = ("ABC",CIK,"Yazılım")

    def test_missing_is_distinct_from_zero_and_negative(self):
        row = m.analyze(self.entry,self.data,NOW)
        self.assertEqual(row["percent"],{"operating":0,"fcf":-2.5})
        self.assertEqual(row["status"],"complete")
        x = m.analyze(self.entry,response(revenue=200,operating_income=-8),NOW)
        self.assertEqual(x["percent"],{"operating":-4,"fcf":None})
        self.assertEqual(x["status"],"partial")
        self.assertNotIn("Fixture",json.dumps(row))
        self.assertNotIn('"val"',json.dumps(row))

    def test_no_cross_accession_mix_or_negative_capex(self):
        obj = json.loads(self.data.body)
        fact = obj["facts"]["us-gaap"][m.SPECS["capital_expenditure"].tag]["units"]["USD"][0]
        fact["accn"]="0000000001-26-000002"
        edited = Response(self.data.url,json.dumps(obj).encode(),NOW)
        for src in [edited,response(revenue=100,operating_cash_flow=20,capital_expenditure=-3)]:
            self.assertIsNone(m.analyze(self.entry,src,NOW)["percent"]["fcf"])

    def test_wrong_identity_or_late_source_has_no_usable_result(self):
        for src in (response("0000000002",revenue=3),
                    Response(self.data.url,self.data.body,NOW+timedelta(minutes=1))):
            with self.assertRaises((ValueError,m.ProviderFailure)):
                m.analyze(self.entry,src,NOW)

    def test_no_revenue_proxy_for_strict_margin(self):
        row=m.analyze(self.entry,response(revenue_total=1,operating_income=2),NOW)
        self.assertEqual(row["status"],"missing")
        self.assertIsNone(row["percent"]["operating"])

    def test_source_error_isolated_and_not_logged(self):
        reader=Mock()
        reader.get.side_effect=[ValueError("sensitive"),(self.data,None)]
        rows=m.collect([("BAD","0000000002","Sağlık"),self.entry],reader,lambda:NOW)
        self.assertEqual([x["status"] for x in rows],["invalid","complete"])
        self.assertNotIn("sensitive",str(rows))

    def test_scope_is_unique_and_pilot_survives_bad_extension(self):
        members=m.frozen_members(NOW)
        rows=m.stages(members)
        self.assertEqual([len(x) for x in rows],[25,75])
        self.assertEqual(len({x[1] for stage in rows for x in stage}),100)
        with patch.object(m,"manifest",side_effect=ValueError("bad extension")):
            self.assertEqual([len(x) for x in m.stages(members)],[25,0])

    def test_sector_formulas_do_not_leak_price_inputs(self):
        entry=("ABC",CIK,"Yarı iletken")
        row=m.analyze(entry,self.data,NOW)
        self.assertEqual(row["percent"],{"operating":0,"capex":12.5})
        self.assertEqual(len(m.METRICS),7)
        self.assertFalse(row["decision_eligible"])
        self.assertEqual(row["retrieved_at"],NOW.isoformat())

    def test_alternate_revenue_stays_in_separate_series(self):
        row=m.analyze(self.entry,response(revenue_total=200,operating_income=20),NOW)
        self.assertEqual(row["status"],"missing")
        self.assertIsNone(row["percent"]["operating"])
        self.assertEqual(row["alternate_percent"],{"operating":10})
        self.assertEqual(row["alternates"],{"revenue":"us-gaap:Revenues"})
        self.assertIsNone(row["percent"]["fcf"])

    def test_alternate_spend_cannot_replace_exact_cash_flow(self):
        item=response(revenue=200,operating_income=10,operating_cash_flow=20,
                      productive_asset_cash_payments=5)
        row=m.analyze(self.entry,item,NOW)
        self.assertEqual(row["percent"],{"operating":5,"fcf":None})
        self.assertEqual(row["alternate_percent"],{"fcf":7.5})
        self.assertEqual(row["status"],"partial")

    def test_ambiguous_contract_revenue_never_unlocks_proxy(self):
        item=response(revenue=200,revenue_total=200,operating_income=20)
        obj=json.loads(item.body)
        rows=obj["facts"]["us-gaap"][m.SPECS["revenue"].tag]["units"]["USD"]
        rows.append({**rows[0],"val":300})
        row=m.analyze(self.entry,Response(item.url,json.dumps(obj).encode(),NOW),NOW)
        self.assertFalse(row["alternate_percent"])
        self.assertIsNone(row["percent"]["operating"])

    def test_no_dimension_or_quarterly_substitution(self):
        for extra in ({"form":"10-Q"},{"segment":"Europe"}):
            obj=json.loads(self.data.body)
            obj["facts"]["us-gaap"][m.SPECS["operating_income"].tag]["units"]["USD"][0].update(extra)
            row=m.analyze(self.entry,Response(self.data.url,json.dumps(obj).encode(),NOW),NOW)
            self.assertIsNone(row["percent"]["operating"])
            self.assertEqual(row["percent"]["fcf"],-2.5)

    def test_later_stage_uses_only_supported_non_overlapping_models(self):
        members=m.frozen_members(NOW)
        core,extension=m.stages(members)
        rest=m.expansion(members,core+extension,NOW)
        self.assertEqual(len(rest),295)
        self.assertEqual(len({r[1] for r in core+extension+rest}),395)
        self.assertFalse({"SBET","STZ","SPY"} & {r[0] for r in rest})
        self.assertEqual(len({r[2] for r in rest}),17)
        with patch.object(m,"routes",side_effect=ValueError("archive")):
            self.assertEqual(m.expansion(members,core+extension,NOW),[])
