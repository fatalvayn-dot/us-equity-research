from datetime import date, datetime, timedelta, timezone
from email.message import Message
from urllib.error import HTTPError
import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile

from equity_research.forward_closing import close_for
from scripts.forward_closing import collect, execute
from scripts.stooq_forward_prices import parse_history, source_url, ProviderAccessChallenge
from scripts.us_market_data_probe import live_compatibility

NOW = datetime(2026, 12, 7, 23, tzinfo=timezone.utc)
DAY = NOW.date()


class Clock:
    seconds = 0
    def monotonic(self):
        return self.seconds

    def wall_clock(self):
        return NOW + timedelta(seconds=self.seconds)

    def sleep(self, value):
        self.seconds += value


def response(status, retry=None):
    head = Message()
    if retry is not None:
        head["Retry-After"] = retry
    return HTTPError("https://example.com", status, str(status), head, None)


def observation(symbol, session):
    return {"symbol": symbol, "as_of": session}


def bars(end=DAY):
    start = end - timedelta(days=40)
    trading = [start + timedelta(days=n) for n in range(41) if
               (start + timedelta(days=n)).weekday() < 5
               and (start + timedelta(days=n)).isoformat() != "2026-11-26"]
    return b"Date,Open,High,Low,Close,Volume\n" + b"".join(
        f"{d},12,13,11,12.5,1000\n".encode() for d in trading)


class MarketSourcesTest(unittest.TestCase):
    def options(self, clock, **kw):
        return dict(max_workers=1, pace_seconds=0, fallback_pace=0, sleep_fn=clock.sleep,
                    clock=clock.wall_clock, monotonic_fn=clock.monotonic, **kw)

    def test_yahoo_retry_after_global_then_progressively_paced(self):
        timer, calls = Clock(), []
        def fetch(symbol, session):
            calls.append((symbol, timer.seconds))
            if len(calls) == 1:
                raise response(429, "120")
            return observation(symbol, session)
        report = collect(NOW, ["SPY", "AAPL"], fetch=fetch, retry_delays=(60, 300, 900),
                         **self.options(timer))
        self.assertEqual(calls, [("SPY", 0), ("AAPL", 120), ("SPY", 180)])
        self.assertEqual(report["market_provider_http_counts"]["yahoo_chart_daily"]["429"], 1)
        self.assertEqual(report["market_yahoo_retry_not_before_utc"],
                         "2026-12-07T23:02:00+00:00")
        self.assertEqual({r["source"] for r in report["forecasts"]}, {"yahoo_chart_daily"})

    def test_forbidden_only_one_yahoo_call_and_stooq_used_for_missing(self):
        timer, calls, secondary = Clock(), [], []
        def fetch(symbol, session):
            calls.append(symbol)
            if symbol == "AAPL":
                raise response(403)
            return observation(symbol, session)
        def fallback(symbol, session):
            secondary.append(symbol)
            return observation(symbol, session)
        report = collect(NOW, ["SPY", "AAPL", "MSFT"], fetch=fetch, fallback_fetch=fallback,
                         **self.options(timer))
        self.assertEqual(calls, ["SPY", "AAPL"])
        self.assertEqual(secondary, ["AAPL", "MSFT"])
        self.assertEqual(report["market_provider_http_counts"],
                         {"yahoo_chart_daily": {"429": 0, "403": 1}, "stooq_daily": {"429": 0, "403": 0}})
        self.assertEqual({r["symbol"]: r["source"] for r in report["forecasts"]},
                         {"SPY": "yahoo_chart_daily", "AAPL": "stooq_daily", "MSFT": "stooq_daily"})

    def test_stooq_429_stops_without_polling_or_claiming_observation(self):
        timer, calls = Clock(), []
        def fallback(symbol, session):
            calls.append(symbol)
            raise response(429, "180")
        def denied(symbol, session):
            raise response(403)
        report = collect(NOW, ["SPY", "AAPL"], fetch=denied, fallback_fetch=fallback,
                         **self.options(timer))
        self.assertEqual(calls, ["SPY"])
        self.assertEqual(report["forecasts"], [])
        self.assertEqual(report["market_provider_http_counts"]["stooq_daily"]["429"], 1)
        self.assertIn("stooq:provider_halted_http_429", report["pending_symbols"]["AAPL"])

    def test_stooq_strict_us_csv_no_class_alias_html_stale_or_missing_session(self):
        self.assertIn("s=spy.us&i=d", source_url("SPY", DAY))
        self.assertRaises(ValueError, source_url, "BRK.B", DAY)
        self.assertGreaterEqual(len(parse_history(bars(), "SPY", DAY)), 22)
        self.assertRaises(ValueError, parse_history, bars(DAY - timedelta(days=3)), "SPY", DAY)
        self.assertRaises(ValueError, parse_history,
                          bars().replace(b"2026-12-04,12,13,11,12.5,1000\n", b""), "SPY", DAY)
        self.assertRaises(ValueError, parse_history,
                          bars() + b"2026-12-08,12,13,11,12.5,1000\n", "SPY", DAY)
        self.assertRaises(ProviderAccessChallenge, parse_history,
                          b"<html>Verify your browser</html>", "SPY", DAY)

    def test_probe_counts_only_actual_compatible_fallback(self):
        def denied(symbol, session):
            raise response(403)
        r = live_compatibility(["SPY", "AAPL"], DAY, fetch=denied, fallback_fetch=observation, wait=lambda _: None)
        self.assertEqual(r["status"], "pass")
        self.assertEqual(r["halted_providers"], {"yahoo_chart_daily": "forbidden"})
        self.assertEqual([row["source"] for row in r["rows"]], ["stooq_daily", "stooq_daily"])

    def test_new_slot_uses_prior_proven_cooldown_and_stooq_without_wait(self):
        timer, yahoo, secondary = Clock(), [], []
        def primary(symbol, session):
            yahoo.append(symbol)
            return observation(symbol, session)
        def fallback(symbol, session):
            secondary.append(symbol)
            return observation(symbol, session)
        with patch.dict("os.environ", {"US_CLOSE_YAHOO_NOT_BEFORE_UTC": "2026-12-08T00:15:00Z"}):
            report = collect(NOW, ["SPY", "AAPL"], fetch=primary, fallback_fetch=fallback,
                             **self.options(timer))
        self.assertEqual(yahoo, [])
        self.assertEqual(secondary, ["SPY", "AAPL"])
        self.assertEqual(timer.seconds, 0)
        self.assertEqual(report["market_yahoo_retry_not_before_utc"], "2026-12-08T00:15:00+00:00")

    def test_older_loaded_deadline_does_not_block_and_proof_keeps_new_max(self):
        timer, calls = Clock(), []
        def primary(symbol, session):
            calls.append(symbol)
            raise response(429, "7200")
        report = collect(NOW, ["SPY"], fetch=primary, yahoo_not_before="2026-12-07T22:45:00Z",
                         **self.options(timer))
        self.assertEqual(calls, ["SPY"])
        self.assertEqual(report["market_yahoo_retry_not_before_utc"], "2026-12-08T01:00:00+00:00")
        with tempfile.TemporaryDirectory() as folder:
            def fail(path, now, market, **kwargs):
                market(["SPY"])
                return {"status": "BAŞARISIZ", "shadow_hashes": []}
            with patch("scripts.forward_closing.closing_run", side_effect=fail):
                failed = execute(Path(folder) / "rows.jsonl", NOW, "run-id", market=lambda _: report)
        self.assertEqual(failed["market_yahoo_retry_not_before_utc"], report["market_yahoo_retry_not_before_utc"])
        self.assertEqual(failed["market_provider_http_counts"]["yahoo_chart_daily"]["429"], 1)
        self.assertEqual(failed["market_source_by_symbol"], {})
