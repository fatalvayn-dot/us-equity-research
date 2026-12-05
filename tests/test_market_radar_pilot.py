"""Offline deterministic pilot tests, no network or account credentials."""
import json
import unittest
from datetime import date, timedelta
from unittest.mock import patch
from scripts.market_radar_pilot import (LegacyEvaluationDisabled, evaluate, evaluate_shadow,
                                       news_digest, run, signal)

def prices(n=30, rate=0.01):
    d=date(2026, 8, 1)
    return [{"date": (d+timedelta(days=i)).isoformat(), "close": round(100*(1+rate)**i, 6)} for i in range(n)]

class MarketRadarPilotTests(unittest.TestCase):
    def test_uptrend(self):
        out=signal(prices())
        self.assertEqual(out["direction"], "yukari")
        self.assertIsNone(out["confidence"])
        self.assertFalse(out["investment_advice"])

    def test_decline(self):
        self.assertEqual(signal(prices(rate=-0.01))["direction"], "asagi")

    def test_missing_data_rejected(self):
        with self.assertRaises(ValueError):
            signal(prices(n=21))

    def test_legacy_entry_has_explicit_error(self):
        old = {"symbol": "SPY", "as_of": "2026-08-01", "direction": "yukari",
               "observed_at_utc": "2026-08-04T22:00:00+00:00"}
        with self.assertRaisesRegex(LegacyEvaluationDisabled, "Eski evaluate"):
            evaluate([old], {"SPY": prices()})

    def test_old_entry_is_rejected_and_next_close_is_used(self):
        old = {"symbol": "SPY", "as_of": "2026-08-03", "direction": "yukari",
               "observed_at_utc": "2026-08-04T22:00:00+00:00", "horizon_sessions": 1}
        days = ["2026-08-03", "2026-08-04", "2026-08-05", "2026-08-06", "2026-08-07"]
        evidence = {"SPY": {"symbol": "SPY", "available_at": "2026-08-06T21:00:00+00:00",
            "sessions": [{"date": day, "close_at": day + "T20:00:00+00:00"} for day in days],
            "bars": [dict(date=day, close=100 + i, adjustment="splits_and_dividends",
                          source_url="https://example.com/series", source_sha256="a" * 64,
                          currency="USD") for i, day in enumerate(days)]}}
        options = {"now": "2026-08-06T22:00:00+00:00"}
        for guess in ("2026-08-03T20:00:00+00:00", old["observed_at_utc"]):
            result, = evaluate_shadow([dict(old, entry_close_at=guess)], evidence, **options)
            self.assertEqual(result["status"], "invalid_prepublication_entry")
            self.assertNotIn("return", result)
        late_guess = "2026-08-06T20:00:00+00:00"
        result, = evaluate_shadow([dict(old, entry_close_at=late_guess)], evidence, **options)
        self.assertEqual(result["status"], "invalid_entry_not_first_postpublication_close")
        result, = evaluate_shadow([old], evidence, **options)
        self.assertEqual(result["status"], "evaluated_shadow_only")
        self.assertEqual(result["entry_close_at"], "2026-08-05T20:00:00+00:00")
        self.assertEqual(result["exit_close_at"], "2026-08-06T20:00:00+00:00")
        self.assertEqual(result["decision_weight"], 0)
        self.assertNotIn("hit", result)
        evidence["SPY"]["available_at"] = "2026-08-05T21:00:00+00:00"
        result, = evaluate_shadow([old], evidence, now="2026-08-06T19:00:00+00:00")
        self.assertEqual(result["status"], "adjusted_price_evidence_pending")
        self.assertNotIn("return", result)
        result, = evaluate_shadow([old], evidence, **options)
        self.assertEqual(result["status"], "adjusted_source_predates_exit")
        self.assertNotIn("return", result)

    def test_pilot_routes_review_only_through_adjusted_evidence(self):
        old = {"symbol": "SPY", "as_of": "2026-08-03", "direction": "yukari",
               "observed_at_utc": "2026-08-04T22:00:00+00:00", "horizon_sessions": 1}
        evidence = {"SPY": {"symbol": "SPY", "available_at": "2026-08-05T21:00:00+00:00",
                    "sessions": [], "bars": []}}
        with patch("scripts.market_radar_pilot.fetch_yfinance", return_value=prices()), \
             patch("scripts.market_radar_pilot.pathlib.Path.read_text",
                   return_value=json.dumps([old])), \
             patch("scripts.market_radar_pilot.evaluate_adjusted_shadow",
                   return_value={"status": "adjusted_price_evidence_pending"}) as guard:
            result = run(prior="prior.json", adjusted_evidence=evidence)
        guard.assert_called_once_with(old["observed_at_utc"], [], [], 1)
        self.assertEqual(result["evaluation"][0]["status"], "adjusted_price_evidence_pending")
        self.assertEqual(result["evaluation"][0]["decision_weight"], 0)

    def test_fixture_cannot_reenable_legacy_evaluation(self):
        old = {"symbol": "SPY", "as_of": "2026-08-03", "direction": "yukari"}
        with patch("scripts.market_radar_pilot.load_fixture", return_value={"SPY": prices()}), \
             patch("scripts.market_radar_pilot.pathlib.Path.read_text",
                   return_value=json.dumps([old])):
            result = run(fixture="fixture.json", prior="prior.json")
        self.assertEqual(result["evaluation"][0]["status"], "pending_adjusted_execution_evidence")
        with self.assertRaisesRegex(ValueError, "Test kipi"):
            run(fixture="fixture.json", adjusted_evidence={})

    def test_rss_dated_news_preserves_source_hash_and_prevents_future_leak(self):
        from unittest.mock import patch
        from datetime import datetime, timezone, timedelta
        from email.utils import format_datetime
        import hashlib
        now = datetime.now(timezone.utc)
        past = format_datetime(now-timedelta(days=1))
        future = format_datetime(now+timedelta(days=1))
        xml = ('<rss><channel><item><title>Apple tariff update</title>'
               '<pubDate>'+past+'</pubDate><link>https://example.org/1</link></item>'
               '<item><title>Apple future embargo</title><pubDate>'+future+
               '</pubDate></item><item><title>Apple undated rumor</title></item>'
               '</channel></rss>').encode()
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return xml
        with patch("scripts.market_radar_pilot.urllib.request.urlopen",
                   return_value=FakeResponse()):
            result = news_digest("https://news.example/rss")
        self.assertEqual(result["source_sha256"], hashlib.sha256(xml).hexdigest())
        self.assertEqual(result["dated_items"], 1)
        self.assertEqual(result["undated_items"], 1)
        self.assertEqual(result["future_dated_excluded"], 1)
        self.assertEqual(result["risk_count"], 1)
        self.assertFalse(result["event_price_impact_validated"])
        self.assertEqual(len(result["items"]), 2)

    def test_rss_missing_dates_cannot_be_claimed_as_time_validated(self):
        from unittest.mock import patch
        xml = b'<rss><channel><item><title>Apple news</title></item></channel></rss>'
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return xml
        with patch("scripts.market_radar_pilot.urllib.request.urlopen",
                   return_value=FakeResponse()):
            result = news_digest("https://news.example/rss")
        self.assertEqual(result["dated_items"], 0)
        self.assertEqual(result["undated_items"], 1)
        self.assertIsNone(result["items"][0]["published_at_utc"])

    def test_live_does_not_publish_unadjusted_legacy_results(self):
        old = [{"symbol": "SPY", "as_of": "2026-08-04", "direction": "yukari"}]
        with patch("scripts.market_radar_pilot.pathlib.Path.read_text", return_value=json.dumps(old)), \
             patch("scripts.market_radar_pilot.fetch_yfinance", return_value=prices()):
            result = run(prior="prior.json")
        self.assertEqual(result["decision_weight"], 0)
        self.assertEqual(result["evaluation"][0]["status"], "pending_adjusted_execution_evidence")
        self.assertNotIn("hit", result["evaluation"][0])

    def test_empty_fixture_not_fabricated(self):
        with patch("scripts.market_radar_pilot.pathlib.Path.read_text", return_value="{}"):
            result = run(fixture="sample.json")
        self.assertEqual(result["forecasts"], [])
        self.assertEqual(result["coverage"]["bist"], "unavailable")


if __name__ == "__main__":
    unittest.main()
