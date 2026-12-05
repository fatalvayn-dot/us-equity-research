"""Evidence-bound CAD/USD normalization for research, not trading decisions."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from urllib.parse import urlsplit


BALANCE = "fx_balance_period_end"
FLOW = "fx_flow_average"
SPOT = "fx_quote_date_spot"


def _source(url, official_fx=False):
    u = urlsplit(url)
    return u.scheme == "https" and bool(u.hostname) and (
        not official_fx or u.hostname in {"www.bankofcanada.ca", "bankofcanada.ca"})


@dataclass(frozen=True)
class NativeFact:
    value: Decimal
    currency: str
    concept: str
    start: date | None
    end: date
    source: str


@dataclass(frozen=True)
class CadPerUsdFx:
    kind: Literal["fx_balance_period_end", "fx_flow_average", "fx_quote_date_spot"]
    cad_per_usd: Decimal
    start: date | None
    end: date
    source: str

    def __post_init__(self):
        if self.kind not in {BALANCE, FLOW, SPOT} or not _source(self.source, official_fx=True):
            raise ValueError("unsupported or unofficial CAD/USD FX evidence")
        if not self.cad_per_usd.is_finite() or self.cad_per_usd <= 0:
            raise ValueError("FX must be finite and positive")
        if self.kind == FLOW:
            if self.start is None or self.start >= self.end:
                raise ValueError("flow FX needs an explicit averaging interval")
        elif self.start is not None:
            raise ValueError("period-end and quote-date FX are single observations")


@dataclass(frozen=True)
class AnalyticalUsd:
    value: Decimal
    original: NativeFact
    fx: CadPerUsdFx


def _require_native(fact):
    if not isinstance(fact, NativeFact) or not fact.concept or not _source(fact.source):
        raise ValueError("original source-native fact required")
    if not fact.value.is_finite() or (fact.start is not None and fact.start >= fact.end):
        raise ValueError("invalid original fact")


def translate_to_usd(fact: NativeFact, fx: CadPerUsdFx) -> AnalyticalUsd:
    _require_native(fact)
    expected = BALANCE if fact.start is None else FLOW
    if (fact.currency != "CAD" or fx.kind != expected
            or (fact.start, fact.end) != (fx.start, fx.end)):
        raise ValueError("FX does not bind to this original fact and reporting interval")
    return AnalyticalUsd(fact.value / fx.cad_per_usd, fact, fx)


def native_ratio(numerator: NativeFact, denominator: NativeFact) -> Decimal:
    _require_native(numerator)
    _require_native(denominator)
    if (numerator.currency, numerator.start, numerator.end) != (
            denominator.currency, denominator.start, denominator.end):
        raise ValueError("ratio requires same currency and reporting interval")
    if denominator.value == 0:
        raise ValueError("zero ratio denominator")
    return numerator.value / denominator.value


def native_annual_growth(current: NativeFact, prior: NativeFact) -> Decimal:
    _require_native(current)
    _require_native(prior)
    if (current.currency, current.concept) != (prior.currency, prior.concept):
        raise ValueError("growth requires the same native currency and accounting concept")
    if not current.start or not prior.start:
        raise ValueError("flow periods required")
    if (prior.end + timedelta(days=1) != current.start
            or any(not 350 <= (f.end - f.start).days <= 380 for f in (current, prior))):
        raise ValueError("growth requires consecutive comparable annual periods")
    if prior.value <= 0:
        raise ValueError("positive prior period required")
    return current.value / prior.value - 1


def quote_date_pe(*, symbol: str, earnings_symbol: str, price_usd: Decimal,
                  price_date: date, price_source: str, native_eps: NativeFact,
                  eps_available_on: date, spot: CadPerUsdFx) -> Decimal:
    """Convert the USD quote into native CAD, never the EPS with annual FX.

    The official Bank of Canada daily indication stands in for quote-date spot;
    it is not a guaranteed executable or instant FX quote.
    """
    _require_native(native_eps)
    if (not symbol or symbol != earnings_symbol or not _source(price_source)
            or not price_usd.is_finite() or price_usd <= 0
            or native_eps.currency != "CAD" or native_eps.concept != "diluted_eps"
            or native_eps.start is None or not 350 <= (native_eps.end - native_eps.start).days <= 380
            or native_eps.value <= 0 or not native_eps.end < eps_available_on <= price_date):
        raise ValueError("verified, comparable, already-published native annual EPS and quote required")
    if spot.kind != SPOT or spot.end != price_date:
        raise ValueError("official daily quote-date spot required; no older-date or annual fallback")
    return (price_usd * spot.cad_per_usd) / native_eps.value
