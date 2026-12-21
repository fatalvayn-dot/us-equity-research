import unittest
from copy import deepcopy
from datetime import date, timedelta
from unittest.mock import Mock, patch
from decimal import Decimal

from equity_research.forward_closing import digest
from scripts.atlas_model import seal, verify
from scripts import atlas_iex25 as iex

FIRST = "2026-12-16"
SECOND = "2026-12-17"

def case(session):
    day = date.fromisoformat(session)
    days = [str(day-timedelta(days=i)) for i in range(460,-1,-1)
            if (day-timedelta(days=i)).weekday()<5][-316:]
    members = {s:f"{i+1:010d}" for i,s in enumerate(iex.PILOT)}
    receipt = dict(mode="synthetic", feed=iex.SOURCE, session=session,
                   firstSeen=session+"T21:17:00Z", lastSeen=session+"T21:18:00Z",
                   calendarDigest=digest(days), membersDigest=digest(members))
    base = {s:{d:100+i/10+j*.2+(j%13)*.15 for j,d in enumerate(days)}
            for i,s in enumerate([*members,"SPY"])}
    return members, days, receipt, {k:deepcopy(base) for k in ("all","raw","split")}


class OfflineIex25(unittest.TestCase):
    def run_day(self, session, prior=None):
        members, days, receipt, data = case(session)
        return iex.rehearse(members, days, receipt, Mock(return_value=data),
                            at=session+"T21:20:00Z", prior=prior)

    def test_two_real_entry_path_fixtures(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network prohibited")):
            report, first = self.run_day(FIRST)
            self.assertEqual(iex.accept(report, first, iex.PILOT, FIRST), 100)
            self.assertTrue(all(r["score"] is None and r["shadow"] is None
                                and r["sectorView"]["waiting"] for r in report["rows"]))
            self.assertEqual(iex.accept(*self.run_day(SECOND, first), iex.PILOT, SECOND),100)
            self.assertEqual(self.run_day(SECOND,first)[1][:len(first)],first)
            self.assertEqual(first[-1]["version"],iex.VERSION)

    def test_scope_and_sip_cohort_are_rejected_before_loading(self):
        _, prior = self.run_day(FIRST)
        members, days, receipt, _ = case(SECOND)
        load = Mock()
        for bad in (dict(receipt, feed="alpaca_sip_daily"),dict(receipt,mode="observed"),
                    dict(receipt,lastSeen=SECOND+"T23:00:00Z")):
            with self.assertRaises(ValueError):
                iex.rehearse(members,days,bad,load,at=SECOND+"T21:20:00Z")
        sip = []
        body = {k:v for k,v in prior[0].items() if k not in {"hash","previous"}}
        seal(sip,dict(body,version="atlas-2",inputs={"scores":digest("legacy"),"forward":digest("sip")}))
        verify(sip)
        with self.assertRaisesRegex(ValueError,"IEX_FOREIGN_COHORT"):
            iex.rehearse(members,days,receipt,load,at=SECOND+"T21:20:00Z",prior=sip)
        load.assert_not_called()

    def test_bad_symbol_series_and_benchmark_are_rejected(self):
        members, days, receipt, data = case(FIRST)
        for basis,symbol in (("all","SPY"),("raw","MSFT"),("split","NVDA")):
            broken = deepcopy(data)
            broken[basis][symbol].pop(days[-1])
            with self.assertRaises(ValueError):
                iex.rehearse(members,days,receipt,Mock(return_value=broken),at=FIRST+"T21:20:00Z")

    def test_same_receipt_is_noop_and_other_is_rejected(self):
        report, prior = self.run_day(FIRST)
        members, days, receipt, _ = case(FIRST)
        load = Mock()
        self.assertEqual(iex.rehearse(members,days,receipt,load,at=FIRST+"T21:20:00Z",prior=prior),
                         (None,prior))
        with self.assertRaises(ValueError):
            iex.rehearse(members,days,dict(receipt,lastSeen=FIRST+"T21:19:00Z"),load,
                         at=FIRST+"T21:20:00Z",prior=prior)
        load.assert_not_called()

    def test_valuation_source_requires_matching_iex_raw_operand(self):
        raw = {FIRST:(Decimal("12.5"),)}
        reference = {FIRST:(Decimal("50.0"),)}
        proof = {"price":{"value":raw[FIRST][0],"source":"alpaca_sip_daily"},
                 "disclosed_shares":{"value":10,"source":"sec_edgar"}}
        args = (None,None,"0000000001","MSFT",date.fromisoformat(FIRST),raw,raw,reference)
        with patch.object(iex,"valuation_operand",return_value=(proof,None)) as validator:
            with self.assertRaises(ValueError):
                iex.iex_operand(*args,source="alpaca_sip_daily")
            validator.assert_not_called()
            result, error = iex.iex_operand(*args,source=iex.SOURCE)
            self.assertIsNone(error)
            self.assertEqual(result["price"],{"source":iex.SOURCE,"value":Decimal("12.5")})
            self.assertEqual(proof["price"]["source"],"alpaca_sip_daily")
            proof["price"]["value"]=Decimal("15.5")
            self.assertEqual(iex.iex_operand(*args,source=iex.SOURCE),
                             (None,"valuation_source_mismatch"))
