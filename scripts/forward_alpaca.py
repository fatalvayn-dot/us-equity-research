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
MAX_REQUESTS = 128
INVALID_RESPONSE_CODES = {"ALPACA_JSON", "ALPACA_ISTENMEYEN_SEMBOL", "ALPACA_GECERSIZ_FIYAT",
                          "ALPACA_TEKRAR_VERI", "ALPACA_SAYFALAMA", "ALPACA_BOYUT_ASIMI"}
HISTORY_DAYS = 100
SYMBOL = re.compile(r"[A-Z0-9][A-Z0-9.-]{0,14}")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class InvalidResponse(ValueError):
    """A received page is untrusted until every field has been validated."""
    def __init__(self, code, message, http_status=200):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def fetch(query, headers, timeout):
    req = Request(URL + "?" + urlencode(query), headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=timeout) as response:
        status = response.status
        if status != 200:
            raise InvalidResponse("ALPACA_JSON", "unexpected HTTP response", status)
        try:
            body = response.read(4_000_001)
        except (OSError, HTTPException) as exc:
            exc.http_status = status
            raise
    if len(body) > 4_000_000:
        raise InvalidResponse("ALPACA_BOYUT_ASIMI", "oversized Alpaca response")
    try:
        return json.loads(body)
    except (json.JSONDecodeError, UnicodeError) as exc:
        exc.body_prefix = safe_error_payload(body, (headers.get("APCA-API-KEY-ID"), headers.get("APCA-API-SECRET-KEY")))
        raise


def safe_diagnostic(value, credentials):
    """Fail closed on headers, tokens, URLs, known secrets or opaque diagnostic data."""
    if value is None:
        return None
    value = str(value)
    # Examine the entire value before truncation. Do not serialize header values,
    # request URLs, authentication material, or arbitrary opaque response fields.
    from urllib.parse import quote, quote_plus, unquote_plus
    from base64 import b64encode
    decoded = unquote_plus(value)
    for secret in credentials:
        if not secret:
            continue
        variants = (str(secret), quote(str(secret), safe=""), quote_plus(str(secret)),
                    json.dumps(str(secret), ensure_ascii=True)[1:-1],
                    b64encode(str(secret).encode()).decode())
        if any(v and (v in value or v in decoded) for v in variants):
            return "[redacted]"
    if (re.search(r"(?i)authorization|apca[-_ ]?api|api[-_ ]?key|secret|credential|password|passwd|cookie|bearer|basic\s|access[-_ ]?token|refresh[-_ ]?token|token\s*[:=]|https?://|header[s]?\s*[:=]", decoded)
            or re.search(r"[A-Za-z0-9_+/=-]{24,}", decoded)
            or re.search(r"[\x00-\x1f\x7f]", value)):
        return "[redacted]"
    # Provider prose is untrusted. Only ordinary diagnostic vocabulary is
    # published; unknown words, arbitrary header values and opaque IDs are not.
    words = set(re.findall(r"[A-Za-z]+", value.lower()))
    allowed = set(("invalid alpaca payload object bars series daily bar fields duplicate unexpected "
                   "symbol symbols pagination oversized response time budget exhausted http error "
                   "connection reset refused aborted remote disconnected network unreachable timed out "
                   "timeout urlopen bad request forbidden unauthorized denied access expired missing "
                   "target page rate limit too many requests internal server service unavailable "
                   "not found unrecognized unknown market data malformed json decode failed "
                   "expecting value line column char at end of input").split())
    if words - allowed or re.search(r"[^A-Za-z\s.,:;()<>!/?'-]", value):
        return "[redacted]"
    return value[:300]


def safe_error_payload(raw, credentials):
    """Retain a prefix only if every field of the diagnostic is safe."""
    if not raw:
        return None
    if len(raw) > 4096:
        return "[redacted]"
    try:
        value = raw.decode("utf-8", errors="strict")
        obj = json.loads(value)
    except (ValueError, UnicodeError):
        # Non-JSON prose can still be a short safe provider diagnostic.
        try:
            return safe_diagnostic(raw.decode("utf-8", errors="strict"), credentials)
        except UnicodeError:
            return "[redacted]"
    if (not isinstance(obj, dict) or not obj or not set(obj) <= {"code", "message", "error"}
            or any(type(v) not in (str, int) for v in obj.values())):
        return "[redacted]"
    for k, v in obj.items():
        if k == "code" and type(v) is int and (100 <= v <= 599 or 10_000_000 <= v <= 99_999_999):
            if any(secret and str(secret) in str(v) for secret in credentials):
                return "[redacted]"
            continue
        if not isinstance(v, str) or safe_diagnostic(v, credentials) == "[redacted]":
            return "[redacted]"
    # Canonical encoding prevents escaped secret/header bypasses. For ordinary
    # safe JSON this retains the original response prefix, including whitespace.
    if any(secret and str(secret) in value for secret in credentials):
        return "[redacted]"
    return value[:300]


def error_body(error, credentials):
    """Only retain a bounded, safe error document, never a market-data response."""
    try:
        return safe_error_payload(error.read(4097), credentials)
    except (AttributeError, TypeError, ValueError, OSError, HTTPException):
        return "[redacted]"


def validate_page(payload, batch, staged, seen, first_day, target):
    if not isinstance(payload, dict) or "bars" not in payload or "error" in payload:
        raise InvalidResponse("ALPACA_JSON", "invalid Alpaca payload object")
    obtained = payload.get("bars")
    if obtained is None:
        obtained = {}
    if not isinstance(obtained, dict):
        raise InvalidResponse("ALPACA_JSON", "invalid Alpaca bars object")
    if set(obtained) - set(batch):
        raise InvalidResponse("ALPACA_ISTENMEYEN_SEMBOL", "unexpected Alpaca symbol")
    page = {s: {} for s in batch}
    for symbol, series in obtained.items():
        if not isinstance(series, list):
            raise InvalidResponse("ALPACA_JSON", "invalid Alpaca series")
        for bar in series:
            try:
                stamp = utc(bar["t"]).astimezone(NY)
                day, price = stamp.date(), bar["c"]
            except (AttributeError, TypeError, KeyError, ValueError, OverflowError):
                raise InvalidResponse("ALPACA_GECERSIZ_FIYAT", "invalid Alpaca daily bar fields") from None
            if day.isoformat() in page[symbol] or day.isoformat() in staged[symbol]:
                raise InvalidResponse("ALPACA_TEKRAR_VERI", "duplicate Alpaca daily bar")
            if (stamp.time() != time.min or day < first_day or day > target
                    or day.weekday() > 4 or type(price) not in (float, int)
                    or (type(price) is int and price.bit_length() > 1023)
                    or not math.isfinite(price) or price <= 0):
                raise InvalidResponse("ALPACA_GECERSIZ_FIYAT", "invalid Alpaca daily bar")
            # The in-page keys and staged keys are both ISO dates.
            day_key = day.isoformat()
            page[symbol][day_key] = price
    token = payload.get("next_page_token")
    if token is not None and (not isinstance(token, str) or not token or len(token) > 4096 or token in seen):
        raise InvalidResponse("ALPACA_SAYFALAMA", "invalid Alpaca pagination")
    return page, token


def collect_bars(symbols, session, *, days=HISTORY_DAYS, total_budget=180, request=fetch,
                 clock=None, timer=monotonic, pause=sleep, credentials=None, receipts=None):
    """One paced lane; commit only fully validated sub-batches, with bounded recovery."""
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
    receipts = [] if receipts is None else receipts
    started = timer()
    deadline = started + max(total_budget, 0)
    key, secret = credentials if credentials is not None else (
        os.getenv("ALPACA_API_KEY_ID"), os.getenv("ALPACA_API_SECRET_KEY"))
    credentials = (key, secret)
    capped = min(datetime.combine(target + timedelta(days=1), time.min, NY).astimezone(timezone.utc)
                 - timedelta(seconds=1), utc(clock()) - timedelta(minutes=16))
    begin = datetime.combine(target - timedelta(days=days), time.min, NY).astimezone(timezone.utc)
    global_error = "ALPACA_MISSING_SECRETS" if not key or not secret else None
    if not global_error and capped < close_for(target):
        global_error = "ALPACA_SIP_DELAY_WINDOW"
    headers = {"APCA-API-KEY-ID":key, "APCA-API-SECRET-KEY":secret, "Accept":"application/json"}
    attempts = 0

    def available():
        return attempts < MAX_REQUESTS and deadline - timer() >= 1

    def wait(seconds):
        # The next call must still have at least one second of budget.
        remaining = deadline - timer()
        if remaining > 0:
            pause(min(seconds, remaining))

    def receipt(batch, index, depth, page_index, status, error=None, code=None, body=None, validated=False):
        receipts.append({"batch_index":index, "symbols":list(batch), "split_depth":depth,
                         "page_index":page_index, "request_index":attempts,
                         "http_status":status, "validated":validated, "error_code":code,
                         "exception_type":type(error).__name__ if error is not None else None,
                         "error_message":safe_diagnostic(str(error.reason if isinstance(error, URLError) else error), credentials) if error is not None else None,
                         "validation_failed":status is not None and not validated and code in INVALID_RESPONSE_CODES,
                         "body_prefix":body})

    def scan(batch, index, depth=0):
        nonlocal global_error, attempts
        if global_error:
            errors.update(dict.fromkeys(batch, global_error))
            return
        if not available():
            errors.update(dict.fromkeys(batch, "ALPACA_BUTCE_BITTI"))
            return
        query = {"symbols":",".join(batch), "timeframe":"1Day", "feed":"sip", "adjustment":"all",
                 "start":begin.isoformat(), "end":capped.isoformat(), "limit":10_000,
                 "sort":"asc", "asof":session, "currency":"USD"}
        seen = set()
        staged = {s:{} for s in batch}
        retries = 0
        page_index = 1
        while available():
            attempts += 1
            code = None
            status = None
            body = None
            error = None
            try:
                payload = request(query, headers, min(20, deadline - timer()))
                status = 200
                if timer() >= deadline:
                    raise InvalidResponse("ALPACA_BUTCE_BITTI", "Alpaca time budget exhausted")
                page, token = validate_page(payload, batch, staged, seen, begin.astimezone(NY).date(), target)
                statuses["200"] += 1
                receipt(batch, index, depth, page_index, 200, body="[redacted: market data]", validated=True)
                for symbol, valid in page.items():
                    staged[symbol].update(valid)
                wait(PACE)
                if token is None:
                    bars.update(staged)
                    return
                seen.add(token)
                query["page_token"] = token
                page_index += 1
                retries = 0
                continue
            except HTTPError as exc:
                error = exc
                status = exc.code
                statuses[str(status)] += 1
                code = f"ALPACA_HTTP_{status}"
                body = error_body(exc, credentials)
                if status in (401,403):
                    global_error = code
                if status == 429:
                    delay = provider_retry_after(exc.headers.get("Retry-After") if exc.headers else None, clock())
                    if retries < 1 and attempts < MAX_REQUESTS and timer() + delay + 1 < deadline:
                        receipt(batch, index, depth, page_index, status, error, code, body)
                        retries += 1
                        wait(max(PACE, delay))
                        continue
                    global_error = code
            except InvalidResponse as exc:
                error, code, status = exc, exc.code, exc.http_status
                body = "[redacted: market data]"
            except (json.JSONDecodeError, UnicodeError) as exc:
                error, code, status = exc, "ALPACA_JSON", 200
                body = getattr(exc, "body_prefix", "[redacted]")
            except (OSError, HTTPException, URLError) as exc:
                error, code = exc, "ALPACA_AG"
                status = getattr(exc, "http_status", None)
            except (AttributeError, TypeError, KeyError, ValueError, OverflowError) as exc:
                error, code, status = exc, "ALPACA_JSON", 200
            receipt(batch, index, depth, page_index, status, error, code, body)
            wait(PACE)
            # Never publish staged pages from a failed request chain. Restart
            # each child at page one, and commit it only on full validation.
            if code == "ALPACA_BUTCE_BITTI":
                errors.update(dict.fromkeys(batch, code))
            elif global_error or len(batch) == 1:
                errors.update(dict.fromkeys(batch, code))
            else:
                mid = len(batch)//2
                scan(batch[:mid], index, depth+1)
                scan(batch[mid:], index, depth+1)
            return
        errors.update(dict.fromkeys(batch, "ALPACA_BUTCE_BITTI"))

    for i in range(0, len(symbols), BATCH):
        scan(symbols[i:i+BATCH], i//BATCH+1)
    return bars, errors, dict(statuses), round(timer()-started,3)


def collect(now, symbols, *, session=None, total_budget=180, bar_reader=collect_bars):
    now = utc(now)
    target = session or now.astimezone(NY).date().isoformat()
    receipts = []
    options = {"total_budget":total_budget}
    if bar_reader is collect_bars:
        options["receipts"] = receipts
    bars, errors, statuses, elapsed = bar_reader(symbols, target, **options)
    invalid_responses = sum(r["validation_failed"] for r in receipts)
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
            "market_provider_http_counts":{SOURCE:statuses}, "elapsed_seconds":elapsed,
            "alpaca_batch_receipts":receipts, "alpaca_invalid_response_count":invalid_responses}


def history_status(bars, errors, target, sessions=250):
    """Verify matching latest SIP sessions against SPY, not merely bar count."""
    benchmark = sorted(bars.get("SPY", {}))[-sessions:]
    reference_ok = len(benchmark)==sessions and benchmark[-1]==target and "SPY" not in errors
    return {s: {"count":len(set(series).intersection(benchmark)), "latest": max(series,default=None),
                "result":errors.get(s) or ("reference_short" if not reference_ok else
                      "verified" if set(benchmark).issubset(series) else "short_or_incomplete")}
            for s,series in bars.items()}
