"""Read-only US daily IEX transport. Never write payloads, close values or headers."""
from datetime import date, datetime, time, timedelta
import re

from equity_research.forward_closing import NY, utc
from scripts.atlas_scale import LOCK, SECONDS, require, schedule, verify_series
from scripts.forward_alpaca import validate_page

# NYSE / Nasdaq US equities. Reviewed range only, independent of SPY and the feed.
CLOSED = frozenset("""2025-11-27 2025-12-25 2026-01-01 2026-01-19 2026-02-16
2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25
2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18""".split())
SHORT = {"2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24"}
CALENDAR = "NYSE-NASDAQ-2025-09-02..2027-06-30.v1"
TYPES = {"split", "dividend", "spin-off", "rename", "merger", "delisting"}
BASIS = ("all", "raw", "split")


def closing(day):
    require("2025-09-02" <= day <= "2027-06-30", "CALENDAR_RANGE")
    d = date.fromisoformat(day)
    if d.weekday() >= 5 or day in CLOSED:
        return None
    return utc(datetime.combine(d, time(13 if day in SHORT else 16), NY))


def sessions(session):
    require(closing(session) is not None and closing(session) == schedule(session)[0], "CALENDAR")
    d = date.fromisoformat(session)
    days = []
    while len(days) < 316:
        if closing(str(d)):
            days.append(str(d))
        d -= timedelta(days=1)
    return days[::-1]


def check_evidence(proof, identities, days, moment, mode):
    """An external observer must verify rights, corporate actions and calendar exceptions."""
    session = days[-1]
    require(proof["mode"] == mode and proof["lock"] == LOCK and proof["session"] == session
            and proof["calendar"] == CALENDAR and proof["feed"] == "iex"
            and proof["scope"] == "paper-only/private-research/ram"
            and proof["case"] == "421733" and proof["revoked"] is False
            and utc(proof["issued"]) <= moment < utc(proof["expires"])
            and proof["calendarChecked"] is True, "SCOPE")
    require(set(proof["events"]) == set(identities), "EVENT_CENSUS")
    for symbol, cik in identities.items():
        item = proof["events"][symbol]
        require(item["cik"] == cik and item["symbol"] == symbol
                and date.fromisoformat(item["from"]) <= date.fromisoformat(days[0]) and item["through"] == session
                and item["status"] == "reconciled" and set(item["classes"]) == TYPES
                and re.fullmatch("[a-f0-9]{64}", item["evidence"])
                and item["basisVerified"] is True and type(item["unresolved"]) is int and item["unresolved"] == 0
                and item["continuity"] is True
                and closing(session) <= utc(item["known"]) <= moment, "EVENT_EVIDENCE")


def authorized_transport(headers):
    # Constructed by the trusted operator only after the release and storage gates.
    # The existing transport fixes the HTTPS host, rejects redirects and bounds bytes.
    from scripts.forward_alpaca import fetch
    require(set(headers) == {"APCA-API-KEY-ID", "APCA-API-SECRET-KEY"}
            and all(isinstance(v, str) and v for v in headers.values()), "AUTH")
    def request(query, timeout):
        require(query["feed"] == "iex" and query["timeframe"] == "1Day", "FEED")
        return fetch(query, headers, timeout)
    return request


def collect(cohort, session, proof, meter, now, pause, transport_factory, *, mode):
    days = sessions(session)
    ids = {s: row[0] for s, row in cohort.items()}
    ids["SPY"] = "0000884394"
    require(len(ids) == 101 and mode in ("synthetic", "observed"), "CENSUS")
    start = utc(now())
    cutoff = schedule(session)[0]
    deadline = schedule(schedule(session)[1])[0]
    require(cutoff + timedelta(minutes=16) <= start < deadline, "OBSERVATION_WINDOW")
    check_evidence(proof, ids, days, start, mode)
    symbols = list(ids)
    require(meter.check() < SECONDS - 1, "TIME_LIMIT")
    request = transport_factory()
    last = start
    first = None
    data = {}
    for basis in BASIS:
        staged = {}
        for offset in range(0, len(ids), 20):
            batch = symbols[offset:offset+20]
            staged.update({s: {} for s in batch})
            query = dict(symbols=",".join(batch), timeframe="1Day", feed="iex", adjustment=basis,
                         currency="USD", start=days[0], end=cutoff.isoformat(),
                         sort="asc", limit=10000, asof=session)
            seen = set()
            while True:
                if meter.calls["iex"]:
                    pause(.6)
                remaining = SECONDS - meter.check()
                before = utc(now())
                require(last <= before < min(deadline, utc(proof["expires"])) and remaining >= 1,
                        "EXPIRED")
                payload = meter.call("iex", request, dict(query), min(remaining, 15))
                last = utc(now())
                first = first or last
                require(before <= last < min(deadline, utc(proof["expires"])), "LATE_PAGE")
                require(isinstance(payload, dict) and payload.get("feed", "iex") == "iex"
                        and "next_page_token" in payload, "PAGE_SOURCE")
                try:
                    page, token = validate_page(payload, batch, staged, seen,
                                                date.fromisoformat(days[0]), date.fromisoformat(session))
                except (ValueError, TypeError, OverflowError):
                    raise ValueError("PAGE_INVALID") from None
                size = sum(map(len, page.values()))
                require(0 < size <= query["limit"], "PAGE_SIZE")
                for symbol, bars in page.items():
                    staged[symbol].update(bars)
                if token is None:
                    break
                seen.add(token)
                query["page_token"] = token
        verify_series(staged, symbols, days, session)
        data[basis] = staged
    return data, first, last
