import json
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from equity_research import cyclical_risk as cycle
from equity_research import reviewed_multiclass as mc
from equity_research.fields import SPECS
from equity_research.providers import ProviderFailure
from equity_research.submissions import submissions_url
from equity_research.transport import Response


class ReviewedMulticlassTests(unittest.TestCase):
    now=datetime(2026,12,6,tzinfo=timezone.utc)
    filing=Response(mc.FILING,b"hash pin test only",now)

    def metadata(self, rows=(),ticker="PLTR"):
        required=("accessionNumber","form","filingDate","reportDate","primaryDocument","acceptanceDateTime","items")
        first=(mc.ACCESSION,"10-Q","2026-11-03","2026-09-30","pltr-20260930.htm","2026-11-03T12:00:00Z","")
        recent=dict(zip(required,map(list,zip(first,*rows,strict=True)),strict=True))
        raw=json.dumps(dict(cik=mc.CIK,name="Palantir Technologies Inc.",tickers=[ticker],
            filings=dict(recent=recent,files=[]))).encode()
        return Response(submissions_url(mc.CIK),raw,self.now)

    def test_exact_scope_rights_proxy_and_integrity(self):
        self.assertFalse(mc.reviewed_multiclass("0001652044","GOOGL"))
        self.assertFalse(mc.reviewed_multiclass("0001652044","PLTR"))
        with patch.object(mc,"FILING_SHA256",self.filing.sha256):
            v=mc.review(self.metadata(),self.filing,as_of=self.now,ttl=timedelta(hours=6))
            self.assertEqual(v["value"],Decimal("2409497474"))
            self.assertEqual(v["assumption"]["price_proxy_by_class"],{"A":"observed","B":"A","F":"A"})
            self.assertFalse(v["scope_approved"])
            with self.assertRaises(ProviderFailure):
                mc.review(self.metadata(ticker="GOOGL"),self.filing,as_of=self.now,ttl=timedelta(hours=6))
        with self.assertRaises(ProviderFailure):
            mc.review(self.metadata(),self.filing,as_of=self.now,ttl=timedelta(hours=6))

    def test_periodic_amendment_and_charter_change_are_manual_review(self):
        for row in (("0001321655-26-000099","10-Q/A","2026-11-22","2026-09-30","new.htm","2026-11-22T12:00:00Z",""),
                    ("0001321655-26-000098","8-K","2026-11-22","2026-11-22","new.htm","2026-11-22T12:00:00Z","5.03, 9.01")):
            with self.subTest(row=row),patch.object(mc,"FILING_SHA256",self.filing.sha256),self.assertRaises(ProviderFailure):
                mc.review(self.metadata([row]),self.filing,as_of=self.now,ttl=timedelta(hours=6))

    def test_reviewed_issuers_bind_distinct_share_classes_and_exact_documents(self):
        from dataclasses import replace

        cases = (
            ("0001585521", "ZM", 289587390, {"A": "observed", "B": "A"}, "INF"),
            ("0000872589", "REGN", 103447859, {"Common": "observed", "A": "Common"}, "0"),
            ("0001713445", "RDDT", 193093731,
             {"A": "observed", "B": "A", "C": "not_outstanding"}, "INF"),
        )
        for cik, symbol, shares, proxy, decimals in cases:
            with self.subTest(symbol=symbol):
                identity = cik, symbol
                spec = mc._REVIEWED[identity]
                filing = Response(mc.filing_url(*identity), b"untrusted until hash matches", self.now)
                fields = ("accessionNumber", "form", "filingDate", "reportDate",
                          "primaryDocument", "acceptanceDateTime", "items")
                original = (spec.accession, "10-Q", spec.filed.isoformat(), spec.end.isoformat(),
                            spec.filing.rsplit("/", 1)[-1], f"{spec.filed}T18:00:00Z", "")

                def run(*additional, data=filing):
                    columns = dict(zip(fields, map(list, zip(original, *additional, strict=True)), strict=True))
                    metadata = Response(submissions_url(cik), json.dumps(dict(cik=cik, name=symbol,
                        tickers=[symbol], filings=dict(recent=columns,files=[]))).encode(), self.now)
                    return mc.review(metadata, data, as_of=self.now, ttl=timedelta(hours=6), cik=cik, symbol=symbol)

                self.assertFalse(mc.reviewed_multiclass(cik, "PLTR"))
                with self.assertRaises(ProviderFailure):
                    run()
                with patch.dict(mc._REVIEWED, {identity: replace(spec, filing_sha256=filing.sha256)}):
                    result = run()
                    self.assertEqual(result["value"], Decimal(shares))
                    self.assertEqual(result["decimals"], decimals)
                    self.assertEqual(result["assumption"]["price_proxy_by_class"], proxy)
                    self.assertFalse(result["scope_approved"])
                    for extra in (
                        ("0000000001-26-000010", "8-K/A", "2026-12-05", "2026-12-05",
                         "charter.htm", "2026-12-05T20:01:00Z", "5.03,9.01"),
                        ("0000000001-26-000011", "10-Q/A", "2026-12-06", spec.end.isoformat(),
                         "amended.htm", "2026-12-06T00:00:00Z", ""),
                    ):
                        with self.assertRaises(ProviderFailure):
                            run(extra)
                    with self.assertRaises(ProviderFailure):
                        run(data=Response(mc.FILING, filing.body, self.now))


class CyclicalRiskTests(unittest.TestCase):
    def data(self,capex="150",oi="20"):
        annual=SimpleNamespace(accession="a",filed_on=date(2026,2,10),form="10-K",source_url="SEC")
        filings={}
        fields=("capital_expenditure","revenue","operating_income")
        for f,vals in zip(fields,((100,100),(100,100),(10,10)),strict=True):
            filings[SPECS[f].tag]={"units":{"USD":[dict(accn="a",filed="2026-02-10",form="10-K",
                start=f"{y}-01-01",end=f"{y}-12-31",val=v) for y,v in zip((2024,2023),vals,strict=True)]}}
        facts=[SimpleNamespace(field=f,period_start=date(2025,1,1),period_end=date(2025,12,31),
                currency="USD",value=Decimal(v),accounting_definition=SPECS[f].accounting_definition)
                for f,v in zip(fields,(capex,"100",oi),strict=True)]
        return annual,{"facts":{"us-gaap":filings}},facts

    def test_capex_strict_greater_than_50_pct_not_up_only(self):
        for capex,passed in (("150",False),("151",True),("49",True)):
            with self.subTest(capex=capex):
                a,p,f=self.data(capex=capex,oi="19")
                out=cycle.historical_cyclical_risk(p,annual=a,capex=f[0],revenue=f[1],operating_income=f[2])
                self.assertIs(out["flagged"],passed)
                self.assertIs(out["risk_only"],True)

    def test_same_filing_two_prior_margins_required(self):
        a,p,f=self.data(capex="110",oi="20")
        self.assertTrue(cycle.applicable("3674"))
        self.assertFalse(cycle.applicable("7372"))
        self.assertTrue(cycle.applicable("3572", "0002023554"))
        self.assertTrue(cycle.applicable("3827", "0000319201"))
        self.assertFalse(cycle.applicable("3572", "0000106040"))
        self.assertFalse(cycle.applicable("3827"))
        out=cycle.historical_cyclical_risk(p,annual=a,capex=f[0],revenue=f[1],operating_income=f[2])
        self.assertTrue(out["margin_trigger"])
        p["facts"]["us-gaap"]["OperatingIncomeLoss"]["units"]["USD"][-1]["accn"]="different"
        out=cycle.historical_cyclical_risk(p,annual=a,capex=f[0],revenue=f[1],operating_income=f[2])
        self.assertFalse(out["margin_trigger"])
        self.assertNotIn("mean_prior_operating_margin",out)
