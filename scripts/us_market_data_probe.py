"""Salt okunur ABD kapanış veri erişimi provası; puan, defter veya emir yazmaz."""
import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException
import io
import json
import math
from pathlib import Path
import re
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, HTTPRedirectHandler, build_opener

from equity_research.forward_closing import CALENDAR_SOURCE, NY, close_for, utc
from scripts.forward_score_input import ROOT, load_score_input
from scripts.forward_closing import fetch_market_observation, market_source_chain
from scripts import stooq_forward_prices as stooq

PINS = ("SPY", "AAPL", "MSFT")
SOURCES = ("yahoo_chart_daily", "stooq_daily")
SAMPLE_SEED = "us-market-probe-v1"
SCORE_INPUT_PATH = "data/analyst/us-forward-scored-input.json"
SIZE = 10
BODY_LIMIT = 512_000
HTTP_SEMANTICS = {401: "authentication_required", 403: "forbidden", 429: "rate_limited"}
STOP_STATES = frozenset((*HTTP_SEMANTICS.values(), "access_challenge"))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def current_score_input(root=ROOT):
    path = root / SCORE_INPUT_PATH
    return load_score_input(path if path.is_file() else None, root=root)


def sample_symbols(rows):
    names = set()
    for row in rows:
        symbol = row["symbol"]
        if row.get("score_type") not in ("full", "preliminary") or row.get("score") is None:
            continue
        if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.-]{0,14}", symbol):
            raise ValueError("Geçersiz doğrulanmış sembol.")
        names.add(symbol)
    pool = sorted(names.difference(PINS), key=lambda s: (sha256(
        f"{SAMPLE_SEED}:{s}".encode()).digest(), s))
    if len(pool) < SIZE:
        raise ValueError("On farklı puanlı ABD sembolü bulunamadı.")
    return [*PINS, *pool[:SIZE]]


def completed_session(now):
    now = utc(now)
    local = now.astimezone(NY)
    day = local.date()
    today_close = close_for(day)
    is_open = (today_close is not None
               and datetime.combine(day, time(9, 30), NY) <= now < today_close)
    for offset in range(10):
        session = day - timedelta(days=offset)
        close = close_for(session)
        if close is not None and close <= now:
            return session, is_open
    raise ValueError("Önceki tamamlanmış seans takvimde bulunamadı.")


def session_lag(last, expected):
    if last > expected:
        raise ValueError("Bar tarihi beklenen seanstan sonra.")
    try:
        if close_for(last) is None:
            return None
        return sum(close_for(last + timedelta(days=i)) is not None
                   for i in range(1, (expected - last).days + 1))
    except ValueError:
        return None


def fetch_http(url, timeout):
    request = Request(url, headers={"User-Agent": "us-equity-research-market-probe/1.0",
                                    "Accept": "application/json,text/csv,text/plain"})
    opener = build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.read(BODY_LIMIT + 1)
    except HTTPError as error:
        try:
            return error.code, error.read(4096)
        finally:
            error.close()


def provider_url(source, symbol, now, expected):
    key = symbol.replace(".", "-")
    if source == SOURCES[0]:
        return ("https://query1.finance.yahoo.com/v8/finance/chart/"
                + quote(key, safe="") + "?range=1mo&interval=1d&includePrePost=false")
    return "https://stooq.com/q/d/l/?" + urlencode({
        "s": key.lower() + ".us", "i": "d",
        "d1": (expected - timedelta(days=30)).strftime("%Y%m%d"),
        "d2": now.astimezone(NY).date().strftime("%Y%m%d"),
    })


def _semantic_error(value):
    if re.search(r"too many requests|rate[ -]?limit|exceeded (?:your |the )?(?:daily )?(?:hits|request)|\b429\b", value, re.I):
        return "rate_limited", 429
    if re.search(r"forbidden|access denied|\b403\b", value, re.I):
        return "forbidden", 403
    if re.search(r"unauthorized|api key|sign in required|\b401\b", value, re.I):
        return "authentication_required", 401
    if re.search(r"verify your browser|browser verification|captcha", value, re.I):
        return "access_challenge", None
    return None, None


def _positive(value):
    try:
        v = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return v if not isinstance(value, bool) and math.isfinite(v) and v > 0 else None


def _yahoo(raw, symbol):
    chart = json.loads(raw)["chart"]
    error = chart.get("error")
    if error:
        status, code = _semantic_error(json.dumps(error))
        if status:
            return status, code, []
        message = str(error.get("description", "") if isinstance(error, dict) else error)
        return ("empty" if re.search(r"not found|no data|delisted", message, re.I)
                else "provider_error"), None, []
    if not chart.get("result"):
        return "empty", None, []
    result, = chart["result"]
    meta = result["meta"]
    expected_type = "ETF" if symbol == "SPY" else "EQUITY"
    if (meta.get("symbol") != symbol.replace(".", "-") or meta.get("currency") != "USD"
            or meta.get("instrumentType") != expected_type
            or meta.get("exchangeTimezoneName") != NY.key
            or meta.get("dataGranularity") != "1d"):
        return "unexpected_series_identity", None, []
    if not result.get("timestamp"):
        return "empty", None, []
    stamp = result["timestamp"]
    close = result["indicators"]["quote"][0]["close"]
    if any(type(t) is not int for t in stamp):
        return "malformed", None, []
    return "parsed", None, [(datetime.fromtimestamp(t, NY).date(), _positive(c))
                            for t, c in zip(stamp, close, strict=True)]


def _stooq(raw):
    contents = raw.decode("utf-8-sig").strip()
    if not contents or re.fullmatch(r"no (?:data|quotes)[.!]?", contents, re.I):
        return "empty", None, []
    # Some providers return HTTP 200 for denial text; preserve it separately.
    if not contents.startswith("Date,"):
        status, code = _semantic_error(contents[:4096])
        return status or "malformed", code, []
    reader = csv.DictReader(io.StringIO(contents))
    if not {"Date", "Close"}.issubset(reader.fieldnames or []):
        return "malformed", None, []
    return "parsed", None, [(date.fromisoformat(r["Date"]), _positive(r["Close"])) for r in reader]


def _decode(source, symbol, status, raw, now, expected):
    row = {"http_status": status, "semantic_http_status": None, "last_bar_date": None,
           "session_lag": None, "incomplete_bars_ignored": 0}
    if status != 200:
        state = HTTP_SEMANTICS.get(status, "provider_http_error" if status >= 500 else "http_error")
        return dict(row, status=state, semantic_http_status=status if status in HTTP_SEMANTICS else None)
    if not raw or len(raw) > BODY_LIMIT:
        return dict(row, status="empty" if not raw else "oversize")
    try:
        if source == SOURCES[0] and not raw.lstrip().startswith(b"{"):
            text_status, code = _semantic_error(raw[:4096].decode("utf-8", errors="replace"))
            state, bars = text_status or "malformed", []
        elif source == SOURCES[0]:
            state, code, bars = _yahoo(raw, symbol)
        else:
            state, code, bars = _stooq(raw)
    except (KeyError, IndexError, TypeError, ValueError, OverflowError, OSError, AttributeError):
        return dict(row, status="malformed")
    row["semantic_http_status"] = code
    if state != "parsed":
        return dict(row, status=state)
    days = [d for d, _ in bars]
    if len(days) != len(set(days)):
        return dict(row, status="duplicate_bar_dates")
    today = now.astimezone(NY).date()
    if any(day > today for day in days):
        return dict(row, status="future_bar")
    row["incomplete_bars_ignored"] = sum(d > expected for d in days)
    valid = [d for d, close in bars if close is not None and d <= expected]
    if not valid:
        return dict(row, status="empty")
    last = max(valid)
    row.update(last_bar_date=last.isoformat(), session_lag=session_lag(last, expected))
    if last == expected:
        return dict(row, status="ok")
    try:
        if close_for(last) is None:
            return dict(row, status="non_session_bar")
    except ValueError:
        pass  # The stale date survives even if calendar cannot count its lag.
    return dict(row, status="stale")


def live_compatibility(symbols, expected, *, fetch=None, fallback_fetch=None, wait=sleep, clock=monotonic):
    """Try production lanes in order; raw availability alone is not compatibility."""
    lanes = [(SOURCES[0], fetch or fetch_market_observation)]
    if fallback_fetch is not None:
        lanes.append((SOURCES[1], fallback_fetch))
    session = expected.isoformat()
    rows, halted = [], {}
    for symbol in symbols:
        attempts = []
        for source, getter in lanes:
            row = {"symbol": symbol, "source": source, "http_status": None,
                   "last_bar_date": None, "latency_ms": None}
            if source in halted:
                attempts.append(dict(row, status="not_attempted_provider_halted", blocked_by=halted[source]))
                continue
            start = clock()
            try:
                getter(symbol, session)
                row.update(status="ok", http_status=200, last_bar_date=session, currency="USD",
                           exchange_timezone=NY.key, granularity="1d",
                           regular_session=session)
            except HTTPError as error:
                state = HTTP_SEMANTICS.get(error.code, "provider_http_error")
                row.update(status=state, http_status=error.code)
                if state in STOP_STATES:
                    halted[source] = state
                error.close()
            except stooq.ProviderAccessChallenge:
                row.update(status="access_challenge")
                halted[source] = row["status"]
            except TimeoutError:
                row.update(status="timeout")
            except (OSError, ValueError, TypeError, KeyError, IndexError, OverflowError, HTTPException) as error:
                row.update(status="live_series_unavailable", error_type=type(error).__name__)
            row["latency_ms"] = round((clock() - start) * 1000, 2)
            attempts.append(row)
            if source not in halted:
                wait(0.35 if source == SOURCES[0] else 1.25)
            if row["status"] == "ok":
                break
        choice = next((a for a in attempts if a["status"] == "ok"), attempts[0])
        rows.append(dict(choice, attempts=attempts))
    good = sum(row["status"] == "ok" for row in rows)
    spy_ok = any(row["symbol"] == "SPY" and row["status"] == "ok" for row in rows)
    return {"status": "pass" if spy_ok and good * 10 >= 9 * len(rows) else "fail",
            "successful_count": good, "requested_count": len(rows),
            "coverage_pct": round(100 * good / len(rows), 2), "spy_ok": spy_ok,
            "expected_session": session, "halted_reason": halted.get(SOURCES[0]),
            "halted_providers": halted, "rows": rows}


def probe(score_input, *, now=None, fetch=fetch_http, wait=sleep, clock=monotonic, timeout=12, initial_halted=None, diagnostic_sources=(SOURCES[0],)):
    now = utc(now if now is not None else datetime.now(timezone.utc))
    expected, market_open = completed_session(now)
    symbols = sample_symbols(score_input["scores"])
    halted = dict(initial_halted or {})
    retry_used = set()
    rows = []
    for symbol in symbols:
        attempts = []
        for provider in diagnostic_sources:
            if provider in halted:
                attempts.append({"source": provider, "status": "not_attempted_provider_halted",
                                 "blocked_by": halted[provider], "http_status": None,
                                 "semantic_http_status": None, "last_bar_date": None,
                                 "session_lag": None, "latency_ms": None})
                continue
            url = provider_url(provider, symbol, now, expected)
            for index in (1, 2):
                start = clock()
                try:
                    code, body = fetch(url, timeout)
                    response = _decode(provider, symbol, code, body, now, expected)
                except (TimeoutError, OSError, URLError, HTTPException) as exc:
                    cause = getattr(exc, "reason", exc)
                    response = {"status": "timeout" if isinstance(cause, TimeoutError) else "transport_error",
                                "http_status": None, "semantic_http_status": None,
                                "last_bar_date": None, "session_lag": None,
                                "error_type": type(cause).__name__}
                response.update(source=provider, url=url, latency_ms=round((clock() - start) * 1000, 2),
                                attempt=index)
                attempts.append(response)
                state = response["status"]
                if state in STOP_STATES:
                    halted[provider] = state
                if (index == 1 and state in ("timeout", "transport_error", "provider_http_error")
                        and provider not in retry_used):
                    retry_used.add(provider)
                    wait(1.0)
                else:
                    break
            wait(0.15)
        ok_sources = list(dict.fromkeys(a["source"] for a in attempts if a["status"] == "ok"))
        rows.append({"symbol": symbol, "ok": bool(ok_sources), "ok_sources": ok_sources,
                     "attempts": attempts})
    good = sum(row["ok"] for row in rows)
    spy_ok = rows[0]["ok"]
    return {
        "status": "pass" if spy_ok and good * 10 >= 9 * len(rows) else "fail",
        "checked_at_utc": now.isoformat(), "expected_session": expected.isoformat(),
        "calendar_source": CALENDAR_SOURCE, "market_open": market_open,
        "sample_seed": SAMPLE_SEED, "selected_symbols": symbols,
        "score_model_version": score_input.get("model_version"),
        "score_input_mode": score_input.get("mode"),
        "score_reference_at": score_input.get("reference_at"),
        "successful_count": good, "requested_count": len(rows),
        "coverage_pct": round(100 * good / len(rows), 2), "spy_ok": spy_ok,
        "halted_providers": halted, "rows": rows, "research_only": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="İsteğe bağlı bağımsız JSON kanıt dosyası")
    args = parser.parse_args()
    try:
        score_input = current_score_input()
        now = datetime.now(timezone.utc)
        expected, _ = completed_session(now)
        symbols = sample_symbols(score_input["scores"])
        live = live_compatibility(symbols, expected)
        # Reuse the production-compatible attempt, not a second burst of
        # equivalent requests. No independent source has been verified.
        result = {"status": live["status"], "checked_at_utc": now.isoformat(),
                  "expected_session": expected.isoformat(), "calendar_source": CALENDAR_SOURCE,
                  "sample_seed": SAMPLE_SEED, "selected_symbols": symbols,
                  "score_model_version": score_input.get("model_version"),
                  "score_input_mode": score_input.get("mode"),
                  "score_reference_at": score_input.get("reference_at"),
                  "successful_count": live["successful_count"], "requested_count": live["requested_count"],
                  "coverage_pct": live["coverage_pct"], "spy_ok": live["spy_ok"],
                  "halted_providers": live["halted_providers"], "rows": live["rows"],
                  "raw_probe_status": "not_repeated", "live_compatibility": live, "research_only": True,
                  "market_source_chain": market_source_chain(),
                  "independent_source_candidate": {
                      "provider": "alpaca_market_data", "status": "not_attempted_authorized_access_missing",
                      "expected_session": expected.isoformat(), "same_13_symbols": symbols,
                      "coverage_pct": None, "verified_as_live_fallback": False,
                      "reference": "https://docs.alpaca.markets/us/reference/stockbars",
              }}
    except (ValueError, KeyError, OSError, TypeError) as error:
        result = {"status": "error", "error_type": type(error).__name__,
                  "reason": str(error), "research_only": True}
    data = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    if args.out:
        # Never replace a pre-existing file or append to other artifacts/journals.
        with args.out.open("x", encoding="utf-8") as handle:
            handle.write(data + "\n")
    print(data)
    return {"pass": 0, "fail": 2, "error": 1}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
