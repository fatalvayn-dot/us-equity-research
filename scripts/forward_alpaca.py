"""Bounded, read-only Alpaca historical SIP; never serialize market prices in receipts."""
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException
import json
import math
import os
import re
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from equity_research.forward_closing import NY, close_for, utc
from scripts.market_radar_pilot import signal

SOURCE = "alpaca_sip_daily"
BASIS = "alpaca_sip_adjustment_all_not_published"
URL = "https://data.alpaca.markets/v2/stocks/bars"
BATCH = 50
PACE = 0.6
HISTORY_DAYS = 100
SYMBOL = re.compile(r"[A-Z0-9][A-Z0-9.-]{0,14}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(query, headers, timeout):
    req = Request(URL + "?" + urlencode(query), headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=timeout) as response:
        body = response.read(4_000_001)
    if len(body) > 4_000_000:
        raise ValueError("oversized Alpaca response")
    return json.loads(body)


def collect_bars(symbols, session, *, days=HISTORY_DAYS, total_budget=180, request=fetch,
                 clock=None, timer=monotonic, pause=sleep, credentials=None,
                 adjustment="all", include_volume=False):
    """Return in-memory series and safe telemetry; enforce one request lane."""
    if adjustment not in {"all", "raw", "split"}:
        raise ValueError("invalid Alpaca adjustment")
    from scripts.forward_closing import provider_retry_after
    clock = clock or (lambda: datetime.now(timezone.utc))
    target = date.fromisoformat(session)
    symbols = sorted(set(symbols))
    if (target.isoformat() != session or close_for(target) is None
            or any(not isinstance(s, str) or not SYMBOL.fullmatch(s) for s in symbols)):
        raise ValueError("invalid Alpaca run targets")
    bars = {s: {} for s in symbols}
    errors = {}
    statuses = Counter({"200":0, "401":0, "403":0, "429":0})
    started = timer()
    deadline = started + max(total_budget, 0)
    key, secret = credentials if credentials is not None else (
        os.getenv("ALPACA_API_KEY_ID"), os.getenv("ALPACA_API_SECRET_KEY"))
    capped = min(datetime.combine(target + timedelta(days=1), time.min, NY).astimezone(timezone.utc)
                 - timedelta(seconds=1), utc(clock()) - timedelta(minutes=16))
    begin = datetime.combine(target - timedelta(days=days), time.min, NY).astimezone(timezone.utc)
    global_error = "ALPACA_MISSING_SECRETS" if not key or not secret else None
    if not global_error and capped < close_for(target):
        global_error = "ALPACA_SIP_DELAY_WINDOW"
    headers = {"APCA-API-KEY-ID":key, "APCA-API-SECRET-KEY":secret, "Accept":"application/json"}
    for i in range(0, len(symbols), BATCH):
        batch = symbols[i:i+BATCH]
        if global_error:
            errors.update(dict.fromkeys(batch, global_error))
            continue
        query = {"symbols":",".join(batch), "timeframe":"1Day", "feed":"sip", "adjustment":adjustment,
                 "start":begin.isoformat(), "end":capped.isoformat(), "limit":10_000,
                 "sort":"asc", "asof":session, "currency":"USD"}
        seen = set()
        retries = 0
        while True:
            remaining = deadline - timer()
            if remaining < 1:
                global_error = "ALPACA_TIME_BUDGET"
                errors.update(dict.fromkeys(batch, global_error))
                break
            try:
                payload = request(query, headers, min(20, remaining))
                statuses["200"] += 1
                obtained = payload.get("bars") or {}
                if not isinstance(obtained, dict) or set(obtained) - set(batch):
                    raise ValueError("invalid Alpaca symbol page")
                page = {s: {} for s in batch}
                for symbol, series in obtained.items():
                    for bar in series:
                        stamp = utc(bar["t"]).astimezone(NY)
                        day, price = stamp.date(), bar["c"]
                        if (stamp.time() != time.min or day < begin.astimezone(NY).date()
                                or day > target or day.weekday() > 4 or day in page[symbol]
                                or day in bars[symbol] or type(price) not in (float,int)
                                or not math.isfinite(price) or price <= 0):
                            raise ValueError("invalid Alpaca daily bar")
                        if include_volume:
                            volume = bar["v"]
                            if type(volume) is not int or volume < 0:
                                raise ValueError("invalid Alpaca daily volume")
                            price = (price, volume)
                        page[symbol][day.isoformat()] = price
                token = payload.get("next_page_token")
                if token is not None and (not isinstance(token, str) or not token or len(token) > 4096 or token in seen):
                    raise ValueError("invalid Alpaca pagination")
                for symbol, valid in page.items():
                    bars[symbol].update(valid)
                pause(PACE)
                if token is None:
                    break
                seen.add(token)
                query["page_token"] = token
                retries = 0
            except HTTPError as error:
                statuses[str(error.code)] += 1
                code = f"ALPACA_HTTP_{error.code}"
                if error.code in (401,403):
                    global_error = code
                if error.code == 429:
                    delay = provider_retry_after(error.headers.get("Retry-After") if error.headers else None, clock())
                    if retries < 1 and timer() + delay + 1 < deadline:
                        retries += 1
                        pause(delay)
                        continue
                    global_error = code
                errors.update(dict.fromkeys(batch, code))
                break
            except (AttributeError, TypeError, KeyError, ValueError, OSError, HTTPException, URLError):
                errors.update(dict.fromkeys(batch, "ALPACA_INVALID_OR_TRANSPORT"))
                pause(PACE)
                break
    return bars, errors, dict(statuses), round(timer()-started,3)


def collect(now, symbols, *, session=None, total_budget=180, bar_reader=collect_bars):
    now = utc(now)
    target = session or now.astimezone(NY).date().isoformat()
    bars, errors, statuses, elapsed = bar_reader(symbols, target, total_budget=total_budget)
    forecasts, pending = [], {}
    for symbol, series in bars.items():
        hist = [{"date":day,"close":price} for day,price in sorted(series.items())]
        if symbol in errors or target not in series or len(hist)<22:
            pending[symbol] = [errors.get(symbol) or (
                "ALPACA_TARGET_BAR_MISSING" if target not in series else "ALPACA_SHORT_HISTORY")]
            continue
        result = signal(hist)
        forecasts.append(dict(result, symbol=symbol, source=SOURCE,
                              asset_group="benchmark" if symbol=="SPY" else "ABD_HISSE",
                              history_sha256=sha256(json.dumps(hist,separators=(",",":")).encode()).hexdigest()))
    return {"mode":"live_attempt","decision_weight":0,"forecasts":forecasts,"pending_symbols":pending,
            "generated_at_utc":datetime.now(timezone.utc).isoformat(),
            "market_provider_http_counts":{SOURCE:statuses}, "elapsed_seconds":elapsed}


def history_status(bars, errors, target, sessions=250):
    """Verify matching latest SIP sessions against SPY, not merely bar count."""
    benchmark = sorted(bars.get("SPY", {}))[-sessions:]
    reference_ok = len(benchmark)==sessions and benchmark[-1]==target and "SPY" not in errors
    return {s: {"count":len(set(series).intersection(benchmark)), "latest": max(series,default=None),
                "result":errors.get(s) or ("reference_short" if not reference_ok else
                      "verified" if set(benchmark).issubset(series) else "short_or_incomplete")}
            for s,series in bars.items()}
