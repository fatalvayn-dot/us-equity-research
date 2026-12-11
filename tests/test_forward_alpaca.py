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


class AlpacaRecoveryTests(unittest.TestCase):
    def read(self, request, symbols=("AAPL", "SPY"), **kw):
        receipts = []
        bars, errors, counts, elapsed = a.collect_bars(
            symbols, SESSION, clock=lambda: NOW, credentials=("secret-key-123", "secret-value-456"),
            request=request, pause=kw.pop("pause", lambda _: None), receipts=receipts, **kw)
        return bars, errors, counts, receipts

    @staticmethod
    def payload(query, bad=None):
        return {"bars": {s: [{"t":"2026-12-04T05:00:00Z", "c": -1 if s == bad else 100}]
                         for s in query["symbols"].split(",")}}

    def test_isolate_one_invalid_price_and_recover_49_without_duplicates(self):
        symbols = [f"T{i:02}" for i in range(50)]
        calls = []
        def request(query, *_):
            calls.append(query["symbols"].split(","))
            return self.payload(query, "T24")
        bars, errors, counts, receipts = self.read(request, symbols)
        self.assertEqual(errors, {"T24":"ALPACA_GECERSIZ_FIYAT"})
        self.assertEqual({s for s, series in bars.items() if series}, set(symbols)-{"T24"})
        self.assertTrue(all(len(x) == 1 for s,x in bars.items() if s != "T24"))
        self.assertEqual(calls[0], symbols)
        self.assertLessEqual(len(calls), a.MAX_REQUESTS)
        self.assertEqual(counts["200"], sum(r["validated"] for r in receipts))
        self.assertGreater(sum(r["validation_failed"] for r in receipts), 0)
        self.assertEqual(receipts[0]["batch_index"], 1)
        self.assertEqual(receipts[0]["symbols"], symbols)
        self.assertEqual(receipts[0]["http_status"], 200)

    def test_unrequested_symbol(self):
        _, errors, counts, _ = self.read(lambda *_: {"bars":{"OTHER":[]}}, ("AAPL",))
        self.assertEqual(errors, {"AAPL":"ALPACA_ISTENMEYEN_SEMBOL"})
        self.assertEqual(counts["200"], 0)

    def test_duplicate_page_data_is_discarded(self):
        def request(query, *_):
            p = self.payload(query)
            p["next_page_token"] = "next" if "page_token" not in query else None
            return p
        bars, errors, counts, receipts = self.read(request, ("AAPL",))
        self.assertEqual(errors, {"AAPL":"ALPACA_TEKRAR_VERI"})
        self.assertEqual(bars["AAPL"], {})
        self.assertEqual(counts["200"], 1)
        self.assertEqual(sum(r["validation_failed"] for r in receipts), 1)

    def test_bad_pagination(self):
        _, errors, _, _ = self.read(lambda *_: {"bars": {}, "next_page_token": []}, ("AAPL",))
        self.assertEqual(errors["AAPL"], "ALPACA_SAYFALAMA")

    def test_network_error(self):
        from urllib.error import URLError
        def request(*_):
            raise URLError("connection reset")
        _, errors, counts, receipts = self.read(request, ("AAPL",))
        self.assertEqual(errors["AAPL"], "ALPACA_AG")
        self.assertIsNone(receipts[0]["http_status"])
        self.assertEqual(receipts[0]["exception_type"], "URLError")
        self.assertEqual(counts["200"], 0)

    def test_json_error(self):
        import json
        def request(*_):
            raise json.JSONDecodeError("bad JSON", "bad", 0)
        _, errors, counts, receipts = self.read(request, ("AAPL",))
        self.assertEqual(errors["AAPL"], "ALPACA_JSON")
        self.assertEqual(sum(r["validation_failed"] for r in receipts), 1)

    def test_budget_exhaustion_does_not_label_remaining_invalid(self):
        tick = [0.]
        def request(query, *_):
            tick[0] += 2
            return self.payload(query, "AAPL")
        bars, errors, _, _ = self.read(request, total_budget=2, timer=lambda: tick[0])
        self.assertEqual(set(errors.values()), {"ALPACA_BUTCE_BITTI"})
        self.assertEqual(bars, {"AAPL":{}, "SPY":{}})

    def test_request_cap_and_pacing(self):
        pauses = []
        with patch.object(a, "MAX_REQUESTS", 2):
            bars, errors, _, receipts = self.read(
                lambda q,*_: self.payload(q, "AAPL"), pause=pauses.append)
        self.assertEqual(len(receipts), 2)
        self.assertEqual(errors["SPY"], "ALPACA_BUTCE_BITTI")
        self.assertTrue(all(p >= a.PACE for p in pauses))

    def test_error_receipt_never_contains_credentials_headers_or_prices(self):
        import io, json
        def request(*_):
            raise HTTPError(a.URL, 403, "secret-key-123",
                {"Authorization":"Bearer hidden-token"}, io.BytesIO(
                    b'{"message":"APCA-API-SECRET-KEY: secret-value-456 Authorization: Bearer hidden-token"}'))
        _, _, _, receipts = self.read(request, ("AAPL",))
        dumped = json.dumps(receipts)
        for secret in ("secret-key-123","secret-value-456","hidden-token","Authorization","APCA-API-SECRET-KEY"):
            self.assertNotIn(secret, dumped)
        self.assertEqual(receipts[0]["http_status"],403)
        self.assertLessEqual(len(receipts[0]["body_prefix"] or ""),300)

    def test_safe_http_error_body_and_status_are_retained(self):
        import io
        def request(*_):
            raise HTTPError(a.URL, 400, "Bad Request", None, io.BytesIO(b'{"message":"invalid symbol"}'))
        _, errors, counts, receipts = self.read(request, ("AAPL",))
        self.assertEqual(errors["AAPL"], "ALPACA_HTTP_400")
        self.assertEqual(counts["400"], 1)
        self.assertIn("invalid symbol", receipts[0]["body_prefix"])

    def test_receipts_reach_close_proof_without_changing_ledger(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d, patch.object(cli, "closing_run") as run:
            def closing(path, now, report, **kw):
                report(("SPY",))
                return {"status":"ATLANDI"}
            run.side_effect = closing
            with patch.object(cli, "select_closing_session", return_value=None), patch.object(cli, "read", return_value=([],b"")):
                proof = cli.execute(Path(d)/"journal", NOW, "fixture",
                    market=lambda _: {"alpaca_batch_receipts":[{"batch_index":1}]})
            self.assertEqual(proof["alpaca_batch_receipts"], [{"batch_index":1}])
            self.assertFalse((Path(d)/"journal").exists())


    def test_escaped_and_unknown_header_values_fail_closed(self):
        import io, json
        for body in (b'{"message":"\u0073ecret-key-123"}',
                     b'{"message":"X-Custom-Header: hidden-value"}',
                     b'{"message":"unknownopaque"}',
                     b'{"message":"invalid symbol", "bars":{"AAPL":[{"c":123.45}]}}'):
            def request(*_):
                raise HTTPError(a.URL, 400, "Bad Request", None, io.BytesIO(body))
            _, _, _, receipts = self.read(request, ("AAPL",))
            self.assertEqual(receipts[0]["body_prefix"], "[redacted]")
            for secret in ("secret-key-123", "hidden-value", "unknownopaque", "123.45"):
                self.assertNotIn(secret, json.dumps(receipts))

    def test_real_fetch_oversize_and_json_are_offline_and_safe(self):
        from unittest.mock import MagicMock
        for raw, code in ((b"x"*4_000_001, "ALPACA_BOYUT_ASIMI"),
                          (b"invalid response", "ALPACA_JSON")):
            opener = MagicMock()
            response = opener.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = raw
            with patch.object(a, "build_opener", return_value=opener):
                _, errors, counts, receipts = self.read(a.fetch, ("AAPL",))
            self.assertEqual(errors["AAPL"], code)
            self.assertEqual(counts["200"], 0)
            self.assertTrue(receipts[0]["validation_failed"])
            self.assertNotIn("secret-key-123", str(receipts))

    def test_collect_exports_receipts_and_separate_invalid_counter(self):
        from unittest.mock import MagicMock
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"bars":{"AAPL":[{"t":"2026-12-04T05:00:00Z","c":-1}]}}'
        with patch.object(a, "build_opener", return_value=opener), patch.dict(os.environ,
                {"ALPACA_API_KEY_ID":"fixture-key", "ALPACA_API_SECRET_KEY":"fixture-secret"}):
            proof = a.collect(NOW, ["AAPL"], session=SESSION)
        self.assertEqual(proof["alpaca_invalid_response_count"], 1)
        self.assertEqual(proof["market_provider_http_counts"][a.SOURCE]["200"], 0)
        self.assertTrue(all(k.isdecimal() for k in proof["market_provider_http_counts"][a.SOURCE]))
        self.assertEqual(proof["alpaca_batch_receipts"][0]["body_prefix"], None)
        self.assertEqual(proof["forecasts"], [])


    def test_missing_bars_envelope_is_not_http_200_validated(self):
        _, errors, counts, receipts = self.read(lambda *_: {"message":"invalid symbol"}, ("AAPL",))
        self.assertEqual(errors["AAPL"], "ALPACA_JSON")
        self.assertEqual(counts["200"], 0)
        self.assertTrue(receipts[0]["validation_failed"])
