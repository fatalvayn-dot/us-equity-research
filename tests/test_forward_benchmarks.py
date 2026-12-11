from decimal import Decimal
import unittest

from equity_research.forward_benchmarks import compare, draw_benchmark, frozen_calendar, report, validated_identity
from equity_research.forward_closing import PENDING_PRICE_RULE
from equity_research.forward_universe import ENTRY_KEY, VERSION_KEY
from datetime import date

PUBLISHED = "2027-01-04T21:00:00+00:00"
CUTOFF = "2027-02-10T23:00:00+00:00"
SYMBOLS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]


def snapshots():
    rows = []
    for i, symbol in enumerate(SYMBOLS):
        rows.append(dict(kind="score_snapshot", symbol=symbol, score=i * 10, hash=symbol,
                         session="2027-01-04", horizons_sessions=[21, 63, 126],
                         issuer_id=f"{i + 1:010d}", kohort_tarihi="2027-01-04", puan_hesap_tarihi="2027-01-03",
                         confidence="very_low" if symbol == "FFF" else "medium",
                         published_at_utc=PUBLISHED, entry_rule=PENDING_PRICE_RULE,
                         **{VERSION_KEY:1, ENTRY_KEY:"2026-12-05"}))
    return rows


def evidence():
    sessions = frozen_calendar(date(2027, 1, 4), date(2027, 2, 10))
    rows = {}
    for i, symbol in enumerate(SYMBOLS + ["SPY"]):
        rows[symbol] = []
        for s, when in enumerate(sessions):
            # First row same as the publication time. It must not become entry.
            close = 10 if not s else 100 if s == 1 else 100 + (i * 2 if symbol != "SPY" else 1)
            rows[symbol].append(dict(date=when["date"], close=close, high=close, low=close,
                                     raw_close=close, adjustment="splits_and_dividends", currency="USD",
                                     source_url="https://sample.example/" + symbol,
                                     source_sha256=("a" * 64)))
    return {"symbols": rows, "source_verification": "reviewed_adjusted_bundle"}


class ForwardBenchmarkTests(unittest.TestCase):
    def test_strict_entry_and_frozen_quintiles(self):
        result = report(snapshots(), CUTOFF, evidence())
        self.assertEqual(result["evaluated_count"], 6)
        self.assertEqual(result["fully_compared"], 5)
        x = next(x for x in result["results"] if x["symbol"] == "CCC" and x["horizon_sessions"] == 21)
        self.assertTrue(x["entry_close_at"].startswith("2027-01-05"))
        self.assertEqual(Decimal(x["gross_return"]), Decimal(".04"))
        self.assertEqual(Decimal(x["net_return"]), Decimal(".038"))
        self.assertEqual(Decimal(x["excess_vs_spy"]), Decimal(".028"))
        q = result["score_quintiles"][0]
        self.assertEqual(Decimal(q["top_minus_bottom_net_return"]), Decimal(".08"))
        self.assertEqual(sum(x["population"] for x in q["quintiles"]), 5)

    def test_delayed_publication_accepts_cohort_and_keeps_actual_next_close_entry(self):
        rows = [dict(row, published_at_utc="2027-01-05T07:35:45+00:00") for row in snapshots()]
        valid = rows[0]
        self.assertEqual(validated_identity(valid), (valid["issuer_id"], None))
        for bad in (dict(valid, published_at_utc="2027-01-05T13:30:00+00:00"),
                    dict(valid, puan_hesap_tarihi="2027-01-05"),
                    dict(valid, published_at_utc="2027-01-03T23:00:00+00:00")):
            self.assertEqual(validated_identity(bad)[1], "cohort_or_score_date_invalid")
        result = report(rows, CUTOFF, evidence())
        self.assertEqual(result["fully_compared"], 5)
        x = next(x for x in result["results"] if x["symbol"] == "CCC" and x["horizon_sessions"] == 21)
        self.assertTrue(x["entry_close_at"].startswith("2027-01-05"))
        self.assertEqual(Decimal(x["gross_return"]), Decimal(".04"))

    def test_no_adjusted_fixture_cannot_be_mature_proof(self):
        r1 = report(snapshots(), "2027-01-05T23:00:00+00:00")
        self.assertEqual(r1["status"], "nothing_matured_yet")
        self.assertEqual(r1["weight_change_gate"]["by_horizon"]["21"]["overall_score_condition"]["calendar_matured_cohorts"], 0)
        self.assertFalse(r1["weight_change_gate"]["by_horizon"]["21"]["component_weight_change_eligible"])
        self.assertEqual(r1["first_cohort_maturity_projection"]["mode"], "calendar_projection_not_maturity_proof")
        r2 = report(snapshots(), CUTOFF)
        self.assertEqual(r2["status"], "market_evidence_missing")
        self.assertEqual(r2["due_count"], 6)
        self.assertEqual(r2["fully_compared"], 0)
        self.assertEqual(r2["evaluated_count"], 0)

    def test_no_survivor_only_random_benchmark(self):
        data = evidence()
        del data["symbols"]["AAA"]
        result = report(snapshots(), CUTOFF, data)
        self.assertEqual(result["evaluated_count"], 5)
        self.assertEqual(result["fully_compared"], 0)
        self.assertIsNone(result["score_quintiles"][0]["top_minus_bottom_net_return"])

    def test_unverified_membership_is_excluded_from_quintile_and_random_pool(self):
        rows = snapshots()
        outside = dict(rows[0], symbol="GGG", hash="outside", issuer_id="0000000010")
        outside.pop(VERSION_KEY)
        late = dict(rows[1], symbol="HHH", hash="late-universe", issuer_id="0000000011")
        late[ENTRY_KEY] = "2027-01-05"
        rows.extend([outside, late])
        result = report(rows, CUTOFF, evidence())
        chosen = {row["symbol"]: row for row in result["results"] if row["horizon_sessions"] == 21}
        self.assertEqual(chosen["GGG"]["independence_status"], "universe_version_missing_diagnostic_only")
        self.assertEqual(chosen["HHH"]["independence_status"], "outside_verified_cohort_universe_diagnostic_only")
        self.assertEqual(result["etkin_ornek_sayisi"]["21"]["score_snapshot"]["eligible"], 5)
        self.assertEqual(sum(row["population"] for row in result["score_quintiles"][0]["quintiles"]), 5)
        # Unverified members' prices do not affect random comparison.
        prices = evidence()
        prices["symbols"]["GGG"] = prices["symbols"]["EEE"]
        prices["symbols"]["HHH"] = prices["symbols"]["FFF"]
        no_invalid_prices = report(rows, CUTOFF, prices)
        scored = lambda r: next(x["excess_vs_random"] for x in r["results"]
                               if x["symbol"] == "AAA" and x["horizon_sessions"] == 21)
        self.assertEqual(scored(result), scored(no_invalid_prices))

    def test_late_and_legacy_rows_are_diagnostics(self):
        original = snapshots()
        late = dict(original[0], hash="late", session="2027-01-05", published_at_utc="2027-01-05T21:00:00+00:00")
        legacy = dict(original[1], hash="legacy")
        del legacy["kohort_tarihi"]
        report_ = report(original + [late, legacy], CUTOFF, evidence())
        relevant = {x["event_hash"]: x for x in report_["results"] if x["event_hash"] in {"late", "legacy"}
                    and x["horizon_sessions"] == 21}
        self.assertEqual(relevant["late"]["independence_status"], "outside_monthly_intake_diagnostic_only")
        self.assertIn("net_return", relevant["late"])
        for row in relevant.values():
            self.assertFalse(row["admitted_to_independent_statistics"])
            self.assertNotIn("excess_vs_spy", row)
            self.assertNotIn("success", row)
        self.assertEqual(report_["etkin_ornek_sayisi"]["21"]["score_snapshot"]["eligible"], 5)

    def test_first_actual_session_and_global_cik_dedup(self):
        opening = snapshots()[0]
        repeated = dict(opening, hash="repeat", symbol="RENAMED", session="2027-02-01",
                        kohort_tarihi="2027-02-01", published_at_utc="2027-02-01T23:00:00+00:00")
        december = dict(snapshots()[1], hash="december", session="2026-12-07", kohort_tarihi="2026-12-01",
                        puan_hesap_tarihi="2026-12-05", published_at_utc="2026-12-07T23:00:00+00:00")
        report_ = report([opening, repeated, december], CUTOFF, evidence())
        outcomes = {x["event_hash"]: x for x in report_["results"] if x["horizon_sessions"] == 21}
        self.assertEqual(outcomes["repeat"]["independence_status"], "issuer_repeat_diagnostic_only")
        self.assertEqual(outcomes["december"]["independence_status"], "outside_monthly_intake_diagnostic_only")
        self.assertEqual(report_["etkin_ornek_sayisi"]["21"]["score_snapshot"]["eligible"], 1)

    def test_threshold_counts_compared_ciks_exactly_once_per_horizon(self):
        data = evidence()
        base = snapshots()[0]
        rows, decisions = [], []
        for n in range(1, 31):
            ticker = f"C{n:02}"
            data["symbols"][ticker] = data["symbols"]["AAA"]
            snapshot = dict(base, symbol=ticker, issuer_id=f"{n:010d}", hash=f"s{n}")
            rows.append(snapshot)
            decisions.append(dict(snapshot, kind="decision", horizon_sessions=21,
                                  decision_eligible=True, hash=f"d{n}"))
        duplicate = dict(decisions[0], hash="d-again")
        below = report(rows + decisions[:-1] + [duplicate], CUTOFF, data)
        self.assertEqual(below["independent_decisions_fully_compared"]["21"], 29)
        self.assertFalse(below["independent_decision_threshold_met"]["21"])
        above = report(rows + decisions + [duplicate], CUTOFF, data)
        self.assertEqual(above["independent_decisions_fully_compared"]["21"], 30)
        self.assertTrue(above["independent_decision_threshold_met"]["21"])
        self.assertFalse(above["independent_decision_threshold_met"]["63"])

    def test_equal_size_random_reproducible_and_joint_rule(self):
        x = list(map(Decimal, ("0.01", "0.03", "-0.01", "0.10")))
        self.assertEqual(draw_benchmark(x, 2), draw_benchmark(x, 2))
        self.assertFalse(compare(Decimal(".02"), Decimal(".01"), Decimal(".03"))["success"])
        self.assertFalse(compare(Decimal(".0205"), Decimal(".0200"), Decimal(".0200"))["success"])
        self.assertTrue(compare(Decimal(".04"), Decimal(".01"), Decimal(".03"))["success"])

    def test_decision_target_only_after_executable_entry(self):
        d = dict(snapshots()[2], kind="decision", target_price="103", record_price="10",
                 price_session="2027-01-04", horizon_sessions=21, hash="decision")
        data = evidence()
        data["symbols"]["CCC"][0]["high"] = 700  # pre-entry touch is ignored
        result = report(snapshots() + [d], CUTOFF, data)
        prediction = next(x for x in result["results"] if x["kind"] == "decision")
        self.assertEqual(prediction["target"]["status"], "touched")
        self.assertEqual(prediction["target"]["first_verified_touch"], "2027-01-06")
        self.assertEqual(result["decision_portfolios"][0]["decision_size"], 1)
        d["target_price"] = "250"
        prediction = next(x for x in report(snapshots() + [d], CUTOFF, data)["results"] if x["kind"] == "decision")
        self.assertEqual(prediction["target"]["status"], "not_touched")


if __name__ == "__main__":
    unittest.main()
