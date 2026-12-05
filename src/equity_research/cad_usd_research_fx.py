"""Evidence-bound CAD/USD normalization for research, not trading decisions."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from .providers import ProviderFailure
from .transport import Response, strict_json


BALANCE = "fx_balance_period_end"
FLOW = "fx_flow_average"
SPOT = "fx_quote_time_spot"
MAX_SPOT_LAG_NS = 300_000_000_000
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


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
    kind: Literal["fx_balance_period_end", "fx_flow_average"]
    cad_per_usd: Decimal
    start: date | None
    end: date
    source: str

    def __post_init__(self):
        if self.kind not in {BALANCE, FLOW} or not _source(self.source, official_fx=True):
            raise ValueError("unsupported or unofficial CAD/USD FX evidence")
        if not self.cad_per_usd.is_finite() or self.cad_per_usd <= 0:
            raise ValueError("FX must be finite and positive")
        if self.kind == FLOW:
            if self.start is None or self.start >= self.end:
                raise ValueError("flow FX needs an explicit averaging interval")
        elif self.start is not None:
            raise ValueError("period-end FX is a single dated observation")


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


@dataclass(frozen=True)
class QuoteTimePe:
    pe: Decimal
    equity_mid_usd: Decimal
    fx_mid_cad_per_usd: Decimal
    equity_at: datetime
    fx_at: datetime
    equity_timestamp_ns: int
    fx_timestamp_ns: int
    equity_source_url: str
    fx_source_url: str
    equity_payload_sha256: str
    fx_payload_sha256: str
    method: str = SPOT


def _utc_iso_ns(dt):
    if not isinstance(dt, datetime) or dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timezone-aware quote/observation times required")
    delta = dt - _EPOCH
    return ((delta.days * 86400 + delta.seconds) * 1_000_000_000 +
            delta.microseconds * 1000)


def _utc_datetime(ns):
    return _EPOCH + timedelta(microseconds=ns // 1000)


def _ticks(response, path, timestamp_key, as_of):
    if not isinstance(response, Response):
        raise ValueError("trusted market data response required; daily reference FX is not spot")
    u = urlsplit(response.url)
    if (u.scheme != "https" or u.netloc != "api.massive.com" or u.path != path
            or u.query or u.fragment):
        raise ValueError("exact verified market feed endpoint required without credentials")
    retrieved_ns = _utc_iso_ns(response.retrieved_at)
    cutoff_ns = _utc_iso_ns(as_of)
    if retrieved_ns > cutoff_ns:
        raise ValueError("source response retrieved after the evaluation time")
    try:
        payload = strict_json(response.body)
    except ProviderFailure:
        raise ValueError("invalid raw quote payload") from None
    if not isinstance(payload, dict) or payload.get("status") != "OK":
        raise ValueError("raw quote payload has no successful feed result")
    rows = payload.get("results")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("1 to 100 raw verified tick rows required")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid market quote")
        ns = row.get(timestamp_key)
        if type(ns) is not int or not 0 < ns <= retrieved_ns:
            raise ValueError("quote timestamp missing or later than retrieval")
        bid, ask = row.get("bid_price"), row.get("ask_price")
        if any(type(n) not in (int, Decimal) for n in (bid, ask)):
            raise ValueError("actual spot/tick bid and ask required")
        if not 0 < bid <= ask:
            raise ValueError("invalid or crossed market quote")
        mid = (Decimal(bid) + Decimal(ask)) / 2
        if ns in result and result[ns] != mid:
            raise ValueError("ambiguous conflicting quotes at one instant")
        result[ns] = mid
    return result


def quote_date_pe(*, symbol: str, earnings_symbol: str, native_eps: NativeFact,
                  eps_available_on: date, equity: Response, spot: Response,
                  as_of: datetime) -> QuoteTimePe:
    """Use source-bound equity bid/ask midpoint and preceding FX tick midpoint.

    The caller must supply responses from its trusted, bounded, read-only data
    collector (or verified archive), not self-reported quote fields. This module
    never fetches a market feed, relies on a fabricated spot, or places orders.
    """
    _require_native(native_eps)
    if not isinstance(symbol, str) or not symbol or symbol != earnings_symbol or any(
            c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789." for c in symbol):
        raise ValueError("same verified issuer symbol required")
    eq_ticks = _ticks(equity, f"/v3/quotes/{symbol}", "sip_timestamp", as_of)
    fx_ticks = _ticks(spot, "/v3/quotes/C:USD-CAD", "participant_timestamp", as_of)
    eq_ns = max(eq_ticks)
    recent_spot = [n for n in fx_ticks if 0 <= eq_ns - n <= MAX_SPOT_LAG_NS]
    if not recent_spot:
        raise ValueError("no genuine nonfuture FX spot tick within five minutes of quote")
    fx_ns = max(recent_spot)
    equity_at, fx_at = _utc_datetime(eq_ns), _utc_datetime(fx_ns)
    quote_date = equity_at.astimezone(ZoneInfo("America/New_York")).date()
    if (native_eps.currency != "CAD" or native_eps.concept != "diluted_eps"
            or native_eps.start is None or not 350 <= (native_eps.end - native_eps.start).days <= 380
            or native_eps.value <= 0 or type(eps_available_on) is not date
            or not native_eps.end < eps_available_on < quote_date):
        raise ValueError("eligible native EPS must already be published before quote day")
    eq_mid, fx_mid = eq_ticks[eq_ns], fx_ticks[fx_ns]
    return QuoteTimePe((eq_mid * fx_mid) / native_eps.value, eq_mid, fx_mid,
                       equity_at, fx_at, eq_ns, fx_ns, equity.url, spot.url,
                       equity.sha256, spot.sha256)
