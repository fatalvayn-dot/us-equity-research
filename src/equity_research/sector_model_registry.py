"""Versioned sector research hypotheses and safe model-candidate construction.

The registry keeps the existing 100-point weights as a baseline, not a permanent
truth. Sector-specific profitability bands are inherited from sector_models.
Candidates are immutable and require a rationale plus evidence references.
"""
from dataclasses import dataclass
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
    if not isinstance(criteria, dict) or set(criteria) != set(COMPONENTS):
        raise ValueError("sector criteria must define all six components")
    frozen = {}
    for component in COMPONENTS:
        section = criteria[component]
        if not isinstance(section, dict) or not section:
            raise ValueError("sector component criteria must be non-empty")
        frozen[component] = MappingProxyType({
            key: tuple(tuple(item) if isinstance(item, (list, tuple)) else item
                       for item in value) if isinstance(value, (list, tuple)) else value
            for key, value in section.items()
        })
    return MappingProxyType(frozen)


def _validate_weights(weights):
    if not isinstance(weights, dict) and not isinstance(weights, MappingProxyType):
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


def for_sic(sic):
    """Return the exact SIC model; unknown or malformed SIC never gets a generic fallback."""
    if not isinstance(sic, str) or not re.fullmatch(r"[0-9]{4}", sic):
        return None
    model_id = MODELS.get(sic)
    if model_id is None:
        return None
    criteria = {name: dict(section) for name, section in _BASE_CRITERIA.items()}
    criteria["profitability"] = {"operating_margin": PROFIT_BANDS[model_id]}
    return SectorModel(
        model_id=model_id,
        family=model_id,
        version=REGISTRY_VERSION,
        weights=BASELINE_WEIGHTS,
        criteria=_freeze_criteria(criteria),
        rationale="100 puanlık başlangıç hipotezi; SIC ailesine özgü faaliyet kâr marjı eşikleri.",
        evidence=("src/equity_research/policy.py", "src/equity_research/sector_models.py"),
    )


def candidate_from(parent, *, version, weights=None, criteria=None, rationale, evidence):
    """Build a new immutable challenger; never mutates or silently replaces its parent."""
    if not isinstance(parent, SectorModel):
        raise ValueError("valid parent sector model required")
    if not isinstance(version, str) or not version.strip() or version == parent.version:
        raise ValueError("new distinct model version required")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("model change rationale required")
    if not isinstance(evidence, (list, tuple)) or not evidence or any(
        not isinstance(item, str) or not item.strip() for item in evidence
    ):
        raise ValueError("model change evidence references required")
    next_weights = _validate_weights(dict(parent.weights) if weights is None else weights)
    next_criteria = _freeze_criteria(
        {name: dict(parent.criteria[name]) for name in COMPONENTS} if criteria is None else criteria
    )
    return SectorModel(
        model_id=parent.model_id,
        family=parent.family,
        version=version.strip(),
        weights=next_weights,
        criteria=next_criteria,
        parent_version=parent.version,
        rationale=rationale.strip(),
        evidence=tuple(evidence),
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
