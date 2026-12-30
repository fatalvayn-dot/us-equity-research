"""Versioned sector research hypotheses and safe model-candidate construction.

The registry keeps the existing 100-point weights as a baseline, not a permanent
truth. Sector-specific profitability bands are inherited from sector_models.
Candidates are immutable and require a rationale plus evidence references.
"""
from dataclasses import dataclass
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
import re

from .policy import SCORE_WEIGHTS
from .sector_models import MODELS, PROFIT_BANDS

REGISTRY_VERSION = "sector-model-registry-v1"
COMPONENTS = tuple(SCORE_WEIGHTS)
BASELINE_WEIGHTS = MappingProxyType({
    name: Decimal(str(weight)) for name, weight in SCORE_WEIGHTS.items()
})

_BASE_CRITERIA = {
    "financial_strength": {
        "liabilities_to_assets": ((".3", 10), (".5", 7.5), (".7", 5), ("1", 2.5)),
        "current_ratio": (("2", 10), ("1.5", 7.5), ("1", 5), (".75", 2.5)),
    },
    "valuation": {
        "fcf_yield": ((".08", 20), (".06", 15), (".04", 10), (".02", 5)),
    },
    "growth": {
        "revenue_growth": ((".20", 20), (".10", 15), (".05", 10), ("0", 5)),
    },
    "profitability": {},
    "cash_flow": {
        "fcf_margin": ((".20", 15), (".10", 10), (".05", 5), ("0", 2)),
    },
    "risk": {
        "volatility_penalty": ((".60", 3), (".40", 2), (".25", 1)),
        "dollar_volume_tiers": (("50000000", 0), ("10000000", 1), ("0", 2)),
        "net_loss_penalty": "2",
        "watch_flag_penalty": "2",
    },
}


def _decimal(value):
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("invalid model decimal") from None
    if not result.is_finite():
        raise ValueError("non-finite model decimal")
    return result


def _freeze_criteria(criteria):
    expected = {
        "financial_strength": {"liabilities_to_assets", "current_ratio"},
        "valuation": {"fcf_yield"},
        "growth": {"revenue_growth"},
        "profitability": {"operating_margin"},
        "cash_flow": {"fcf_margin"},
        "risk": {"volatility_penalty", "dollar_volume_tiers", "net_loss_penalty", "watch_flag_penalty"},
    }
    if not isinstance(criteria, Mapping) or set(criteria) != set(COMPONENTS):
        raise ValueError("sector criteria must define all six components")
    frozen = {}
    for component in COMPONENTS:
        section = criteria[component]
        if not isinstance(section, Mapping) or set(section) != expected[component]:
            raise ValueError("sector component criteria schema mismatch")
        normalized = {}
        for key, value in section.items():
            if key in {"net_loss_penalty", "watch_flag_penalty"}:
                penalty = _decimal(value)
                if penalty < 0:
                    raise ValueError("risk penalties must be nonnegative")
                normalized[key] = penalty
                continue
            if not isinstance(value, (list, tuple)) or not value:
                raise ValueError("criterion bands must be non-empty")
            pairs = []
            for pair in value:
                if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError("criterion band must be a threshold/points pair")
                threshold, points = _decimal(pair[0]), _decimal(pair[1])
                if points < 0 or points > BASELINE_WEIGHTS[component]:
                    raise ValueError("criterion points outside baseline component range")
                pairs.append((threshold, points))
            if len({threshold for threshold, _ in pairs}) != len(pairs):
                raise ValueError("duplicate criterion threshold")
            ascending = key == "liabilities_to_assets"
            if any((a[0] < b[0]) != ascending for a, b in zip(pairs, pairs[1:])):
                raise ValueError("criterion thresholds out of order")
            if key == "dollar_volume_tiers":
                if pairs[-1][0] != 0:
                    raise ValueError("liquidity penalty must cover zero volume")
                if any(pairs[i][0] <= pairs[i+1][0] or pairs[i][1] > pairs[i+1][1]
                       for i in range(len(pairs)-1)):
                    raise ValueError("liquidity penalty tiers must descend in volume and rise in penalty")
            elif any(pairs[i][1] < pairs[i+1][1] for i in range(len(pairs)-1)):
                raise ValueError("criterion points must not increase at weaker bands")
            normalized[key] = tuple(pairs)
        if component == "financial_strength" and sum(
            bands[0][1] for bands in normalized.values()
        ) > BASELINE_WEIGHTS[component]:
            raise ValueError("combined financial strength exceeds budget")
        frozen[component] = MappingProxyType(normalized)
    return MappingProxyType(frozen)


def _validate_weights(weights):
    if not isinstance(weights, Mapping):
        raise ValueError("weights must be a mapping")
    if set(weights) != set(COMPONENTS):
        raise ValueError("weights must define all six components")
    result = {name: _decimal(weights[name]) for name in COMPONENTS}
    if any(value < 0 for value in result.values()) or sum(result.values()) != Decimal("100"):
        raise ValueError("sector weights must be nonnegative and total 100")
    return MappingProxyType(result)


@dataclass(frozen=True)
class SectorModel:
    model_id: str
    family: str
    version: str
    weights: object
    criteria: object
    parent_version: str | None = None
    rationale: str = ""
    evidence: tuple = ()

    def __post_init__(self):
        if self.model_id not in PROFIT_BANDS or self.family != self.model_id:
            raise ValueError("unknown sector family")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("model version required")
        if not isinstance(self.rationale, str) or not self.rationale.strip():
            raise ValueError("model change rationale required")
        if not isinstance(self.evidence, (list, tuple)) or not self.evidence or any(
            not isinstance(item, str) or not item.strip() for item in self.evidence
        ):
            raise ValueError("model change evidence references required")
        weights = _validate_weights(self.weights)
        criteria = _freeze_criteria(self.criteria)
        version = self.version.strip()
        if version == REGISTRY_VERSION:
            if (self.parent_version is not None or weights != BASELINE_WEIGHTS or
                    criteria != _baseline_criteria(self.model_id)):
                raise ValueError("registry baseline cannot be overridden in place")
        elif (not isinstance(self.parent_version, str) or not self.parent_version.strip()
              or self.parent_version.strip() == version):
            raise ValueError("distinct parent version required")
        object.__setattr__(self, "weights", weights)
        object.__setattr__(self, "criteria", criteria)
        object.__setattr__(self, "version", version)
        object.__setattr__(self, "evidence", tuple(item.strip() for item in self.evidence))

    @property
    def profitability_bands(self):
        return self.criteria["profitability"]["operating_margin"]


def _baseline_criteria(model_id):
    criteria = {name: dict(section) for name, section in _BASE_CRITERIA.items()}
    criteria["profitability"] = {"operating_margin": PROFIT_BANDS[model_id]}
    return _freeze_criteria(criteria)


def for_sic(sic):
    """Return the exact SIC model; unknown or malformed SIC never gets a generic fallback."""
    if not isinstance(sic, str) or not re.fullmatch(r"[0-9]{4}", sic):
        return None
    model_id = MODELS.get(sic)
    if model_id is None:
        return None
    return SectorModel(
        model_id=model_id,
        family=model_id,
        version=REGISTRY_VERSION,
        weights=BASELINE_WEIGHTS,
        criteria=_baseline_criteria(model_id),
        rationale="100 puanlık başlangıç hipotezi; SIC ailesine özgü faaliyet kâr marjı eşikleri.",
        evidence=("src/equity_research/policy.py", "src/equity_research/sector_models.py"),
    )


def candidate_from(parent, *, version, weights=None, criteria=None, rationale, evidence):
    """Build a new immutable challenger; never mutates or silently replaces its parent."""
    if not isinstance(parent, SectorModel):
        raise ValueError("valid parent sector model required")
    return SectorModel(
        model_id=parent.model_id,
        family=parent.family,
        version=version,
        weights=parent.weights if weights is None else weights,
        criteria=parent.criteria if criteria is None else criteria,
        parent_version=parent.version,
        rationale=rationale,
        evidence=evidence,
    )


def rescale_component_points(points, base_weights, target_weights):
    """Preserve each component's achieved fraction while applying a new 100-point weight set."""
    if set(points) != set(COMPONENTS) or set(base_weights) != set(COMPONENTS):
        raise ValueError("all six component scores and baseline weights required")
    target = _validate_weights(dict(target_weights))
    result = {}
    for name in COMPONENTS:
        base = _decimal(base_weights[name])
        score = _decimal(points[name])
        if base <= 0 or score < 0 or score > base:
            raise ValueError("component score outside baseline bounds")
        result[name] = score * target[name] / base
    return result
