from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch
import unittest

from scripts.forward_closing import collect, yahoo_chart_url
from scripts.us_forward_volume_probe import AUTH_ENV, BLOCKED, main, volume_probe
from scripts import us_market_data_probe

NOW = datetime(2026, 12, 7, 16, tzinfo=timezone.utc)


class VolumeProbeTests(unittest.TestCase):
    def test_exact_inputs_same_collector_latest_completed_session_and_667_targets(self):
        def fake_collect(now, symbols, *, session):
            self.assertEqual(now, NOW)
            self.assertEqual(session, "2026-12-04")  # NY is currently open; Friday only.
            self.assertEqual((len(set(symbols)), symbols[0]), (667, "SPY"))
            return {"generated_at_utc": NOW.isoformat(),
                    "forecasts": [{"symbol": s, "as_of": session, "source": "yahoo_chart_daily"}
                                  for s in symbols[:601]],
                    "pending_symbols": {s: ["http_429"] for s in symbols[601:]},
                    "market_provider_http_counts": {"yahoo_chart_daily": {"429": 1, "403": 0},
                                                    "stooq_daily": {"429": 0, "403": 0}}}
        receipt = volume_probe(now=NOW, collect_market=fake_collect, timer=iter([10, 12.5]).__next__)
        self.assertEqual(receipt["status"], "pass")
        self.assertEqual((receipt["elapsed_seconds"], receipt["journal_writes"]), (2.5, 0))
        self.assertEqual(receipt["source_distribution"], {"yahoo_chart_daily": 601})
        self.assertEqual(receipt["market_source_chain"]["mode"], "single_source")
        self.assertEqual(receipt["market_policy"]["pace_seconds"], 0.35)

    def test_bad_input_never_calls_market(self):
        def fail(*args, **kwargs):
            self.fail("unverified universe must not contact market data")
        with TemporaryDirectory() as folder:
            override = Path(folder) / "modified.json"
            override.write_text("{}")
            with self.assertRaisesRegex(ValueError, "byte-exact"):
                volume_probe(now=NOW, universe_path=override, collect_market=fail)

    def test_even_fullish_coverage_does_not_pass_without_spy(self):
        def fake_collect(now, symbols, *, session):
            return {"generated_at_utc": NOW.isoformat(),
                    "forecasts": [{"symbol": s, "as_of": session, "source": "yahoo_chart_daily"}
                                  for s in symbols[1:]],
                    "pending_symbols": {"SPY": ["http_403"]},
                    "market_provider_http_counts": {"yahoo_chart_daily": {"429": 0, "403": 1},
                                                    "stooq_daily": {"429": 0, "403": 0}}}
        receipt = volume_probe(now=NOW, collect_market=fake_collect)
        self.assertFalse(receipt["spy_ok"])
        self.assertEqual(receipt["status"], "fail")

    def test_yahoo_ends_at_next_ny_midnight_to_exclude_unfinished_session(self):
        params = parse_qs(urlparse(yahoo_chart_url("SPY", "2026-12-04")).query)
        cutoff = datetime.fromtimestamp(int(params["period2"][0]), timezone.utc)
        self.assertEqual(cutoff.isoformat(), "2026-12-05T05:00:00+00:00")
        self.assertEqual(params["interval"], ["1d"])
        self.assertRaises(ValueError, yahoo_chart_url, "SPY", "2026-12-06")

    def test_default_collect_never_calls_stooq_when_yahoo_fails(self):
        def missing(symbol, session):
            raise ValueError("no current NY bar")
        with patch("scripts.forward_closing.fetch_market_observation", side_effect=missing), \
             patch("scripts.stooq_forward_prices.fetch_market_observation") as secondary:
            result = collect(NOW, ["SPY"], retry_delays=(), session="2026-12-04")
        secondary.assert_not_called()
        self.assertEqual(result["forecasts"], [])
        self.assertEqual(result["market_source_chain"]["enabled"], ["yahoo_chart_daily"])

    def test_default_raw_probe_never_contacts_stooq(self):
        calls = []
        def failed(url, timeout):
            calls.append(url)
            return (403, b"")
        scores = us_market_data_probe.current_score_input()
        r = us_market_data_probe.probe(scores, now=NOW, fetch=failed, wait=lambda _: None)
        self.assertEqual(len(calls), 1)
        self.assertIn("query1.finance.yahoo.com", calls[0])
        self.assertEqual(r["successful_count"], 0)

    def test_blocked_cli_makes_no_network_request_and_does_not_invent_counters(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "proof.json"
            with patch.dict("os.environ", {AUTH_ENV: ""}), \
                 patch("sys.argv", ["volume-probe", "--out", str(path)]), \
                 patch("scripts.us_forward_volume_probe.volume_probe") as network:
                self.assertEqual(main(), 3)
            network.assert_not_called()
            r = json.loads(path.read_text())
            self.assertEqual((r["status"], r["requested_count"]), (BLOCKED, 667))
            self.assertFalse(r["market_requests_attempted"])
            self.assertIsNone(r["market_provider_http_counts"])
            self.assertIsNone(r["successful_count"])
