"""Replay the clock at the failed 29 Dec rotation without contacting a provider."""
from datetime import date, datetime, timezone
import os
import unittest
from unittest.mock import patch

from scripts import rotating_preliminary_v3 as rotation
from scripts import sp_shariah_screen as participation


class CutoffTests(unittest.TestCase):
    def setUp(self):
        self.session = date(2026, 12, 29)
        self.now = datetime(2026, 12, 30, 3, 18, 28, tzinfo=timezone.utc)

    def test_no_query_reaches_future_or_recent_interval(self):
        queries = []

        def request(query, *_):
            queries.append((query["feed"], query["adjustment"], query["end"]))
            return {"bars": {}, "next_page_token": None}

        with patch.object(rotation, "sleep"), patch.object(participation, "sleep"), \
                patch.object(rotation, "alpaca_fetch", request), \
                patch.dict(os.environ, ALPACA_API_KEY_ID="test", ALPACA_API_SECRET_KEY="test"), \
                patch.object(rotation, "market_now", return_value=self.now, create=True):
            deadline = rotation.monotonic() + 300
            for adjustment in ("raw", "split", "all"):
                rotation.rotation_market_pages(["SPY"], self.session, adjustment,
                                               ("test", "test"), deadline)
            rotation.market_pages(["SPY"], self.session, "raw", ("test", "test"), deadline)
            participation.history(["AAA"], self.session, deadline)
        self.assertEqual(len(queries), 6)
        for feed, _, end in queries:
            self.assertEqual(feed, "sip")
            self.assertEqual(rotation.utc(end).isoformat(), "2026-12-30T03:02:28+00:00")

    def test_no_network_before_delay_or_on_holiday(self):
        with patch.object(rotation, "market_now", return_value=self.now, create=True), \
                patch.object(rotation, "alpaca_fetch") as network, patch.object(rotation, "sleep"):
            for target in (date(2026,12,30), date(2026,12,25)):
                out, errors, receipts = rotation.rotation_market_pages(
                    ["AAA"], target, "raw", ("test", "test"), rotation.monotonic()+90)
                self.assertEqual((out, errors, receipts), ({}, {"AAA":"market_unavailable"}, []))
            network.assert_not_called()

    def test_early_close_and_historical_day_boundaries(self):
        d = date(2026, 12, 24)
        self.assertIsNone(rotation.delayed_end(d, "2026-12-24T18:15:59Z"))
        self.assertEqual(rotation.delayed_end(d, "2026-12-24T18:16:00Z"),
                         rotation.close_for(d))
        self.assertEqual(rotation.delayed_end(d, self.now).isoformat(), "2026-12-25T04:59:59+00:00")
        with self.assertRaises(ValueError):
            rotation.delayed_end(d, datetime(2026, 12, 25))
