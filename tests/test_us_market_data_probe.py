"""Ağsız prova sözleşmesi; gerçek sağlayıcı veya kanıt koşusu değildir."""
from datetime import datetime
from pathlib import Path
import json
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from scripts import us_market_data_probe as m


WEEKEND = "2026-12-06T09:20:00+00:00"
TIME = datetime.fromisoformat(WEEKEND)


def scores():
    return {"model_version": "test-only", "reference_at": "2026-12-05T14:00:00+00:00",
            "scores": [{"symbol": symbol, "score_type": "preliminary", "score": "50"}
                       for symbol in [*m.PINS, *[f"TEST{i:02}" for i in range(15)]]]}


def yahoo(symbol="SPY", dates=("2026-12-04",), close=100):
    times = [int(datetime.fromisoformat(day + "T14:30:00+00:00").timestamp()) for day in dates]
    return json.dumps({"chart":{"error": None, "result":[{"meta": {
        "symbol": symbol, "currency": "USD", "instrumentType": "ETF" if symbol == "SPY" else "EQUITY",
        "exchangeTimezoneName": "America/New_York", "dataGranularity": "1d"},
        "timestamp": times, "indicators": {"quote": [{"close": [close] * len(times)}]},
        }]}}).encode()


def stooq(day="2026-12-04"):
    return f"Date,Open,High,Low,Close,Volume\n{day},100,101,99,100,1000\n".encode()


class MarketDataProbeTests(unittest.TestCase):
    def test_current_input_prefers_canonical_manifest_and_never_masks_invalid(self):
        root = Path("/project")
        official = root / m.SCORE_INPUT_PATH
        with patch.object(Path, "is_file", return_value=True), patch.object(m, "load_score_input") as loader:
            self.assertIs(m.current_score_input(root), loader.return_value)
            loader.assert_called_once_with(official, root=root)
            loader.side_effect = ValueError("invalid manifest")
            with self.assertRaisesRegex(ValueError, "invalid manifest"):
                m.current_score_input(root)
            self.assertEqual(loader.call_count, 2)
        with patch.object(Path, "is_file", return_value=False), patch.object(m, "load_score_input") as loader:
            m.current_score_input(root)
            loader.assert_called_once_with(None, root=root)

    def test_sample_is_stable_unique_and_excludes_unscored(self):
        rows = scores()["scores"]
        original = m.sample_symbols(rows)
        self.assertEqual(original[:3], list(m.PINS))
        self.assertEqual(len(set(original)), 13)
        extra = dict(symbol="UNSCORED", score_type="unscored", score=None)
        self.assertEqual(original, m.sample_symbols([extra, *reversed(rows), *rows]))
        with self.assertRaises(ValueError):
            m.sample_symbols(rows[:5])

    def test_calendar_weekend_holiday_open_and_inclusive_early_close(self):
        def check(clock, date, is_open):
            observed, open_status = m.completed_session(clock)
            self.assertEqual((observed.isoformat(), open_status), (date, is_open))
        check(WEEKEND, "2026-12-04", False)
        check("2026-12-07T15:00:00+00:00", "2026-12-04", True)
        check("2026-12-07T21:00:00+00:00", "2026-12-07", False)
        check("2026-12-24T17:59:59+00:00", "2026-12-23", True)
        check("2026-12-24T18:00:00+00:00", "2026-12-24", False)
        check("2026-12-25T21:00:00+00:00", "2026-12-24", False)

    def test_incomplete_bar_ignored_without_staleness(self):
        now = datetime.fromisoformat("2026-12-07T16:00:00+00:00")
        expected, _ = m.completed_session(now)
        for source, body in (
            (m.SOURCES[0], yahoo(dates=("2026-12-04", "2026-12-07"))),
            (m.SOURCES[1], stooq()+b"2026-12-07,100,101,99,100,10\n"),
        ):
            result = m._decode(source, "SPY", 200, body, now, expected)
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["last_bar_date"], "2026-12-04")
            self.assertEqual(result["incomplete_bars_ignored"], 1)
            self.assertEqual(result["session_lag"], 0)

    def test_statuses_preserve_transport_and_semantic_errors_separately(self):
        expected, _ = m.completed_session(TIME)
        cases = [
            (m.SOURCES[0], 429, b"", "rate_limited", 429),
            (m.SOURCES[1], 403, b"", "forbidden", 403),
            (m.SOURCES[0], 200, b'{"chart":{"error":{"code":"Too Many Requests"}}}', "rate_limited", 429),
            (m.SOURCES[1], 200, b"Exceeded the daily hits limit", "rate_limited", 429),
            (m.SOURCES[1], 200, b"No data", "empty", None),
            (m.SOURCES[1], 200, b"<!DOCTYPE html>This site requires JavaScript to verify your browser.",
             "access_challenge", None),
            (m.SOURCES[0], 200, yahoo("MSFT"), "unexpected_series_identity", None),
            (m.SOURCES[0], 200, b"{", "malformed", None),
        ]
        for source, code, response, status, semantic in cases:
            with self.subTest(status=status, code=code):
                row = m._decode(source, "SPY", code, response, TIME, expected)
                self.assertEqual((row["status"], row["http_status"], row["semantic_http_status"]),
                                 (status, code, semantic))

    def test_stale_lag_is_regular_sessions_not_calendar_days(self):
        now = datetime.fromisoformat("2026-12-07T22:00:00+00:00")
        expected, _ = m.completed_session(now)
        stale = m._decode(m.SOURCES[1], "SPY", 200, stooq(), now, expected)
        self.assertEqual((stale["status"], stale["session_lag"], stale["last_bar_date"]),
                         ("stale", 1, "2026-12-04"))
        older = m._decode(m.SOURCES[1], "SPY", 200, stooq("2026-11-30"), now, expected)
        self.assertEqual((older["status"], older["session_lag"]), ("stale", None))

    def test_fallback_coverage_12_of_13_passes_only_if_spy_is_ok(self):
        for optional_missing, outcome in (("aapl.us", "pass"), ("spy.us", "fail")):
            calls = []
            def fetch(url, timeout):
                calls.append(url)
                self.assertEqual(timeout, 12)
                if "yahoo" in url:
                    return 403, b"access denied"
                symbol = parse_qs(urlsplit(url).query)["s"][0]
                return 200, b"No data" if symbol == optional_missing else stooq()
            report = m.probe(scores(), now=TIME, fetch=fetch, wait=lambda _: None, diagnostic_sources=m.SOURCES)
            self.assertEqual(report["status"], outcome)
            self.assertEqual(report["successful_count"], 12)
            self.assertEqual(report["coverage_pct"], 92.31)
            self.assertEqual(report["spy_ok"], outcome == "pass")
            self.assertEqual(sum("yahoo" in c for c in calls), 1)
            self.assertEqual(report["rows"][1]["attempts"][0]["status"], "not_attempted_provider_halted")
            self.assertIsInstance(report["rows"][0]["attempts"][0]["latency_ms"], (int, float))

    def test_browser_challenge_stops_source_without_retry(self):
        attempts = []
        def fetch(url, timeout):
            attempts.append(url)
            if "stooq" in url:
                return 200, b"<html>This site requires JavaScript to verify your browser.</html>"
            return 200, yahoo(urlsplit(url).path.rsplit("/", 1)[-1])
        report = m.probe(scores(), now=TIME, fetch=fetch, wait=lambda _: None, diagnostic_sources=m.SOURCES)
        self.assertEqual((report["status"], report["successful_count"]), ("pass", 13))
        self.assertEqual(report["halted_providers"], {"stooq_daily": "access_challenge"})
        self.assertEqual(sum("stooq" in url for url in attempts), 1)

    def test_live_fetcher_same_sample_requires_spy_and_adjusted_path(self):
        expected, _ = m.completed_session(TIME)
        symbols = m.sample_symbols(scores()["scores"])
        for unavailable, status in (("SPY", "fail"), ("AAPL", "pass")):
            calls = []
            def live_fetch(symbol, session):
                calls.append((symbol, session))
                if symbol == unavailable:
                    raise ValueError("current adjusted close unavailable")
            with patch.object(m, "fetch_market_observation", live_fetch):
                r = m.live_compatibility(symbols, expected, wait=lambda _: None)
            self.assertEqual((r["status"], r["successful_count"], r["spy_ok"]),
                             (status, 12, unavailable != "SPY"))
            self.assertEqual(calls, [(symbol, "2026-12-04") for symbol in symbols])
            self.assertEqual(r["rows"][symbols.index(unavailable)]["status"],
                             "live_series_unavailable")

    def test_live_provider_denial_halts_both_probe_lanes(self):
        expected, _ = m.completed_session(TIME)
        symbols = m.sample_symbols(scores()["scores"])
        for code, reason in ((403, "forbidden"), (429, "rate_limited")):
            def denied(symbol, session):
                raise HTTPError("https://example.test", code, "denied", None, None)
            with patch.object(m, "fetch_market_observation", side_effect=denied) as live:
                r = m.live_compatibility(symbols, expected, wait=lambda _: None)
                live.assert_called_once_with("SPY", "2026-12-04")
            self.assertEqual(r["halted_reason"], reason)
            self.assertEqual(r["rows"][0]["http_status"], code)
            def raw(url, timeout):
                self.assertIn("stooq", url)
                return 200, stooq()
            d = m.probe(scores(), now=TIME, fetch=raw, wait=lambda _: None,
                        initial_halted={m.SOURCES[0]: r["halted_reason"]}, diagnostic_sources=m.SOURCES)
            self.assertEqual(d["status"], "pass")
            self.assertEqual(r["status"], "fail")

    def test_11_of_13_fails_and_retry_is_provider_budgeted(self):
        attempts = []
        def fetch(url, timeout):
            attempts.append(url)
            if "yahoo" in url:
                return 503, b"unavailable"
            symbol = parse_qs(urlsplit(url).query)["s"][0]
            return 200, b"No data" if symbol in ("aapl.us", "msft.us") else stooq()
        report = m.probe(scores(), now=TIME, fetch=fetch, wait=lambda _: None, diagnostic_sources=m.SOURCES)
        self.assertEqual((report["status"], report["successful_count"], report["spy_ok"]),
                         ("fail", 11, True))
        self.assertEqual(sum("yahoo" in u for u in attempts), 14)
        self.assertEqual(len(report["rows"][0]["attempts"]), 3)
