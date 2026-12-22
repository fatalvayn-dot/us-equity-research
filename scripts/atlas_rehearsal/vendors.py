"""Offline projections. No network SDK. Timestamps label sessions, not availability."""
from datetime import datetime, timezone
from math import isfinite
from zoneinfo import ZoneInfo
from .boundary import instant, LOCK, close_utc
from .daily import I

NY = ZoneInfo("America/New_York")


def connect(provider, factory):
    # No reviewed transport credentials or private execution binding in this build.
    # A caller-supplied statement of rights must never authorize a client.
    raise PermissionError("TRANSPORT_DISABLED")


def require(ok):
    if not ok:
        raise ValueError("UNVERIFIED")


def positive(x):
    return type(x) in (float, int) and isfinite(x) and x > 0


def daily(provider, symbol, payload):
    """Consume one instrument's complete daily response, return only a date mask."""
    if provider == "iex":
        require(payload["feed"] == "iex" and payload["adjustment"] == "raw")
        data = payload["response"]
        require(not data.get("next_page_token") and set(data["bars"]) == {symbol})
        rows = data["bars"][symbol]
    elif provider == "massive":
        require(payload["ticker"] == symbol and payload["adjusted"] is False
                and payload["status"] == "OK" and not payload.get("next_url"))
        rows = payload["results"]
        require(len(rows) == payload["resultsCount"])
    elif provider == "tiingo":
        # Single-ticker historical endpoint binds symbol in request path.
        require(payload["requested"] == symbol)
        rows = payload["response"]
    else:
        raise ValueError("FEED")
    require(type(rows) is list and rows)
    dates = set()
    for row in rows:
        if provider == "tiingo":
            stamp = instant(row["date"].replace("Z","+00:00"))
            require(row.get("ticker", symbol) == symbol and positive(row["splitFactor"])
                    and type(row["divCash"]) in (int,float) and isfinite(row["divCash"]))
            names = ("open", "high", "low", "close")
        else:
            if provider == "massive":
                require(type(row["t"]) is int)
                stamp = datetime.fromtimestamp(row["t"]/1000, timezone.utc)
            else:
                stamp = instant(row["t"].replace("Z","+00:00"))
            stamp = stamp.astimezone(NY)
            names = ("o","h","l","c")
        day = stamp.date().isoformat()
        require(stamp.time() == datetime.min.time() and day in I and day not in dates)
        o,h,l,c = (row[k] for k in names)
        require(all(positive(x) for x in (o,h,l,c)) and l <= min(o,c) <= max(o,c) <= h)
        dates.add(day)
    return frozenset(dates)


def event_dates(provider, symbol, rows):
    """Hints only. Absence never certifies a complete event ledger."""
    require(provider in ("massive","tiingo"))
    hints = set()
    for r in rows:
        require(r.get("ticker", symbol if provider=="tiingo" else None) == symbol)
        if provider == "massive":
            if "execution_date" in r:
                require(positive(r["split_from"]) and positive(r["split_to"]))
                hints.add((r["execution_date"], "split"))
            else:
                hints.add((r["ex_dividend_date"], "dividend"))
        else:
            d = instant(r["date"].replace("Z","+00:00")).date().isoformat()
            if r["splitFactor"] != 1:
                hints.add((d,"split"))
            if r["divCash"] != 0:
                hints.add((d,"dividend"))
    require(all(d in I for d,_ in hints))
    return hints


def evidence(provider, symbol, day, proof, bound):
    """Independent receipt for the exact source, symbol and session."""
    require(provider in ("iex","tiingo","massive","twelve-basic") and day in I)
    if not proof or proof.get("key") != (provider,symbol,day):
        return {"IDENTITY"}
    errors = set()
    end = min(instant(bound),LOCK)
    for field,reason in (("observed","CLOCK"),("dividend","DIVIDEND"),
                         ("split","SPLIT"),("exit","EXIT")):
        try:
            if not close_utc(day) <= instant(proof.get(field)) < end:
                errors.add(reason)
        except (TypeError,ValueError):
            errors.add(reason)
    try:
        if not close_utc(day) <= instant(proof.get("source_at")) <= instant(proof.get("observed")):
            errors.add("SOURCE_CLOCK")
    except (TypeError, ValueError):
        errors.add("SOURCE_CLOCK")
    if proof.get("terminal") is not False:
        errors.add("UNSETTLED_EXIT")
    return errors



def tiingo_preview(policy, now, symbol, identity, day, bound, proof, payload, news=None):
    """Offline contract only. Subscription time is separate from research time."""
    require(policy["plan"] == "Individual Power" and policy["active"] is True
            and instant(policy["starts"]) <= instant(now) < instant(policy["ends"])
            and policy["destination"] == "private-personal"
            and policy["purpose"] in ("research", "backtest", "personal-signals", "training")
            and policy["model"] == "non-generative-predictive"
            and policy["raw"] == "memory-only"
            and set(policy["after_expiry"]) <= {"irreversible-parameters", "aggregate-metrics"})
    require(isinstance(identity, str) and identity.strip() and proof["identity"] == identity
            and proof["from"] <= day < proof["until"]
            and payload["feed"] == "tiingo" and payload["identity"] == identity
            and instant(bound) <= LOCK and not evidence("tiingo", symbol, day, proof, bound))
    require(daily("tiingo", symbol, payload) == {day})
    out = {"feed": "tiingo", "sessions": 1,
           "event_hints": len(event_dates("tiingo", symbol, payload["response"]))}
    if news is not None:
        # Normalized projection only. Never accept article text or arbitrary event labels.
        require(set(news) == {"source", "symbol", "published", "observed", "event"}
                and news["source"] == "tiingo" and news["symbol"] == symbol
                and news["event"] in ("earnings", "dividend", "split", "merger", "exit")
                and instant(news["published"]) <= instant(news["observed"]) < instant(bound))
        out["news"] = dict(news)
    return out



def basic_budget(companies, rounds=1, extra=0):
    """One time_series credit per symbol per round, including SPY."""
    require(all(type(n) is int for n in (companies, rounds, extra))
            and companies > 0 and rounds > 0 and extra >= 0)
    credits = (companies + 1) * rounds + extra
    require(credits <= 800)
    return credits, (credits + 7) // 8, 800 - credits


def basic_preview(symbol, day, bound, proof, policy, response):
    """Synthetic time_series date coverage only. Never substitute for IEX."""
    from datetime import date, timedelta
    require(policy["plan"] == "Basic" and policy.get("purpose") == "coverage-only"
            and all(policy[k] is True for k in
            ("private_storage", "private_cloud", "retention", "research_rights",
             "events_verified", "delists_verified")))
    require(day in I and instant(bound) <= LOCK
            and not evidence("twelve-basic", symbol, day, proof, bound))
    midnight = datetime.combine(date.fromisoformat(day) + timedelta(days=1),
                                datetime.min.time(), NY)
    require(midnight < instant(proof["source_at"]) <= instant(proof["observed"])
            < instant(bound))
    meta = response["meta"]
    require(response["status"] == "ok" and meta["symbol"] == symbol
            and meta["interval"] == "1day" and meta["mic_code"] == proof["mic"]
            and proof["mic"] in ("XNYS", "XNAS", "ARCX")
            and proof["identity"] and proof["from"] <= day < proof["until"]
            and proof["adjust"] == "none" and proof["identity_verified"] is True
            and len(response["values"]) == 1 and response["values"][0]["datetime"] == day)
    return {"feed": "twelve-basic", "date_masks": 1, "training": False}
