import unittest
from decimal import Decimal

from equity_research.scoring import SECTOR_ADAPTIVE_MODEL_VERSION, build_score_report
from equity_research.sector_model_registry import candidate_from, for_sic
from test_scoring import ASOF, comparisons, companyfacts, financial, history, identity, metadata, price, filing


class AdaptiveSectorScoringTests(unittest.TestCase):
    def build(self, *, sic="7372", override=None):
        batch = financial()
        current, prior = comparisons(batch)
        responses = [companyfacts(), metadata(sic=sic), filing(), identity(), price(), history()]
        return build_score_report(
            batch, current, prior, responses, as_of=ASOF,
            model_version=SECTOR_ADAPTIVE_MODEL_VERSION,
            sector_model_overrides=override,
        )

    def test_new_model_uses_exact_sector_registry_and_keeps_baseline_total(self):
        report = self.build()
        row, = report["companies"]
        self.assertEqual(report["model_version"], SECTOR_ADAPTIVE_MODEL_VERSION)
        self.assertEqual(report["sector_model_registry_version"], "sector-model-registry-v1")
        self.assertEqual(row["sector_model_version"], "sector-model-registry-v1")
        self.assertEqual(row["model_id"], "prepackaged_software_v1")
        self.assertEqual(sum(x["weight"] for x in row["components"].values()), Decimal("100"))
        self.assertEqual(row["total_score"], Decimal("82.5"))
        self.assertFalse(row["investment_approved"])

    def test_expert_candidate_changes_only_the_selected_sector_profile(self):
        parent = for_sic("7372")
        weights = dict(parent.weights)
        weights["growth"] = Decimal("25")
        weights["profitability"] = Decimal("10")
        candidate = candidate_from(
            parent, version="prepackaged-software-v2-candidate",
            weights=weights, rationale="Test candidate for a documented forward cohort review",
            evidence=("forward-journal:sha256:abc",),
        )
        report = self.build(override={candidate.model_id: candidate})
        row, = report["companies"]
        self.assertEqual(row["sector_model_version"], candidate.version)
        self.assertEqual(row["components"]["growth"]["weight"], Decimal("25"))
        self.assertEqual(row["components"]["profitability"]["weight"], Decimal("10"))
        self.assertEqual(sum(x["weight"] for x in row["components"].values()), Decimal("100"))
        self.assertFalse(row["investment_approved"])

    def test_unknown_sector_never_falls_back_to_generic_sector_model(self):
        row, = self.build(sic="9999")["companies"]
        self.assertEqual(row["status"], "review_required")
        self.assertIn("specialized_or_unmodeled_sector", row["blockers"])
        self.assertIsNone(row["total_score"])

    def test_old_model_versions_keep_their_existing_contract(self):
        from test_scoring import score
        row, = score(metadata_response=metadata(sic="7372"))["companies"]
        self.assertEqual(row["model_id"], "prepackaged_software_v1")
        self.assertEqual(row["total_score"], Decimal("82.5"))


    def test_risk_and_valuation_weights_are_rescaled_once(self):
        parent = for_sic("7372")
        weights = dict(parent.weights)
        weights["valuation"] = Decimal("15")
        weights["risk"] = Decimal("15")
        candidate = candidate_from(
            parent, version="prepackaged-software-risk-v2-candidate",
            weights=weights, rationale="Test risk-weight adjustment",
            evidence=("forward-journal:sha256:def",),
        )
        row, = self.build(override={candidate.model_id: candidate})["companies"]
        self.assertEqual(row["components"]["valuation"]["weight"], Decimal("15"))
        self.assertEqual(row["components"]["risk"]["weight"], Decimal("15"))
        self.assertLessEqual(row["components"]["risk"]["score"], Decimal("15"))
        self.assertLessEqual(row["components"]["valuation"]["score"], Decimal("15"))
        self.assertEqual(sum(x["weight"] for x in row["components"].values()), Decimal("100"))


class SectorAuditTests(unittest.TestCase):
    def test_adaptive_report_carries_effective_parameters(self):
        parent = for_sic("7372")
        criteria = {k: dict(v) for k,v in parent.criteria.items()}
        criteria["risk"]["watch_flag_penalty"] = 3
        candidate = candidate_from(parent, version="research-v2",
            weights={**parent.weights, "growth":25, "profitability":10}, criteria=criteria,
            rationale="Kontrol", evidence=["audit"])
        report = AdaptiveSectorScoringTests().build(override={parent.model_id: candidate})
        row, = report["companies"]
        self.assertEqual(row["used_weights"], candidate.weights)
        self.assertEqual(row["sector_parent_version"], parent.version)
        self.assertEqual(row["components"]["risk"]["basis"]["watch_flag_penalty"], 3)
        self.assertEqual(report["score_weights_by_model"][parent.model_id], candidate.weights)
        self.assertFalse(row["investment_approved"])

    def test_adaptive_excludes_specific_alcohol_sic_before_valuation(self):
        row, = AdaptiveSectorScoringTests().build(sic="2085")["companies"]
        self.assertEqual(row["status"], "excluded_sector")
        self.assertIsNone(row["total_score"])


if __name__ == "__main__":
    unittest.main()
