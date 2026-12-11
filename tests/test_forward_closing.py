"""Offline acceptance of the same closing entry point used by GitHub Actions."""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from equity_research.forward_closing import (close_for, closing_run, closing_deadline, month_cohort_date, read, append_correction,
                                             PENDING_PRICE_RULE, STALE_SCORE_WARNING)
from scripts.forward_closing import collect, execute, fetch_market_observation
from scripts.verify_forward_close_proof import verify
from equity_research.forward_universe import ENTRY_KEY, VERSION_KEY, SCHEMA, fixture, from_history
from scripts.forward_score_input import load_scores, load_score_input

NOW = datetime.fromisoformat("2026-12-07T23:00:00+00:00")
SEEN = "2026-12-07T23:00:02+00:00"


def sample(direction="yukari", session="2026-12-07"):
    return {"generated_at_utc": SEEN, "mode": "live_attempt", "decision_weight": 0,
            "forecasts": [{"symbol": "AAPL", "asset_group": "ABD_HISSE", "as_of": session,
                           "source": "yahoo_chart_daily", "direction": direction, "close": 100,
                           "method": "momentum", "history_sha256": "a"*64, "investment_advice": False}]}


def score(**changes):
    row = {"symbol": "AAPL", "issuer_id": "0000320193", "model_version": "test",
           "score_type": "full", "score": 90, "coverage_pct": 100, "confidence": "high",
           "risk_flags": [], "score_source": "fixture:score", "puan_hesap_tarihi": "2026-12-03",
           "ranking_eligible": True,
           "decision_eligible": True}
    return dict(row, **changes)


def test_universe(rows, *, effective=NOW, dry=False):
    if dry:
        return fixture(rows, at=effective)
    return from_history({"schema": SCHEMA, "versions": [
        {"version": 1, "effective_at": effective.isoformat(), "manifest_sha256": "b"*64,
         "reason": "unit verification", "evidence": "offline test",
         "added": [[row["symbol"], row["issuer_id"]] for row in rows] + [["SPY", None]], "removed": []}]},
        "b"*64, rows, at=effective)


def decision(**changes):
    row = {"decision_eligible": True, "confidence": "high", "score_type": "full", "horizon_sessions": 21,
           "symbol": "AAPL", "decision_label": "BEKLE", "decision_category": "wait", "score": 90,
           "price_session": "2026-12-07", "record_price": 100, "price_source": "test-provenance",
           "target_price": 110, "reason": "test-valid-research-reason", "signal_layers": [],
           "coverage_pct": 100, "risk_flags": [], "model_version": "test"}
    return dict(row, **changes)


class ForwardClosingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "forward.jsonl"

    def run_with(self, report=None, **kwargs):
        kwargs.setdefault("scores", [score()])
        if kwargs["scores"]:
            kwargs.setdefault("universe", test_universe(kwargs["scores"]))
        return execute(self.path, NOW, "acceptance", market=lambda _: report or sample(), **kwargs)

    def test_first_close_writes_shadow_decision_and_run_proof(self):
        result = self.run_with(decisions=[decision()])
        self.assertEqual(result["status"], "KISMİ")
        self.assertEqual(result["new_shadow_count"], 1)
        self.assertEqual((result["observed_shadow_count"], result["target_shadow_count"],
                          result["shadow_coverage_pct"]), (1, 2, 50.0))
        rows, _ = read(self.path)
        self.assertEqual([r["kind"] for r in rows], ["shadow_prediction", "score_snapshot", "decision", "closing_run"])
        self.assertEqual(result["shadow_hashes"], [rows[0]["hash"]])
        self.assertEqual(result["journal_head"], rows[-1]["hash"])
        self.assertEqual(rows[0]["entry_rule"], PENDING_PRICE_RULE)
        self.assertEqual(rows[0]["entry_price_status"], "pending")
        self.assertNotIn("entry_price", rows[0])
        self.assertEqual(rows[0]["decision_weight"], 0)
        self.assertEqual(result["snapshot_hashes"], [rows[1]["hash"]])
        self.assertEqual(rows[1]["horizons_sessions"], [21, 63, 126])
        self.assertEqual(rows[1]["kohort_tarihi"], "2026-12-01")
        self.assertFalse(rows[1]["kohort_uygun"])
        self.assertEqual(rows[1]["puan_hesap_tarihi"], "2026-12-03")
        self.assertEqual(rows[2]["issuer_id"], rows[1]["issuer_id"])
        self.assertEqual(rows[2]["kohort_tarihi"], "2026-12-01")
        self.assertIsNone(rows[1]["target_price"])
        self.assertTrue(rows[2]["research_hypothesis"])
        self.assertFalse(rows[1]["investment_order"])

    def test_live_market_source_and_cooldown_are_sealed_in_acceptance(self):
        market = sample()
        market["forecasts"][0]["source"] = "stooq_daily"
        market["market_provider_http_counts"] = {
            "yahoo_chart_daily": {"429": 1, "403": 0}, "stooq_daily": {"429": 0, "403": 0}}
        market["market_yahoo_retry_not_before_utc"] = "2026-12-08T00:30:00Z"
        result = self.run_with(market)
        self.assertEqual(result["market_source_by_symbol"], {"AAPL": "stooq_daily"})
        self.assertEqual(result["market_price_basis_by_symbol"],
                         {"AAPL": "stooq_latest_daily_adjusted_series_not_raw"})
        # The CLI records the live/dry lane after executing; reproduce it here.
        self.assertEqual(verify(self.path, dict(result, mode="live"), require_market_telemetry=True), 3)
        result["market_yahoo_retry_not_before_utc"] = "2026-12-08T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "not sealed"):
            verify(self.path, dict(result, mode="live"), require_market_telemetry=True)

    def test_zero_shadows_or_missing_scores_fail_without_create(self):
        for sample_row in (dict(sample(), forecasts=[]), sample(session="2026-12-04")):
            with self.subTest(sample_row=sample_row):
                result = self.run_with(sample_row)
                self.assertEqual(result["status"], "BAŞARISIZ")
                self.assertEqual(result["new_shadow_count"], 0)
                self.assertFalse(self.path.exists())
        self.assertEqual(self.run_with(scores=[])["status"], "BAŞARISIZ")
        self.assertFalse(self.path.exists())

    def test_fixture_and_nonzero_decision_weight_cannot_count(self):
        for wrong in (dict(sample(), mode="historical_fixture"), dict(sample(), decision_weight=1)):
            self.assertEqual(self.run_with(wrong)["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    def test_earliest_time_holiday_and_early_close(self):
        def no_market(_):
            self.fail("premature/closed session must not request public data")
        for stamp in ("2026-12-07T22:59:59+00:00", "2026-12-25T23:00:00+00:00"):
            self.assertEqual(execute(self.path, stamp, "test", market=no_market)["status"], "ATLANDI")
        self.assertEqual(close_for(date(2026, 12, 24)), datetime(2026, 12, 24, 18, tzinfo=timezone.utc))

    def test_publication_at_close_before_close_or_before_run_cannot_count(self):
        for stamp in ("2026-12-07T21:00:00+00:00", "2026-12-07T20:59:59+00:00",
                      "2026-12-07T22:59:59+00:00"):
            report = dict(sample(), generated_at_utc=stamp)
            self.assertEqual(self.run_with(report)["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    @staticmethod
    def market_for(*symbols, when=NOW, telemetry=False):
        report = sample()
        report["generated_at_utc"] = (when + timedelta(seconds=2)).isoformat()
        report["forecasts"] = [dict(sample(direction="kararsiz")["forecasts"][0], symbol=symbol,
                                    asset_group="benchmark" if symbol == "SPY" else "ABD_HISSE")
                               for symbol in symbols]
        if telemetry:
            report["market_provider_http_counts"] = {"yahoo_chart_daily": {"429": 0, "403": 0}}
            report["market_yahoo_retry_not_before_utc"] = None
        return report

    def test_dedup_does_not_fetch_same_session_or_append(self):
        first = self.run_with(self.market_for("AAPL", "SPY"))
        before = self.path.read_bytes()
        result = execute(self.path, NOW, "repeat", market=lambda _: self.fail("duplicate fetched data"))
        self.assertEqual(result["status"], "DEGISIKLIK_YOK")
        self.assertEqual(result["data_sha256"], first["data_sha256"])
        self.assertTrue(result["session_complete"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_partial_same_session_fills_only_missing_and_seals_receipt(self):
        rows = [score(), score(symbol="MSFT", issuer_id="0000789019")]
        u = test_universe(rows)
        first = self.run_with(self.market_for("AAPL", telemetry=True), scores=rows, universe=u)
        self.assertEqual(first["status"], "KISMİ")
        self.assertEqual(first["missing_shadow_count"], 2)
        self.assertFalse(first["session_complete"])
        before = self.path.read_bytes()
        when = NOW + timedelta(minutes=30)

        def add_only_missing(targets):
            self.assertEqual(targets, ("MSFT", "SPY"))
            return self.market_for("AAPL", "SPY", "MSFT", when=when, telemetry=True)

        out = closing_run(self.path, when, add_only_missing, run_id="fill", scores=rows, universe=u,
                          decisions=[decision()], manual_reviews=[{"approved": True}])
        self.assertEqual(out["event_type"], "closing_completion")
        self.assertEqual(out["status"], "BAŞARILI")
        self.assertEqual(out["new_shadow_count"], 2)
        self.assertEqual(out["observed_shadow_count"], 3)
        self.assertEqual(out["score_snapshot_count"], 0)
        self.assertEqual(out["decision_count"], 0)
        self.assertEqual(out["missing_shadow_count"], 0)
        self.assertEqual(out["session_completed_run_id"], "fill")
        self.assertEqual(out["published_at_utc"], (when + timedelta(seconds=2)).isoformat())
        self.assertTrue(self.path.read_bytes().startswith(before))
        events, _ = read(self.path)
        self.assertEqual([r["kind"] for r in events], ["shadow_prediction", "score_snapshot", "score_snapshot",
                                                     "closing_run", "shadow_prediction", "shadow_prediction",
                                                     "closing_completion"])
        self.assertTrue(all(r["entry_rule"] == PENDING_PRICE_RULE for r in events[4:6]))
        self.assertEqual(verify(self.path, out, append_prefix=before, require_market_telemetry=True), 3)
        with self.assertRaisesRegex(ValueError, "cumulative|sealed"):
            verify(self.path, {**out, "missing_shadow_count": 1}, append_prefix=before)
        with self.assertRaisesRegex(ValueError, "cumulative|sealed"):
            verify(self.path, {**out, "previous_closing_hash": "0" * 64}, append_prefix=before)
        out = closing_run(self.path, when + timedelta(minutes=30), lambda _: self.fail("full requested quotes"),
                          run_id="later", scores=rows, universe=u)
        self.assertEqual(out["status"], "DEGISIKLIK_YOK")

    def test_accepted_threshold_still_has_open_missing_slot(self):
        symbols = [f"T{i}" for i in range(9)]
        scores = [score(symbol=symbol, issuer_id=f"{idx:010d}") for idx, symbol in enumerate(symbols, 1)]
        u = test_universe(scores)
        first = self.run_with(self.market_for(*symbols), scores=scores, universe=u)
        self.assertEqual(first["status"], "BAŞARILI")
        self.assertFalse(first["session_complete"])
        before = self.path.read_bytes()
        when = NOW + timedelta(minutes=30)
        empty = closing_run(self.path, when, lambda _: self.market_for(when=when, telemetry=True),
                            run_id="nothing", scores=scores, universe=u)
        self.assertEqual(empty["status"], "ATLANDI")
        self.assertEqual(empty["missing_shadow_symbols"], ["SPY"])
        self.assertEqual(self.path.read_bytes(), before)
        out = closing_run(self.path, when, lambda targets: self.market_for(*targets, when=when),
                          run_id="fill", scores=scores, universe=u)
        self.assertEqual(out["new_shadow_count"], 1)
        self.assertTrue(out["session_complete"])
        self.assertEqual(verify(self.path, out, append_prefix=before), 2)

    def test_completion_outside_window_never_fetches_or_appends(self):
        rows = [score()]
        u = test_universe(rows)
        self.run_with(self.market_for("AAPL"), scores=rows, universe=u)
        day = NOW.date()
        self.assertEqual(closing_deadline(day).isoformat(), "2026-12-08T13:30:00+00:00")
        before = self.path.read_bytes()
        stop = closing_deadline(day)
        out = closing_run(self.path, stop, lambda _: self.fail("outside window queried prices"),
                          run_id="expired", scores=rows, universe=u)
        self.assertEqual(out["status"], "ATLANDI")
        self.assertEqual(self.path.read_bytes(), before)
        when = stop - timedelta(seconds=1)
        with self.assertRaisesRegex(ValueError, "current-session"):
            closing_run(self.path, when, lambda _: self.market_for("SPY", when=when),
                        run_id="published_late", scores=rows, universe=u)
        self.assertEqual(self.path.read_bytes(), before)

    def delayed_report(self, session, published):
        report = sample(session=session)
        report["generated_at_utc"] = published.isoformat()
        report["forecasts"].append(dict(report["forecasts"][0], symbol="SPY", asset_group="benchmark"))
        return report

    def test_delayed_december_ninth_records_eighth_and_never_duplicates(self):
        now = datetime.fromisoformat("2026-12-09T07:35:45+00:00")
        scores = [score()]
        report = self.delayed_report("2026-12-08", now + timedelta(seconds=2))
        result = execute(self.path, now, "delayed", market=lambda _: report,
                         scores=scores, universe=test_universe(scores))
        self.assertEqual((result["status"], result["session"]), ("BAŞARILI", "2026-12-08"))
        self.assertEqual(result["published_at_utc"], report["generated_at_utc"])
        self.assertEqual(verify(self.path, result), 4)
        before = self.path.read_bytes()
        for stamp in ("2026-12-09T07:48:29+00:00", "2026-12-09T14:00:00+00:00"):
            out = execute(self.path, stamp, "duplicate", market=lambda _: self.fail("duplicate market call"))
            self.assertEqual((out["status"], out["session"]), ("DEGISIKLIK_YOK", "2026-12-08"))
            self.assertEqual(self.path.read_bytes(), before)

    def test_delayed_cli_targets_same_session_in_review_and_market_and_noop_needs_no_inputs(self):
        from scripts import forward_closing as cli
        now = datetime.fromisoformat("2026-12-09T07:35:45+00:00")
        scores = [score()]
        report = self.delayed_report("2026-12-08", now + timedelta(seconds=2))
        out = self.path.with_suffix(".json")
        argv = ["forward_closing", "--journal", str(self.path), "--out", str(out), "--run-id", "late-cli"]
        with patch("sys.argv", argv), patch.object(cli, "datetime", wraps=datetime) as clock, \
                patch.object(cli, "load_score_input", return_value={"scores": scores}), \
                patch.object(cli, "load_universe", return_value=test_universe(scores)), \
                patch.object(cli, "collect_primary", return_value=report) as market, \
                patch.object(cli, "available_reviewed_document", return_value=([], "empty")) as reviews:
            clock.now.return_value = now
            self.assertEqual(cli.main(), 0)
            self.assertEqual(market.call_args.kwargs["session"], "2026-12-08")
            self.assertEqual([call.args[1] for call in reviews.call_args_list], ["2026-12-08"] * 2)
        proof = json.loads(out.read_text())
        self.assertEqual((proof["status"], proof["session"]), ("BAŞARILI", "2026-12-08"))
        before = self.path.read_bytes()
        with patch("sys.argv", argv), patch.object(cli, "datetime", wraps=datetime) as clock, \
                patch.object(cli, "load_score_input", side_effect=AssertionError("unnecessary score read")), \
                patch.object(cli, "collect_primary", side_effect=AssertionError("unnecessary market call")):
            clock.now.return_value = datetime.fromisoformat("2026-12-09T14:00:00+00:00")
            self.assertEqual(cli.main(), 0)
        proof = json.loads(out.read_text())
        self.assertEqual((proof["status"], proof["session"]), ("DEGISIKLIK_YOK", "2026-12-08"))
        self.assertEqual(self.path.read_bytes(), before)

    def test_after_ny_midnight_and_weekend_target_previous_regular_session(self):
        scores = [score()]
        for i, (stamp, session) in enumerate((
                ("2026-12-08T05:01:00+00:00", "2026-12-07"),
                ("2026-12-12T17:00:00+00:00", "2026-12-11"),
                ("2026-12-13T20:00:00+00:00", "2026-12-11"))):
            with self.subTest(stamp=stamp):
                ledger = self.path.with_name("case-" + str(i))
                now = datetime.fromisoformat(stamp)
                report = self.delayed_report(session, now + timedelta(seconds=1))
                result = execute(ledger, now, "late", market=lambda _: report,
                                 scores=scores, universe=test_universe(scores))
                self.assertEqual((result["status"], result["session"]), ("BAŞARILI", session))
                self.assertEqual(verify(ledger, result), 4)

    def test_friday_last_publication_before_monday_open_cutoff_and_after(self):
        day = date(2026, 12, 11)
        stop = closing_deadline(day)
        self.assertEqual(stop.isoformat(), "2026-12-14T13:30:00+00:00")
        scores = [score()]
        now = stop - timedelta(seconds=2)
        report = self.delayed_report(day.isoformat(), stop - timedelta(seconds=1))
        result = execute(self.path, now, "last", market=lambda _: report,
                         scores=scores, universe=test_universe(scores))
        self.assertEqual(result["status"], "BAŞARILI")
        self.assertEqual(result["session"], day.isoformat())
        missing = self.path.with_name("missing")
        for stamp in (stop, stop + timedelta(seconds=1)):
            out = execute(missing, stamp, "expired", market=lambda _: self.fail("expired market call"))
            self.assertEqual(out["status"], "ATLANDI")
            self.assertFalse(missing.exists())
        late = self.delayed_report(day.isoformat(), stop)
        result = execute(missing, now, "late-publication", market=lambda _: late,
                         scores=scores, universe=test_universe(scores))
        self.assertEqual(result["status"], "BAŞARISIZ")
        self.assertFalse(missing.exists())

    def test_dst_and_holiday_deadlines(self):
        for session, cutoff in (("2027-03-12", "2027-03-15T12:30:00+00:00"),
                                ("2027-11-05", "2027-11-08T13:30:00+00:00"),
                                ("2027-01-15", "2027-01-19T13:30:00+00:00"),
                                ("2026-12-23", "2026-12-24T13:30:00+00:00")):
            self.assertEqual(closing_deadline(date.fromisoformat(session)).isoformat(), cutoff)
        for stamp in ("2026-12-24T23:00:00+00:00", "2026-12-25T23:00:00+00:00"):
            out = execute(self.path, stamp, "exempt", market=lambda _: self.fail("exempt market call"))
            self.assertEqual(out["status"], "ATLANDI")
        self.assertFalse(self.path.exists())

    def test_late_publication_retains_45_minute_limit(self):
        now = datetime.fromisoformat("2026-12-09T07:35:45+00:00")
        scores = [score()]
        report = self.delayed_report("2026-12-08", now + timedelta(minutes=45, seconds=1))
        out = execute(self.path, now, "too-late", market=lambda _: report,
                      scores=scores, universe=test_universe(scores))
        self.assertEqual(out["status"], "BAŞARISIZ")
        self.assertFalse(self.path.exists())

    def test_completion_rejects_changed_frozen_manifest_before_fetching(self):
        rows = [score()]
        u = test_universe(rows)
        self.run_with(self.market_for("AAPL"), scores=rows, universe=u)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "original frozen session manifest"):
            closing_run(self.path, NOW + timedelta(minutes=30), lambda _: self.fail("changed manifest queried"),
                        run_id="bad", scores=rows, universe={**u, "manifest_sha256": "f" * 64})
        self.assertEqual(self.path.read_bytes(), before)

    def test_decision_rejects_very_low_confidence_unverified_buy_and_bad_horizon(self):
        for row in (decision(confidence="very_low"), decision(decision_eligible=False),
                    decision(horizon_sessions=30), decision(decision_label="AL", decision_category="buy")):
            self.assertEqual(self.run_with(decisions=[row])["status"], "BAŞARISIZ")
            self.assertFalse(self.path.exists())

    def test_append_correction_preserves_previous_bytes_and_detects_tampering(self):
        self.run_with(decisions=[decision()])
        before = self.path.read_bytes()
        original = read(self.path)[0][2]
        correction = append_correction(self.path, original["hash"], decision(target_price=120),
                          recorded_at="2026-12-08T14:00:00+00:00", reason="public input corrected")
        self.assertTrue(self.path.read_bytes().startswith(before))
        self.assertEqual(correction["replacement"]["target_price"], "120")
        self.path.write_bytes(self.path.read_bytes().replace(b'"target_price":"110"', b'"target_price":"109"'))
        with self.assertRaises(ValueError):
            read(self.path)

    def test_abstention_and_spy_are_observations_and_very_low_snapshot_for_every_company(self):
        report = sample("kararsiz")
        report["forecasts"].append(dict(report["forecasts"][0], symbol="SPY", asset_group="benchmark"))
        listed = score(symbol="MSFT", issuer_id="0000789019", score_type="preliminary",
                       confidence="very_low", decision_eligible=False, ranking_eligible=False)
        proof = self.run_with(report, scores=[score(), listed])
        self.assertEqual(proof["status"], "KISMİ")
        self.assertEqual(proof["undecided_count"], 2)
        self.assertEqual(proof["new_shadow_count"], 2)
        self.assertEqual(proof["score_snapshot_count"], 2)
        self.assertEqual(proof["shadow_universe_symbols"], ["AAPL", "MSFT", "SPY"])
        self.assertEqual(proof["missing_shadow_symbols"], ["MSFT"])
        self.assertTrue(proof["decision_input_missing"])
        events, _ = read(self.path)
        flags = next(e for e in events if e.get("symbol") == "MSFT")
        self.assertFalse(flags["decision_eligible"])
        self.assertFalse(flags["ranking_eligible"])
        self.assertEqual(flags["entry_rule"], PENDING_PRICE_RULE)
        self.assertTrue(any(e.get("benchmark") for e in events))

    def test_explicit_offline_bypass_does_not_open_live_launch_gate(self):
        earlier = datetime.fromisoformat("2026-12-04T23:00:00+00:00")
        fixture = dict(sample(session="2026-12-04"), mode="dry_run",
                       generated_at_utc="2026-12-04T23:00:02+00:00")
        live = execute(self.path, earlier, "prerelease", scores=[score()],
                       market=lambda _: self.fail("live source called before launch"))
        self.assertEqual(live["status"], "ATLANDI")
        self.assertFalse(self.path.exists())
        dry = execute(self.path, earlier, "isolated-dry", scores=[score()],
                      market=lambda _: fixture, dry_run=True, universe=test_universe([score()], effective=earlier, dry=True))
        self.assertEqual(dry["mode"], "dry_run")
        self.assertEqual(dry["status"], "KISMİ")
        self.assertEqual(dry["score_snapshot_count"], 1)

    def test_approved_review_requires_matched_existing_score(self):
        good = {"review_complete": True, "approved": True, "review_source": "fixture",
                "decisions": [decision()]}
        result = self.run_with(manual_reviews=[good])
        self.assertEqual(result["decision_count"], 1)
        self.assertEqual(result["approved_review_decisions"], [decision()])
        self.assertFalse(result["decision_input_missing"])

    def test_default_archives_project_560_scores_without_new_fundamental_claim(self):
        roster = load_scores()
        self.assertEqual(len(roster), 560)
        self.assertEqual(sum(r["confidence"] == "very_low" for r in roster), 95)
        self.assertEqual(sum(r["score_type"] == "full" for r in roster), 8)
        self.assertEqual(len({r["issuer_id"] for r in roster}), 560)
        self.assertNotIn("SPY", [r["symbol"] for r in roster])
        self.assertEqual({r["puan_hesap_tarihi"] for r in roster}, {"2026-12-03", "2026-12-04", "2026-12-05"})
        self.assertIsNone(load_score_input()["generated_at"])
        self.assertTrue(load_score_input()["reference_at"].startswith("2026-12-05"))

    def test_monthly_first_actual_session_and_provenance_stays_separate(self):
        self.assertEqual(month_cohort_date(date(2026, 12, 7)), date(2026, 12, 1))
        self.assertEqual(month_cohort_date(date(2027, 1, 31)), date(2027, 1, 4))
        when = datetime.fromisoformat("2027-01-04T23:00:00+00:00")
        report = dict(sample(session="2027-01-04"), generated_at_utc="2027-01-04T23:00:05+00:00")
        proof = execute(self.path, when, "january", market=lambda _: report,
                        scores=[score(puan_hesap_tarihi="2027-01-04")],
                        universe=test_universe([score(puan_hesap_tarihi="2027-01-04")]))
        snapshot = next(r for r in read(self.path)[0] if r["kind"] == "score_snapshot")
        self.assertEqual(proof["kohort_tarihi"], "2027-01-04")
        self.assertTrue(snapshot["kohort_uygun"])
        self.assertEqual(snapshot["session"], "2027-01-04")

    def test_exactly_ninety_percent_is_success_and_includes_spy(self):
        scores = [score(symbol="S" + str(i), issuer_id=f"{i:010d}") for i in range(1, 10)]
        report = sample("kararsiz")
        template = report["forecasts"][0]
        report["forecasts"] = [dict(template, symbol=r["symbol"]) for r in scores[:-1]]
        report["forecasts"].append(dict(template, symbol="SPY", asset_group="benchmark"))
        proof = self.run_with(report, scores=scores)
        self.assertEqual(proof["status"], "BAŞARILI")
        self.assertEqual((proof["observed_shadow_count"], proof["target_shadow_count"],
                          proof["shadow_coverage_pct"]), (9, 10, 90.0))
        self.assertEqual(proof["score_snapshot_count"], 9)

    def test_old_manifest_warns_but_keeps_real_score_date_and_all_snapshots(self):
        proof = self.run_with(scores=[score(puan_hesap_tarihi="2026-11-28")],
            score_metadata={"generated_at": "2026-11-29T23:00:02+00:00", "model_version": "test"})
        self.assertEqual(proof["status"], "KISMİ")
        self.assertTrue(proof["score_input_stale"])
        self.assertEqual(proof["warnings"], [STALE_SCORE_WARNING])
        snapshot = next(r for r in read(self.path)[0] if r["kind"] == "score_snapshot")
        self.assertTrue(snapshot["stale_score"])
        self.assertEqual(snapshot["score_warnings"], [STALE_SCORE_WARNING])
        self.assertEqual(snapshot["puan_hesap_tarihi"], "2026-11-28")

    def test_explicit_input_requires_aware_generation_and_one_matching_model(self):
        base = {"schema": "us-forward-score-input-v1", "model_version": "test",
                "generated_at": "2026-12-05T10:00:00+00:00", "scores": [score()]}
        with patch("scripts.forward_score_input.Path") as path:
            for invalid in (dict(base, generated_at="2026-12-05"), dict(base, generated_at=None),
                            dict(base, model_version=None), dict(base, model_version="different"),
                            dict(base, scores=[score(puan_hesap_tarihi="2026-12-06")])):
                path.return_value.read_bytes.return_value = json.dumps(invalid).encode()
                with self.assertRaises(ValueError):
                    load_score_input("fixture")
            path.return_value.read_bytes.return_value = json.dumps(base).encode()
            accepted = load_score_input("fixture")
        self.assertEqual(accepted["generated_at"], base["generated_at"])
        self.assertEqual(accepted["model_version"], "test")
        self.assertEqual(accepted["scores"][0]["puan_hesap_tarihi"], "2026-12-03")

    def test_universe_metadata_and_unknown_past(self):
        result = self.run_with()
        self.assertEqual(result[VERSION_KEY], 1)
        self.assertEqual(len(result["evren_değişikliği"]["added"]), 2)
        for row in read(self.path)[0]:
            if row["kind"] in ("shadow_prediction", "score_snapshot"):
                self.assertEqual(row[VERSION_KEY], 1)
                self.assertEqual(row[ENTRY_KEY], "2026-12-07")
                self.assertEqual(row["evren_giriş_kanıtı"], "önceki_geçmiş_bilinmiyor")
        snapshot = next(r for r in read(self.path)[0] if r["kind"] == "score_snapshot")
        self.assertFalse(snapshot["kohort_uygun"])

    def test_absent_or_fixture_universe_cannot_enter_live(self):
        self.assertEqual(self.run_with(universe=None)["status"], "BAŞARISIZ")
        self.assertEqual(self.run_with(universe=test_universe([score()], dry=True))["status"], "BAŞARISIZ")
        self.assertFalse(self.path.exists())

    def test_score_refresh_retains_universe_version_and_membership_date(self):
        history = {"schema": SCHEMA, "versions": [
            {"version": 1, "effective_at": "2026-12-05T20:03:10+00:00",
             "manifest_sha256": "a"*64, "reason": "first", "evidence": "proof",
             "added": [["AAPL", "0000320193"], ["SPY", None]], "removed": [],
             "manifest_refreshes": [{"effective_at": "2026-12-06T20:03:10+00:00",
                 "manifest_sha256": "b"*64, "reason": "new scores", "evidence": "proof"}]}]}
        result = from_history(history, "b"*64, [score()], at=NOW)
        self.assertEqual(result["version"], 1)
        self.assertEqual(result["members"]["AAPL"][ENTRY_KEY], "2026-12-05")
        with self.assertRaisesRegex(ValueError, "exact score manifest"):
            from_history(history, "a"*64, [score()], at=NOW)
        with self.assertRaisesRegex(ValueError, "membership mismatches"):
            from_history(history, "b"*64, [score(), score(symbol="MSFT", issuer_id="0000789019")], at=NOW)

    def test_production_adapter_retries_without_fetching_valid_symbol_again(self):
        attempts = []
        def fetch(symbol, session):
            attempts.append(symbol)
            if symbol == "AAPL" and attempts.count("AAPL") == 1:
                raise ValueError("missing")
            return {"symbol": symbol, "as_of": session}
        delays = []
        result = collect(NOW, ["AAPL", "SPY"], retry_delays=(1, 5, 15), sleep_fn=delays.append,
                         clock=lambda: datetime.fromisoformat(SEEN), fetch=fetch, max_workers=1, pace_seconds=0)
        self.assertEqual(delays, [1])
        self.assertEqual(attempts, ["SPY", "AAPL", "AAPL"])
        self.assertEqual(result["pending_symbols"], {})
        self.assertEqual(len(result["forecasts"]), 2)


    def test_provider_403_stops_unscheduled_symbols_and_never_retries(self):
        from urllib.error import HTTPError
        from scripts.forward_closing import collect
        calls, sleeps = [], []
        def get(symbol, session):
            calls.append(symbol)
            raise HTTPError("https://example.com", 403, "forbidden", {}, None)
        result = collect(NOW, ["AAPL", "SPY"], retry_delays=(1, 5), sleep_fn=sleeps.append,
                         clock=lambda: datetime.fromisoformat(SEEN), fetch=get, max_workers=1, pace_seconds=0)
        self.assertEqual(calls, ["SPY"])
        self.assertEqual(sleeps, [])
        self.assertEqual(result["pending_symbols"]["SPY"], ["http_403"])
        self.assertEqual(result["pending_symbols"]["AAPL"], ["provider_halted_http_403"])

    def test_retry_after_supports_numeric_and_http_date(self):
        from scripts.forward_closing import provider_retry_after
        now = datetime.fromisoformat("2026-12-07T23:00:00+00:00")
        self.assertEqual(provider_retry_after("90", now), 90)
        self.assertEqual(provider_retry_after("Mon, 07 Dec 2026 23:02:00 GMT", now), 120)
        self.assertEqual(provider_retry_after("malformed", now), 30)



if __name__ == "__main__":
    unittest.main()
