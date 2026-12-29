"""Network-free, volatile test harness only. No provider or private archive credentials."""
from datetime import datetime, timedelta
from unittest.mock import patch

from equity_research.forward_closing import NY, digest
from scripts import atlas_scale as scale
from scripts import atlas_shadow_iex as iex
from scripts import atlas_shadow_run as runner


class Memory:
    def __init__(self):
        self.payload = None
        self.writes = 0

    def read(self, name):
        assert name == runner.key("synthetic")
        return self.payload

    def compare_and_set(self, name, expected, raw):
        current = self.read(name)
        if (runner.EMPTY if current is None else runner.sha256(current).hexdigest()) != expected:
            return False
        self.payload = raw
        self.writes += 1
        return True


class Sample:
    def __init__(self, session):
        self.session = session
        self.days = iex.sessions(session)
        self.ticks = 0.
        self.calls = 0
        self.start = iex.closing(session) + timedelta(hours=2)
        self.stamps = [datetime.fromisoformat(d).replace(tzinfo=NY).isoformat() for d in self.days]
        cohort = scale.manifest()
        ids = {s: v[0] for s, v in cohort.items()}
        self.directory = dict(fields=["cik", "name", "ticker", "exchange"],
                              data=[[int(c), "", s, x] for s, (c, _, x) in cohort.items()])
        self.scores = {c: dict(session=session, score=65, coverage_pct=80, confidence="Orta",
                               ranking_eligible=True, run_id=i+1, reasons=[])
                       for i, c in enumerate(ids.values())}
        ids["SPY"] = "0000884394"
        events = {s: {"symbol": s, "cik": c, "from": self.days[0], "through": session,
                      "classes": sorted(iex.TYPES), "basisVerified": True, "continuity": True,
                      "evidence": digest([s, c, session]), "known": self.start.isoformat(),
                      "unresolved": 0, "status": "reconciled"} for s, c in ids.items()}
        self.proof = dict(mode="synthetic", lock=scale.LOCK, session=session, calendar=iex.CALENDAR,
                          calendarChecked=True, identityKnown=self.start.isoformat(),
                          directoryDigest=digest(self.directory), scoresKnown=self.start.isoformat(),
                          scoresDigest=digest(self.scores), feed="iex", case="421733", revoked=False,
                          issued=self.start.isoformat(), expires=(self.start+timedelta(hours=1)).isoformat(),
                          scope="paper-only/private-research/ram", events=events)

    def now(self):
        return self.start + timedelta(seconds=self.ticks)

    def sleep(self, seconds):
        self.ticks += seconds

    def page(self, query, timeout):
        self.calls += 1
        assert query["feed"] == "iex" and query["asof"] == self.session
        assert query["adjustment"] in iex.BASIS and query["limit"] == 10000
        assert 0 < timeout <= 15 and query["start"] == self.days[0]
        second = query.get("page_token") == "fixture-page-2"
        span = range(150, len(self.days)) if second else range(150)
        return dict(bars={s: [dict(t=self.stamps[i], c=1+.001*i, ignored="do-not-save")
                              for i in span] for s in query["symbols"].split(",")},
                    next_page_token=None if second else "fixture-page-2")

    document = staticmethod(scale.lab.documents)

    @staticmethod
    def facts(*args):
        return None, "no_value_proof"

    def run(self, store, expected, request=None):
        with patch("socket.socket.connect", side_effect=AssertionError("OFFLINE")):
            return runner._session(self.session, self, store, expected, lambda: request or self.page,
                                   "synthetic", runner.EMPTY, self.now, lambda: self.ticks, self.sleep)


def demo():
    store = Memory()
    first = Sample("2026-12-28").run(store, runner.EMPTY)
    old = store.payload
    repeat = Sample("2026-12-28")
    noop = repeat.run(store, first["archive"])
    scale.require(noop["noop"] and old == store.payload and not repeat.calls, "NOOP")
    second = Sample("2026-12-29").run(store, first["archive"])
    scale.require(second["pending"] == 800 and store.writes == 2, "RESTORE")
    return dict(mode="synthetic", records=[first["records"], second["records"]],
                pages=[first["calls"]["iex"], second["calls"]["iex"]],
                writes=store.writes, repeatCalls=repeat.calls, pending=second["pending"],
                forbidden=first["forbidden"]+second["forbidden"], live=False, durable=False)
