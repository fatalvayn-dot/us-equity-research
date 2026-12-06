"""Read-only Stooq US daily CSV fallback for the shadow momentum journal."""
import csv
from datetime import date, timedelta
from hashlib import sha256
from io import StringIO
import math
import re
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from equity_research.forward_closing import close_for
from scripts.market_radar_pilot import signal

BASE = "https://stooq.com/q/d/l/"
MAX_BYTES = 128_000
LOOKBACK_DAYS = 100
SOURCE = "stooq_daily"
BASIS = "stooq_latest_daily_adjusted_series_not_raw"
FIELDS = ["Date", "Open", "High", "Low", "Close", "Volume"]


class ProviderAccessChallenge(ValueError):
    """HTML verification or credential demand is not market data; do not retry."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def source_url(symbol, session):
    # No guessed punctuation/class alias, or unqualified/cross-listed symbol.
    if not re.fullmatch("[A-Z][A-Z0-9]{0,8}", symbol):
        raise ValueError("no reviewed Stooq US mapping for symbol")
    if close_for(session) is None:
        raise ValueError("Stooq requires a reviewed regular NY session")
    return BASE + "?" + urlencode({"s": symbol.lower() + ".us", "i": "d",
                                    "d1": (session - timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m%d"),
                                    "d2": session.strftime("%Y%m%d")})


def parse_history(raw, symbol, session):
    """Use only a completed same-session US daily adjustment series, never HTML or a stale bar."""
    source_url(symbol, session)
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("empty or oversize Stooq response")
    raw_text = raw.decode("utf-8-sig").strip()
    if re.search(r"verify your browser|browser verification|captcha|api[ -]?key|access denied|too many requests|(?:hits|rate)[ -]?limit", raw_text[:4096], re.I):
        raise ProviderAccessChallenge("Stooq access or credential challenge")
    reader = csv.DictReader(StringIO(raw_text))
    if reader.fieldnames != FIELDS:
        raise ValueError("unrecognized Stooq USD daily CSV shape")
    history = []
    first = session - timedelta(days=LOOKBACK_DAYS)
    for row in reader:
        if None in row:
            raise ValueError("extra Stooq fields")
        day = date.fromisoformat(row["Date"])
        if (day.isoformat() != row["Date"] or not first <= day <= session
                or day.weekday() >= 5 or (history and day.isoformat() <= history[-1]["date"])):
            raise ValueError("wrong, duplicate, future, or unsequenced Stooq dates")
        if day >= date(2026, 12, 1) and close_for(day) is None:
            raise ValueError("no regular trading on Stooq bar date")
        open_, high, low, close = [float(row[key]) for key in ("Open", "High", "Low", "Close")]
        volume = float(row["Volume"])
        if (not all(math.isfinite(x) and x > 0 for x in (open_, high, low, close, volume))
                or not low <= min(open_, close) <= max(open_, close) <= high):
            raise ValueError("invalid Stooq price/volume bar")
        history.append({"date": day.isoformat(), "close": close})
    if not history or history[-1]["date"] != session.isoformat():
        raise ValueError("Stooq did not serve the requested real session")
    # In the exact-calendar interval require every intervening known session.
    # No interpolation, and no gaps that would turn a 5/20-session signal into
    # a longer interval. Earlier observations are also bounded and ordered.
    observed = {date.fromisoformat(x["date"]) for x in history}
    check_from = max(min(observed), date(2026, 12, 1))
    for i in range((session - check_from).days + 1):
        d = check_from + timedelta(days=i)
        if close_for(d) is not None and d not in observed:
            raise ValueError("Stooq daily history skipped a known trading session")
    if any((date.fromisoformat(b["date"]) - date.fromisoformat(a["date"])).days > 4
           for a, b in zip(history, history[1:])):
        raise ValueError("Stooq daily history contains an unexplained gap")
    return history


def fetch_market_observation(symbol, session, timeout=12):
    day = date.fromisoformat(session)
    url = source_url(symbol, day)
    request = Request(url, headers={"User-Agent": "us-equity-research-close/1.0", "Accept": "text/csv,text/plain"})
    with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("not a direct Stooq daily response")
        raw = response.read(MAX_BYTES + 1)
    history = parse_history(raw, symbol, day)
    # Stooq has one Close field in this historical CSV, not separately proven
    # unadjusted trade data. Keep it explicitly separate from raw Yahoo prices.
    return dict(signal(history), symbol=symbol, source=SOURCE,
                asset_group="benchmark" if symbol == "SPY" else "ABD_HISSE",
                close_basis=BASIS, history_sha256=sha256(raw).hexdigest())
