from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import Mock, patch

from scripts.atlas_rehearsal import iex, vendors
from scripts.atlas_lab import labels


class IEX(TestCase):
    def test_end_to_end(self):
        with patch("socket.socket.connect",side_effect=AssertionError("NETWORK")):
            r = iex.rehearse()
        self.assertEqual(r["source"],"iex")
        self.assertEqual((r["entry17"],r["selection"],labels(r)),("REJECTED",False,0))
        for year,n,exit_count,gap in [("2022",96,18,6),("2023",95,20,5)]:
            self.assertEqual(r["years"][year],dict(planned=120, fixture_paired=n,
                                                    terminal_unknown=exit_count,WARMUP=gap))

    def test_feed_and_evidence(self):
        bars,proofs=iex.fixture()
        bars["SLB"]["feed"]="sip"
        with self.assertRaises(ValueError):
            iex.inspect(bars,proofs,iex.sec_fixture)
        bars["SLB"]["feed"]="iex"
        bars["SPY"]["response"]["bars"]["SPY"].pop(12)
        proof=proofs["CB",iex.D[12]]
        proof.update(exit=None,split=None,dividend=None,terminal=True,observed=iex.LOCK)
        def late(uid,cut):
            versions,registry=iex.sec_fixture(uid,cut)
            v=versions[0]
            registry[v.key][v.accession]=(v,cut,cut,"SIM")
            return versions,registry
        losses=iex.inspect(bars,proofs,late)["years"]["2022"]
        for reason in ("CLOCK","SPLIT","DIVIDEND","EXIT","UNSETTLED_EXIT","SEC_PIT","SPY_GAP"):
            self.assertGreater(losses[reason],0)
        self.assertNotIn("fixture_paired",losses)

    def test_switch(self):
        self.assertEqual(iex.ticker("RE","2023-07-07"),"RE")
        self.assertEqual(iex.ticker("RE","2023-07-10"),"EG")
        self.assertIsNone(iex.ticker("INFO","2022-02-28"))
        self.assertEqual(len(iex.ISSUERS),6)


class Sources(TestCase):
    def test_unlicensed(self):
        factory=Mock()
        for channel in ("iex","massive","tiingo","sip"):
            with self.assertRaises(PermissionError):
                vendors.connect(channel,factory)
        factory.assert_not_called()

    def test_massive(self):
        d=iex.D[0]
        t=int(datetime.fromisoformat(d).replace(tzinfo=iex.NY).timestamp()*1000)
        row=dict(t=t,o=1,c=1,h=1,l=1)
        payload=dict(ticker="SIM",adjusted=False,resultsCount=1,status="OK",results=[row])
        self.assertEqual(vendors.daily("massive","SIM",payload),{d})
        for change in (dict(adjusted=True),dict(next_url="more"),dict(ticker="OTHER"),
                       dict(results=[dict(row,t=t//1000)])):
            with self.assertRaises(ValueError):
                vendors.daily("massive","SIM",dict(payload,**change))
        events=[dict(ticker="SIM",execution_date=d,split_from=1,split_to=2),
                dict(ticker="SIM",ex_dividend_date=d)]
        self.assertEqual(vendors.event_dates("massive","SIM",events),{(d,"split"),(d,"dividend")})

    def test_tiingo(self):
        d=iex.D[0]
        row=dict(date=d+"T00:00:00.000Z",open=1,high=1,low=1,close=1,
                 adjClose=3,divCash=1,splitFactor=2)
        payload=dict(requested="SIM",response=[row])
        self.assertEqual(vendors.daily("tiingo","SIM",payload),{d})
        self.assertEqual(vendors.event_dates("tiingo","SIM",[row]),{(d,"split"),(d,"dividend")})
        with self.assertRaises(ValueError):
            vendors.daily("tiingo","SIM",dict(payload,response=[row,row]))

    def test_date_is_not_receipt(self):
        d=iex.D[0]
        cut=iex.close_utc(iex.D[1])
        for source in ("massive","tiingo"):
            proof=dict(key=(source,"SIM",d),observed=cut,terminal=False)
            self.assertEqual(vendors.evidence(source,"SIM",d,proof,cut),
                             {"CLOCK","EXIT","SPLIT","DIVIDEND","SOURCE_CLOCK"})
            t=cut-timedelta(minutes=1)
            proof.update(observed=t,source_at=t,exit=t,split=t,dividend=t)
            self.assertFalse(vendors.evidence(source,"SIM",d,proof,cut))
            proof.update(terminal=True)
            self.assertEqual(vendors.evidence(source,"SIM",d,proof,cut),{"UNSETTLED_EXIT"})
