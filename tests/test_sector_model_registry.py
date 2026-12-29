import unittest
from decimal import Decimal
from types import MappingProxyType

from equity_research.sector_model_registry import (
    COMPONENTS, BASELINE_WEIGHTS, REGISTRY_VERSION, for_sic,
    candidate_from, rescale_component_points,
)


class SectorModelRegistryTests(unittest.TestCase):
    def test_every_existing_supported_sic_has_a_versioned_sector_profile(self):
        from equity_research.sector_models import MODELS
        for sic, model_id in MODELS.items():
            with self.subTest(sic=sic):
                model = for_sic(sic)
                self.assertEqual(model.model_id, model_id)
                self.assertEqual(model.version, REGISTRY_VERSION)
                self.assertEqual(set(model.weights), set(COMPONENTS))
                self.assertEqual(sum(model.weights.values()), Decimal("100"))
                self.assertTrue(model.profitability_bands)

    def test_unknown_and_noncanonical_sic_do_not_fall_back_to_generic_model(self):
        for sic in (None, "", "9999", "7372x", 7372):
            with self.subTest(sic=sic):
                self.assertIsNone(for_sic(sic))

    def test_registry_weights_are_immutable(self):
        model = for_sic("7372")
        self.assertIsInstance(model.weights, MappingProxyType)
        with self.assertRaises(TypeError):
            model.weights["growth"] = Decimal("99")

    def test_candidate_is_new_version_and_does_not_mutate_parent(self):
        parent = for_sic("7372")
        weights = dict(parent.weights)
        weights["growth"] = Decimal("25")
        weights["profitability"] = Decimal("10")
        candidate = candidate_from(parent, version="software-v2-candidate",
                                   weights=weights, rationale="Forward cohort error review",
                                   evidence=("journal:sha256:abc",))
        self.assertEqual(candidate.parent_version, parent.version)
        self.assertEqual(candidate.version, "software-v2-candidate")
        self.assertEqual(candidate.weights["growth"], Decimal("25"))
        self.assertEqual(parent.weights["growth"], BASELINE_WEIGHTS["growth"])
        self.assertEqual(sum(candidate.weights.values()), Decimal("100"))

    def test_candidate_rejects_invalid_weights_and_missing_rationale(self):
        parent = for_sic("7372")
        bad = dict(parent.weights)
        bad["growth"] = Decimal("25")
        with self.assertRaises(ValueError):
            candidate_from(parent, version="bad-v2", weights=bad,
                           rationale="bad total", evidence=("journal:abc",))
        with self.assertRaises(ValueError):
            candidate_from(parent, version="bad-v2", weights=parent.weights,
                           rationale="", evidence=("journal:abc",))
        with self.assertRaises(ValueError):
            candidate_from(parent, version="bad-v2", weights=parent.weights,
                           rationale="missing evidence", evidence=())

    def test_rescaling_uses_new_weights_without_changing_component_quality(self):
        parent = for_sic("7372")
        weights = dict(parent.weights)
        weights["growth"] = Decimal("25")
        weights["profitability"] = Decimal("10")
        points = {name: Decimal(str(weight))/Decimal("2") for name, weight in parent.weights.items()}
        result = rescale_component_points(points, parent.weights, weights)
        self.assertEqual(result["growth"], Decimal("12.5"))
        self.assertEqual(result["profitability"], Decimal("5"))
        self.assertEqual(sum(result.values()), Decimal("50"))


    def test_candidate_rejects_criteria_outside_component_scale(self):
        parent = for_sic("7372")
        criteria = {name: dict(section) for name, section in parent.criteria.items()}
        criteria["profitability"]["operating_margin"] = ((".30", 16),)
        with self.assertRaises(ValueError):
            candidate_from(parent, version="software-v2-bad-criteria",
                           criteria=criteria, rationale="invalid threshold points",
                           evidence=("journal:sha256:abc",))



if __name__ == "__main__":
    unittest.main()
