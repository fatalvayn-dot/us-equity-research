"""Offline cost planning and synthetic point-in-time receipts. No transport."""
from datetime import timedelta

from .boundary import LOCK, close_utc, instant
from .daily import D, I
from .sec12 import Version, select
from .vendors import require

FEED = "gmh-free-stocks-us"
MONTH = 250_000
N = 25 + 1
KINDS = ("1d", "auction-close")


def page_cost(rows, kind):
    """Never-purchased account. Reserve the action floor for official marks too."""
    require(type(rows) is int and rows >= 0 and kind in (*KINDS, "actions"))
    if not rows and kind == "actions":
        return 0
    return max(100 if kind == "1d" else 1000, ((rows + 99) // 100) * 100)


def plan(sessions, remaining, *, official=False, refreshes=0):
    """One bounded page per name per lane. A further cursor needs a new plan."""
    require(type(sessions) is int and 0 < sessions <= 2500
            and type(remaining) is int and 0 <= remaining <= MONTH
            and type(refreshes) is int and refreshes >= 0 and type(official) is bool)
    bars = N * (page_cost(sessions, "1d") + refreshes * page_cost(1, "1d"))
    actions = N * (1 + refreshes) * page_cost(1000, "actions")
    marks = N * (page_cost(sessions, "auction-close")
                 + refreshes * page_cost(1, "auction-close")) if official else 0
    total = bars + actions + marks
    return dict(daily=bars, events=actions, official_reserve=marks, total=total,
                within_budget=total <= remaining, balance_after_plan=remaining-total,
                pages=N*(2+int(official))*(1+refreshes))


def check_account(account, cost):
    require(account["login"] in ("google", "github") and account["free_only"] is True
            and account["paid_bars"] == 0 and account["min_interval"] == "1h"
            and account["private_binding"] is True and account["account_verified"] is True
            and account["terms_verified"] is True and account["purpose"] == "private-research"
            and type(cost) is int and 0 < cost <= account["free_remaining"] <= MONTH)


def can_request(kind, remaining_units, in_flight, status):
    """Use actual response limits. Do not guess a signed-in requests/minute rate."""
    require(kind in (*KINDS, "actions"))
    return (status == 200 and 0 <= in_flight < 2
            and remaining_units >= (1 if kind == "1d" else 3))


def check_session(kind, key, record, cutoff, sec):
    """Require independent metadata receipts, never infer first availability from a schedule."""
    symbol, identity, day = key
    cut = instant(cutoff)
    require(day in I and symbol and identity and kind in KINDS and cut <= LOCK
            and record["key"] == key and record["source"] == FEED
            and record["endpoint"] == kind and record["adjust"] == "none"
            and record["cursor"] is None and record["rows"] == 1)
    close = close_utc(day)
    pub = instant(record["published"])
    seen = instant(record["observed"])
    require(close < pub <= seen < cut and pub.date() > close.date())
    if kind == "auction-close":
        require(record["condition"] in ("closing_print", "official_close")
                and close <= instant(record["printed_at"]) < close + timedelta(minutes=15)
                and instant(record["daily_published"]) < pub
                and instant(record["daily_published"]) > close
                and record["listing_venue"] == record["venue"] and record["venue"])
    else:
        require("condition" not in record and "printed_at" not in record)
    require(record["gap_fill"] is False and record["as_published"] is True
            and record["exit_unresolved"] is False)
    for name in ("identity", "actions", "corrections"):
        proof = record[name]
        require(proof["key"] == key and proof["verified"] is True and proof["ref"]
                and close <= instant(proof["available"]) <= instant(proof["observed"]) < cut)
    if symbol != "SPY":
        concept, versions, registry, expected = sec
        require(concept[0] == identity and expected
                and select(concept, cut, versions, registry) == expected)
    return kind


def sample(index):
    """A fictitious March session and one concept, not the ATLAS live universe."""
    symbol = "SPY" if index == 25 else f"SIM{index:02}"
    issuer = f"example-{index}"
    day = "2023-03-13"
    key = (symbol, issuer, day)
    close = close_utc(day)
    pub = close + timedelta(hours=16)
    observed = pub + timedelta(minutes=2)
    cut = observed + timedelta(minutes=10)
    evidence = {k: dict(key=key, verified=True, ref="fixture-"+k,
                        available=pub, observed=observed)
                for k in ("identity", "actions", "corrections")}
    daily = dict(key=key, source=FEED, endpoint="1d", adjust="none", cursor=None,
                 rows=1, published=pub, observed=observed, gap_fill=False,
                 as_published=True, exit_unresolved=False, **evidence)
    official = dict(daily, endpoint="auction-close", condition="closing_print",
                    printed_at=close+timedelta(minutes=1), venue="XNAS", listing_venue="XNAS",
                    daily_published=pub, published=pub+timedelta(minutes=1))
    concept = (issuer, "2022Q4", "Assets", "USD", "instant")
    original = Version(concept, "v1", "", close-timedelta(days=3))
    revision = Version(concept, "v2", "v1", cut+timedelta(hours=2))
    registry = {"v1": (original, close, close, "fixture-original"),
                "v2": (revision, revision.accepted, revision.accepted, "fixture-amended")}
    return key, daily, official, cut, (concept, [original, revision], registry, "v1")


def rehearse():
    budget = plan(len(D), MONTH, official=True)
    check_account(dict(login="google", free_only=True, paid_bars=0, min_interval="1h",
                       private_binding=True, account_verified=True, terms_verified=True,
                       purpose="private-research", free_remaining=MONTH), budget["total"])
    pairs = set()
    for i in range(N):
        key, daily, official, cut, sec = sample(i)
        for kind, row in zip(KINDS, (daily, official)):
            pairs.add((key, check_session(kind, key, row, cut, sec)))
    require(len(pairs) == 2*N)
    return dict(mode="offline-fixture", instruments=N, checked=len(pairs),
                calendar_sessions=len(D), daily_actions=plan(len(D), MONTH),
                with_marks=budget, with_20_full_refreshes=plan(len(D), MONTH, refreshes=20),
                real_coverage=False, client_enabled=False, training=False)
