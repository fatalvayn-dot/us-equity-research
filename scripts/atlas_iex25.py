"""ATLAS 25's isolated IEX compatibility rehearsal; no live entry or I/O.

The caller can inject synthetic data only. A later real runner must bind the
documented IEX scope to the actual account before constructing transport and
verify identities, corporate events, an independent session calendar and private
checkpoint storage. Never adopt or settle an existing SIP cohort here.
"""
from datetime import date, timedelta
from math import isfinite

from equity_research.forward_closing import digest, utc
from scripts import atlas_pilot as pilot
from scripts.atlas_acceptance import accept, history, schedule
from scripts.atlas_context import annotate, capabilities, market
from scripts.atlas_model import trading
from scripts.atlas_outcomes import reconcile, scorecard
from scripts.atlas_sector import coverage, waiting
from scripts.rotating_preliminary_v3 import valuation_operand

SOURCE = "alpaca_iex_daily"
VERSION = "atlas-25-iex-synthetic-v1"
BASES = ("all", "raw", "split")
PILOT = pilot.PILOT


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def iex_operand(sec, response, cik, symbol, session, raw, split, reference, *, source):
    """Bind the existing share proof to a previously verified raw IEX close.

    The legacy helper verifies SEC share class and split consistency against
    exactly these series, but embeds a SIP label unconditionally. Its label is
    not reused. Unproven source, mismatched raw close or SEC source fails closed.
    """
    require(source == SOURCE, "IEX_VALUATION_FEED")
    proof, error = valuation_operand(sec, response, cik, symbol, session, raw, split, reference)
    if not proof or error:
        return None, error or "valuation_unverified"
    try:
        close = raw[session.isoformat()][0]
        shares = proof["disclosed_shares"]
        if (proof["price"]["value"] == close and shares["source"] == "sec_edgar"
                and close.is_finite() and close > 0 and type(shares["value"]) is int
                and shares["value"] > 0):
            return {"price":{"value":close, "source":SOURCE}, "disclosed_shares":dict(shares)}, None
    except (AttributeError, IndexError, KeyError, TypeError, ArithmeticError):
        pass
    return None, "valuation_source_mismatch"


def rehearse(members, days, receipt, load_fixture, *, at, prior=None):
    """Run the 25-company baseline with fixture data in memory only."""
    moment = utc(at)
    session = receipt["session"]
    cutoff, start, _ = schedule(session)
    require(set(receipt) == {"mode", "feed", "session", "firstSeen", "lastSeen",
                             "calendarDigest", "membersDigest"}
            and receipt["mode"] == "synthetic" and receipt["feed"] == SOURCE
            and cutoff + timedelta(minutes=16) <= utc(receipt["firstSeen"])
            <= utc(receipt["lastSeen"]) <= moment < schedule(start)[0], "IEX_RECEIPT")
    require(set(members) == set(PILOT) and len(set(members.values())) == 25
            and all(isinstance(cik,str) and len(cik)==10 and cik.isascii() and cik.isdecimal()
                    for cik in members.values())
            and digest(members) == receipt["membersDigest"], "IEX_IDENTITIES")
    require(len(days) == 316 and list(days) == sorted(set(days)) and days[-1] == session
            and all(date.fromisoformat(d).isoformat() == d for d in days)
            and digest(days) == receipt["calendarDigest"], "IEX_CALENDAR")

    inputs = {"scores":"unavailable", "forward":digest(receipt)}
    state = list(prior or [])
    cycle = []
    for event in state:
        if event["kind"] == "day":
            require(event["version"] == VERSION and event["inputs"]["scores"] == "unavailable",
                    "IEX_FOREIGN_COHORT")
            cycle.append(event)
    seen, gaps = history(state, PILOT)
    require(cycle == seen and not gaps, "IEX_LEDGER")
    if cycle and cycle[-1]["id"] == session:
        require(cycle[-1]["inputs"] == inputs, "IEX_CHANGED_SESSION")
        return None, state
    if cycle:
        require(trading(cycle[-1]["id"], 1)[0] == session, "IEX_NEXT_SESSION")

    data = load_fixture(tuple([*PILOT,"SPY"]), session, SOURCE)
    symbols = {*PILOT, "SPY"}
    require(set(data) == set(BASES), "IEX_BASES")
    for basis in BASES:
        require(set(data[basis]) == symbols, "IEX_CENSUS")
        for series in data[basis].values():
            require(set(series) == set(days) and all(type(x) in (int,float) and isfinite(x) and x > 0
                                                    for x in series.values()), "IEX_COVERAGE")
    bars = data["all"]
    pilot.settle(state, bars, session)
    _, _, results = reconcile(state, session)
    # Shared SIP-derived tape/ranks are not inputs, and no raw prices leave RAM.
    rows = [pilot.analyze(s,members[s],None,{},bars,session,None,results,None) for s in PILOT]
    availability = annotate(rows,session,None)
    for row in rows:
        row["thesis"] = pilot.thesis(row)
        row["sectorView"] = waiting(row["sector"],"IEX pay temeli ve SEC değerleme kanıtı bekleniyor")
        row["card"] = pilot.company_card(row, session)
    pilot.freeze(state, rows, session, moment, inputs, version=VERSION)
    pending, overdue, results = reconcile(state, session)
    report = dict(markets=capabilities(), market=market("US","USD",session), version=VERSION,
                  sectorCoverage=coverage(rows), availability=availability, at=moment.isoformat(),
                  session=session, inputs=inputs, rows=rows, books=pilot.book_report(state,session),
                  results=results[-250:], total=len(results), pending=pending, failures=0, query=None,
                  overdue=overdue, scorecard=scorecard(results), chain=state[-1]["hash"], gaps=[])
    require(accept(report,state,PILOT,session) == 100, "IEX_ACCEPTANCE")
    return report, state

