"""Ağsız katman kontrolleri; canlı sağlayıcı kanıtı değildir."""
import unittest

from scripts.research_signal_layers import LAYERS, combine

ASOF = "2026-12-04T12:00:00+00:00"


def evidence(score):
    return dict(status="observed", score=score, source_url="https://example.org/public",
                observed_at="2026-12-01T12:00:00+00:00",
                available_at="2026-12-03T12:00:00+00:00",
                valid_until="2026-12-05T12:00:00+00:00")


class SignalLayerTests(unittest.TestCase):
    def test_each_layer_toggles_independently(self):
        for name in LAYERS:
            with self.subTest(layer=name):
                result = combine({name: {"enabled": True, "weight": 1}},
                                 {layer: evidence(0.4) for layer in LAYERS}, as_of=ASOF)
                self.assertEqual(result["used_weights"], {name: 1.0})
                self.assertEqual(result["score"], 0.4)
                for disabled in set(LAYERS) - {name}:
                    self.assertEqual(result["layers"][disabled], {"status": "disabled"})
                self.assertFalse(result["investment_approved"])
                self.assertFalse(result["investment_order"])

    def test_missing_redistributes_and_genuine_zero_is_kept(self):
        result = combine({"macro": {"enabled": True, "weight": 20},
                          "news": {"enabled": True, "weight": 30},
                          "momentum": {"enabled": True, "weight": 50}},
                         {"macro": evidence(1), "momentum": evidence(0)}, as_of=ASOF)
        self.assertAlmostEqual(result["score"], 20 / 70)
        self.assertAlmostEqual(sum(result["used_weights"].values()), 1)
        self.assertEqual(result["enabled_weight_coverage"], 0.7)
        self.assertNotIn("news", result["used_weights"])
        self.assertEqual(result["layers"]["news"]["status"], "missing")

    def test_unavailable_invalid_stale_and_unpublished_do_not_score(self):
        result = combine({k: {"enabled": True, "weight": 1} for k in LAYERS},
                         {"news": {"status": "unavailable"},
                          "macro": evidence(float("nan")),
                          "large_money": dict(evidence(1), available_at="2026-12-05T12:00:00+00:00"),
                          "momentum": dict(evidence(-1), valid_until="2026-12-03T12:00:00+00:00")},
                         as_of=ASOF)
        self.assertEqual({k: row["status"] for k, row in result["layers"].items()},
                         {"macro": "invalid", "news": "unavailable", "momentum": "stale",
                          "large_money": "not_yet_available"})
        self.assertIsNone(result["score"])
        self.assertEqual(result["enabled_weight_coverage"], 0)
        self.assertEqual(result["used_weights"], {})

    def test_disabled_by_default_and_invalid_weights_rejected(self):
        result = combine({}, {"macro": evidence(0.9)}, as_of=ASOF)
        self.assertIsNone(result["score"])
        for weight in (0, -1, True, float("inf"), 101, None):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                combine({"macro": {"enabled": True, "weight": weight}}, {}, as_of=ASOF)

    def test_no_leakage_of_unavailable_source_value(self):
        result = combine({"large_money": {"enabled": True, "weight": 1}},
                         {"large_money": dict(evidence(0.9), available_at="2026-12-05T12:00:00+00:00")},
                         as_of=ASOF)
        self.assertEqual(result["layers"]["large_money"], {"status": "not_yet_available"})
        self.assertIsNone(result["score"])


    def test_daily_packet_context_never_populates_fundamental_score(self):
        from scripts.adaptive_investment_assistant import evidence_packet
        brief = {"schema_version": 1, "created_at": ASOF, "portfolio_positions_included": False,
                 "markets": {"ABD": [{"symbol": "MSFT", "status": "source_unavailable"}],
                             "BIST": [], "AVRUPA": []}}
        evidence_data = {"schema_version": 1, "config": {"news": {"enabled": True, "weight": 1}},
                         "by_symbol": {"MSFT": {"news": evidence(0.5)}}}
        row = evidence_packet(brief, signal_evidence=evidence_data)["markets"]["ABD"][0]
        self.assertEqual(row["signal_context"]["score"], 0.5)
        self.assertIsNone(row["score"])
        self.assertIsNone(row["investment_action"])
        legacy = evidence_packet(brief)["markets"]["ABD"][0]
        self.assertNotIn("signal_context", legacy)
        evidence_data["by_symbol"]["UNKNOWN"] = {}
        with self.assertRaises(ValueError):
            evidence_packet(brief, signal_evidence=evidence_data)
