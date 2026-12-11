import os
from datetime import datetime, timezone
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts import forward_alpaca as a, forward_closing as cli
from equity_research.forward_closing import _shadow_rows

NOW=datetime(2026,12,6,12,tzinfo=timezone.utc)
SESSION="2026-12-04"


class AlpacaTests(unittest.TestCase):
    def read(self, fetch, creds=("test","test"), **kw):
        return a.collect_bars(("AAPL","SPY"),SESSION,clock=lambda:NOW,
                              credentials=creds,request=fetch,pause=lambda _:None,**kw)

    def test_parameters_and_paginated_bar(self):
        requests=[]
        def request(params, headers, timeout):
            requests.append(dict(params))
            symbol = "SPY" if "page_token" in params else "AAPL"
            return {"bars": {symbol:[{"t":"2026-12-04T05:00:00Z","c":100}]},
                    "next_page_token": None if symbol=="SPY" else "next"}
        bars,errors,counts,_=self.read(request)
        self.assertEqual(bars,{"SPY":{SESSION:100},"AAPL":{SESSION:100}})
        self.assertEqual(errors,{})
        self.assertEqual(counts["200"],2)
        self.assertEqual(requests[0]["adjustment"],"all")
        self.assertEqual(requests[0]["feed"],"sip")
        self.assertEqual(requests[1]["page_token"],"next")

    def test_missing_credentials_never_send(self):
        def never(*_): self.fail("network")
        _,errors,counts,_=self.read(never,creds=(None,None))
        self.assertEqual(set(errors.values()),{"ALPACA_MISSING_SECRETS"})
        self.assertEqual(sum(counts.values()),0)

    def test_forbidden_not_retried_or_reported_as_missing(self):
        called=[]
        def deny(*_):
            called.append(True)
            raise HTTPError(a.URL,403,"do-not-print",None,None)
        _,errors,counts,_=self.read(deny)
        self.assertEqual(len(called),1)
        self.assertEqual(set(errors.values()),{"ALPACA_HTTP_403"})
        self.assertEqual(counts["403"],1)

    def test_default_fallback_off_and_no_permission(self):
        def primary(*_,**__):
            return {"forecasts":[],"pending_symbols":{"SPY":["bad"]},"market_provider_http_counts":{}}
        def never(*_,**__): self.fail("Yahoo")
        for env in ({},{"US_FORWARD_ENABLE_YAHOO_FALLBACK":"true"}):
            with patch.dict(os.environ,env,clear=True):
                out=cli.collect_primary(NOW,["SPY"],primary=primary,secondary=never)
                self.assertEqual(out["market_source_chain"]["enabled"],[a.SOURCE])
                self.assertEqual(out["market_source_chain"]["yahoo_fallback_blocked"],bool(env))

    def test_selected_session_is_forwarded_to_both_providers(self):
        calls = []
        def primary(now, symbols, *, session, total_budget):
            calls.append(("alpaca", session))
            return {"forecasts": [], "pending_symbols": {"SPY": ["missing"]}, "market_provider_http_counts": {}}
        def secondary(now, symbols, *, session, total_budget):
            calls.append(("yahoo", session))
            return {"forecasts": [], "pending_symbols": {"SPY": ["missing"]},
                    "market_provider_http_counts": {cli.YAHOO_SOURCE: {"429": 0, "403": 0}},
                    "generated_at_utc": now.isoformat()}
        with patch.dict(os.environ, {"US_FORWARD_ENABLE_YAHOO_FALLBACK": "true",
                                    "US_FORWARD_VOLUME_AUTHORIZED": "true"}, clear=True):
            cli.collect_primary(datetime(2026, 12, 9, 7, 35, tzinfo=timezone.utc), ["SPY"],
                                session="2026-12-08", primary=primary, secondary=secondary)
        self.assertEqual(calls, [("alpaca", "2026-12-08"), ("yahoo", "2026-12-08")])

    def test_public_ledger_excludes_alpaca_close(self):
        row={"symbol":"SPY","source":a.SOURCE,"asset_group":"benchmark","close":123.4,
             "history_sha256":"a"*64,"direction":"kararsiz","as_of":SESSION,
             "investment_advice":False,"method":"fixture"}
        rows=_shadow_rows({"forecasts":[row],"market_provider_http_counts":{}},{"SPY"},SESSION,
                          {"SPY":{}},dry_run=False)
        self.assertNotIn("observation_close",rows["SPY"])
        self.assertEqual(rows["SPY"]["observation_close_basis"],a.BASIS)

    def test_250_requires_matching_benchmark_dates(self):
        self.assertEqual(a.history_status({"SPY":{"a":1,"b":2},"E":{"a":1,"c":2}},{},"b",sessions=2)["E"]["result"],
                         "short_or_incomplete")
