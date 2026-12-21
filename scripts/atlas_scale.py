"""ATLAS 100 preflight. Isolated, offline only. Does not select a production universe."""
import argparse
from collections import Counter, deque
from contextlib import redirect_stdout
from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO, StringIO
import json
from math import isfinite, sin
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from equity_research.forward_closing import close_for, digest, utc
from scripts import atlas_lab as lab, atlas_pilot as pilot
from scripts.atlas_acceptance import history, schedule
from scripts.atlas_bundle import NAMES, inspect_bundle
from scripts.atlas_cards import CardReader
from scripts.atlas_verify import audit
from scripts.score_ledger import loads

LOCK = "b8bf843ddbe0525a8fdb94fcbe71a8e48a4d0143e3e8e856bb2abaacc1fb53da"
ROSTER = Path("data/expansion/us-200-research-roster-2026-12-04.json")
CORE = dict(pilot.PILOT)
BASE = "ef013119abad60d8754d8a9d728f857b5c11ec74"
DAY = "2026-12-21"
LIMITS = {"iex": 40, "documents": 200, "facts": 200}
SECONDS = 1080  # reserve six minutes of the 24-minute pilot envelope
require = lab.require


def manifest():
    raw = Path(__file__).with_name("atlas100.json").read_bytes()
    require(sha256(raw).hexdigest() == LOCK, "MANIFEST_CHANGED")
    obj = loads(raw)
    roster = ROSTER.read_bytes()
    require(sha256(roster).hexdigest() == obj["roster_sha256"], "ROSTER_CHANGED")
    source = {r["symbol"]: r for r in loads(roster)["research"]}
    members = pilot.frozen_members(utc(obj["sec"]["observed"]))
    rows = obj["rows"]
    require(len(rows) == obj["sec"]["matches"] == 100
            and len({r[0] for r in rows}) == len({r[1] for r in rows}) == 100
            and [(s, k) for s, _, k, _ in rows[:25]] == list(CORE.items()), "CORE_OR_ID")
    result = {}
    for s, c, group, exchange in rows:
        require(members.get(c) == s and group in pilot.GROUPS, "MEMBER_CONFLICT")
        if s == "NKE":
            require(exchange is None, "ROSTER_CONFLICT")
            exchange = obj["sec"]["nke_exchange"]
        else:
            row = source.get(s, {})
            require((row.get("issuer_id"), row.get("exchange")) == (c, exchange), "ROSTER_CONFLICT")
        require(exchange in {"NYSE", "Nasdaq"}, "EXCHANGE_UNKNOWN")
        result[s] = (c, group, exchange)
    return result


def sec_matches(cohort, directory):
    """Revalidate a supplied in-memory SEC directory before a future shadow scan."""
    require(directory["fields"] == ["cik", "name", "ticker", "exchange"], "SEC_SCHEMA")
    pairs = {s: [] for s in cohort}
    for cik, _, ticker, exchange in directory["data"]:
        if ticker in pairs:
            pairs[ticker].append((str(cik).zfill(10), exchange))
    reasons = Counter()
    for s, (c, _, x) in cohort.items():
        found = pairs[s]
        if len(found) != 1:
            reasons["DUPLICATE" if found else "MISSING"] += 1
        elif found[0][0] != c:
            reasons["CIK"] += 1
        elif found[0][1] != x:
            reasons["EXCHANGE"] += 1
        else:
            reasons["MATCH"] += 1
    return dict(reasons)


class Budget:
    """One aggregate monotonic budget per shadow session, including failed attempts."""
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.start = clock()
        self.calls = Counter()
        self.peak = 0
        self.recent = deque()
        self.failure = None

    def check(self):
        elapsed = self.clock() - self.start
        if not isfinite(elapsed) or not 0 <= elapsed < SECONDS:
            self.failure = "TIME_LIMIT"
        require(not self.failure, self.failure)
        return elapsed

    def call(self, kind, fn, *args):
        elapsed = self.check()
        if kind not in LIMITS or self.calls[kind] >= LIMITS[kind]:
            self.failure = "REQUEST_LIMIT"
        if kind != "iex":
            while self.recent and elapsed - self.recent[0] >= 1:
                self.recent.popleft()
            if len(self.recent) >= 4:
                self.failure = "SEC_RATE"
            self.recent.append(elapsed)
            self.peak = max(self.peak, len(self.recent))
        self.check()
        self.calls[kind] += 1
        try:
            result = fn(*args)
        except Exception:
            self.failure = "SOURCE_FAILURE"
            raise ValueError(self.failure) from None
        self.check()
        return result


class MeteredReader(CardReader):
    """Reuse SEC review logic with an injected, bounded document transport only."""
    def __init__(self, moment, measure, read):
        super().__init__(None, moment)
        self.measure = measure
        self.read_document = read

    def get(self, url, accept):
        response = self.measure("documents", self.read_document, url, accept)
        if accept == "text/html":
            self.document = (url, response.body)
        return response


def verify_series(items, symbols, expected, session):
    """Require an independent session grid, including days missing across the feed."""
    require(len(expected) >= 316 and list(expected) == sorted(set(expected))
            and expected[-1] == session and close_for(date.fromisoformat(session)), "SESSION_GRID")
    require(len(symbols) == len(set(symbols)) and "SPY" in symbols
            and set(items) == set(symbols), "SYMBOL_GAP")
    grid = set(expected)
    for series in items.values():
        require(set(series) == grid and all(type(v) in (int, float) and isfinite(v) and v > 0
                                           for v in series.values()), "SERIES_GAP")


def read_bundle(out, cohort, session, mode):
    require(not out.is_symlink() and all((out / n).is_file() and not (out / n).is_symlink()
                                        for n in NAMES), "INCOMPLETE")
    require(inspect_bundle(out, cohort, session) == 400, "PAIR_GAP")
    report = loads((out / "atlas.json").read_bytes())
    state = loads((out / "state.json").read_bytes())
    days, gaps = history(state, cohort)
    require(not gaps and not report["failures"] and not lab.labels([report, state])
            and all(d["version"] == mode and d["inputs"]["forward"] == LOCK for d in days)
            and pilot.render(report) == (out / "Atlas.html").read_text(encoding="utf-8"),
            "INVALID_CHAIN")
    require(all((row["cik"], row["sector"]) == cohort[row["symbol"]][:2]
                for row in report["rows"]), "ROW_ID")
    return report, state


def already_done(out, cohort, session):
    schedule(session)
    if not out.exists():
        return False
    require(not out.is_symlink() and (out / "atlas.json").is_file()
            and not (out / "atlas.json").is_symlink(), "INCOMPLETE")
    previous = loads((out / "atlas.json").read_bytes())["session"]
    read_bundle(out, cohort, previous, "synthetic")
    require(session == previous or session == schedule(previous)[1], "SESSION_ORDER")
    return session == previous


# Only a reviewed change can pin another exact natural run. Never take a date override
# or the current branch tip from the candidate, CLI or environment.
# Key: (full head SHA, UTC launch date, run ID, artifact ID, "sha256:...").
# Value: (actual completed session, exact previously reviewed missing sessions).
REVIEWED_REPLACEMENTS = {}


def reviewed_slot(run, artifact):
    import re
    require(run["event"] == "schedule" and run["status"] == "completed"
            and run["conclusion"] == "success" and run["head_branch"] == "main"
            and run["workflow_id"] == 458189619
            and run["repository"]["full_name"] == "fatalvayn-dot/us-equity-research"
            and run["head_repository"]["full_name"] == run["repository"]["full_name"]
            and run["repository"]["id"] == run["head_repository"]["id"] == 1442650965
            and run["run_attempt"] == 1 and type(run["id"]) is int and run["id"] > 0
            and re.fullmatch("[a-f0-9]{40}", run["head_sha"]), "NATURAL_25_REQUIRED")
    started = utc(run["created_at"])
    launch = started.date().isoformat()
    target = pilot.completed_session(started)[0].isoformat()
    if launch == "2026-12-22":
        require(run["head_sha"] == BASE and target == DAY, "NATURAL_25_REQUIRED")
        return DAY, ()
    key = (run["head_sha"], launch, run["id"], artifact["id"], artifact["digest"])
    require(launch > "2026-12-22" and key in REVIEWED_REPLACEMENTS, "UNREVIEWED_SLOT")
    session, gaps = REVIEWED_REPLACEMENTS[key]
    require(target == session and session >= DAY and type(gaps) is tuple
            and all(DAY <= g < session for g in gaps), "SLOT_CONFLICT")
    return session, gaps


def natural_core(package, run, artifact):
    """Read-only check against independently fetched Actions metadata and original zip."""
    from zipfile import ZipFile
    target, reviewed_gaps = reviewed_slot(run, artifact)
    require(package.stat().st_size < 32_000_000, "ARCHIVE_SIZE")
    original = package.read_bytes()
    require(artifact["name"] == "atlas-us" and artifact["expired"] is False
            and artifact["workflow_run"]["id"] == run["id"]
            and artifact["workflow_run"]["head_sha"] == run["head_sha"]
            and artifact["workflow_run"]["head_branch"] == "main"
            and artifact["workflow_run"]["repository_id"] == artifact["workflow_run"]["head_repository_id"]
            == run["repository"]["id"]
            and type(artifact["id"]) is int and artifact["id"] > 0
            and artifact["digest"] == "sha256:" + sha256(original).hexdigest(),
            "PACKAGE_HASH")
    with TemporaryDirectory() as tmp, ZipFile(BytesIO(original)) as archive:
        require(sorted(archive.namelist()) == sorted(NAMES)
                and sum(i.file_size for i in archive.infolist()) < 32_000_000, "ARCHIVE")
        root = Path(tmp)
        for n in NAMES:
            (root / n).write_bytes(archive.read(n))
        result = audit(root, target)
        report = loads((root / "atlas.json").read_bytes())
        state = loads((root / "state.json").read_bytes())
        cohort = manifest()
        require(result["records"] == 100 and tuple(report["gaps"]) == reviewed_gaps
                and report["version"] == "atlas-2"
                and not report["failures"] and not lab.labels([state, report])
                and all(r["cik"] == cohort[r["symbol"]][0] and r["sector"] == CORE[r["symbol"]]
                        and r["card"]["sourced"] for r in report["rows"])
                and len(state) >= 4 and state[2]["hash"] ==
                "443d7bceff64c1eb6bd57cec7b0273b83a0ab2b8ee7abfdea016f095f061b767"
                and utc(run["created_at"]) <= utc(report["at"]) <= utc(artifact["created_at"]),
                "CORE_EVIDENCE")
        return {"coreRun": run["id"], "coreDigest": artifact["digest"], "coreSha": run["head_sha"],
                "historyGaps": list(reviewed_gaps), **result}


def capacity(out, session, receipt):
    """Evaluate only a separately collected IEX observation. Never publish or switch."""
    cohort = manifest()
    require(receipt["mode"] == "observed" and receipt["feed"] == "iex"
            and receipt["access"] == "verified" and receipt["lock"] == LOCK
            and receipt["session"] == session and session > DAY
            and receipt["identity"] == {"MATCH": 100}, "IEX_EVIDENCE")
    report, state = read_bundle(out, cohort, session, "atlas-100-iex-shadow")
    numeric = ("failures", "missingSessions", "duplicates", "observedSymbols", "minHistory",
               "actionsVerified", "budgetStops", "forbidden", "secPeakPerSecond")
    require(all(type(receipt[k]) is int for k in numeric), "COUNTERS")
    require(receipt["chain"] == state[-1]["hash"] and receipt["failures"] == 0
            and receipt["missingSessions"] == 0 and receipt["duplicates"] == 0
            and receipt["observedSymbols"] == 101 and receipt["minHistory"] >= 316
            and receipt["benchmark"] == "SPY" and receipt["actionsVerified"] == 100
            and receipt["budgetStops"] == 0 and receipt["forbidden"] == 0
            and all(r["technical"] and r["card"]["sourced"] for r in report["rows"]),
            "SOURCE_COVERAGE")
    seconds = receipt["seconds"]
    counts = receipt["calls"]
    require(set(counts) == set(LIMITS) and all(type(counts[k]) is int and 0 < counts[k] <= v
            for k, v in LIMITS.items()) and type(seconds) in (int, float) and 0 < seconds < SECONDS
            and 0 < receipt["secPeakPerSecond"] <= 4
            and counts["documents"] >= 100 and counts["facts"] >= 100
            and 0 <= (utc(report["at"]) - utc(receipt["started"])).total_seconds() <= seconds + 1
            and schedule(session)[0] <= utc(receipt["started"]) <= utc(receipt["firstSeen"])
            <= utc(receipt["lastSeen"]) <= utc(report["at"]),
            "CAPACITY")
    return {"session": session, "records": 400, "chain": report["chain"]}


def review(core_zip, run, artifact, out, session, receipt):
    # Evidence inputs must be supplied by the trusted observer, not the candidate job.
    core = natural_core(core_zip, run, artifact)
    require(session > core["session"] and receipt["coreDigest"] == core["coreDigest"]
            and utc(artifact["created_at"]) < utc(receipt["started"])
            <= utc(receipt["lastSeen"]), "PREDECESSOR")
    return {"core": core, "shadow": capacity(out, session, receipt), "published": False}


def rehearsal_day(root, cohort, session, *, omit=None, missing_score=None, budget=None):
    """One isolated synthetic process. No production root, credentials or feed option."""
    require(session in {"2026-12-28", "2026-12-29"}, "FIXTURE_DATE")
    out = root / "atlas-100-synthetic"
    if already_done(out, cohort, session):
        return {"noop": True}
    members = {s: r[0] for s, r in cohort.items()}
    groups = {s: r[1] for s, r in cohort.items()}
    scores = {c: dict(session=session, score=65, coverage_pct=80, confidence="Orta",
                      ranking_eligible=True, run_id=i+1, reasons=[])
              for i, (s, c) in enumerate(members.items()) if s != missing_score}
    inputs = {"scores": digest(scores), "forward": LOCK}
    # Synthetic history only. No exchange calendar claim outside the reviewed range.
    now = schedule(session)[0] + timedelta(hours=6)
    grid = [str(d) for n in range(510, -1, -1)
            if (d := date.fromisoformat(session)-timedelta(days=n)).weekday() < 5
            and (d < date(2026, 12, 1) or close_for(d))]
    ticks = [0.]
    meter = budget or Budget(lambda: ticks[0])

    def measured(kind, fn, *args):
        ticks[0] += .26
        return meter.call(kind, fn, *args)

    def page(chunk):
        return {s: {d: 1 + j*.0002 + .012*sin(j/7 + len(s)) for j, d in enumerate(grid)}
                for s in chunk if s != omit}

    def collect(symbols, day, **kwargs):
        require(symbols == [*members, "SPY"] and day == session, "UNIVERSE")
        data = {}
        for i in range(0, len(symbols), 20):
            data.update(measured("iex", page, symbols[i:i+20]))
        verify_series(data, symbols, grid, session)
        return data, {}, {}, 0

    def fixture_reader(agent, moment):
        return MeteredReader(moment, measured, lab.documents)

    def enrich(rows, day):
        lab.profiles(rows, day, measure=measured)
        meter.check()

    with TemporaryDirectory(dir=root) as tmp, patch.dict(os.environ, clear=True,
            SEC_USER_AGENT="synthetic", ALPACA_API_KEY_ID="synthetic"), \
            patch("socket.socket.connect", side_effect=AssertionError("OFFLINE")), \
            patch.object(pilot, "datetime", wraps=datetime) as clock, \
            patch.object(pilot, "PILOT", groups), patch.object(pilot, "VERSION", "synthetic"), \
            patch.object(pilot, "SecReader", fixture_reader), patch.object(pilot, "enrich", enrich), \
            patch.object(pilot, "sources", return_value=(members, scores, {}, inputs)), \
            patch.object(pilot, "collect_bars", side_effect=collect), redirect_stdout(StringIO()):
        clock.now.return_value = now
        stage = Path(tmp) / "candidate"
        old = loads((out / "state.json").read_bytes()) if out.exists() else []
        result = pilot.run(Path(tmp), stage, live=True, prior=out / "state.json" if old else None)
        report, state = read_bundle(stage, cohort, session, "synthetic")
        require(state[:len(old)] == old and result["accepted"] == 400, "CHAIN_PREFIX")
        elapsed = meter.check()
        # Reuse atomic bundle checks and rollback, only in the private rehearsal tree.
        pilot.publish(out, report, state, pilot.render(report), groups, True)
        return dict(contracts=result["accepted"], cards=result["cards"], sourced=result["sourced"],
                    calls=dict(meter.calls), syntheticSeconds=round(elapsed, 2),
                    forbidden=lab.labels([report, state]), pending=report["pending"])


def rehearsal():
    cohort = manifest()
    started = monotonic()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        first, second = "2026-12-28", "2026-12-29"
        first_result = rehearsal_day(root, cohort, first)
        out = root / "atlas-100-synthetic"
        original = [(out / n).read_bytes() for n in NAMES]
        again = rehearsal_day(root, cohort, first)
        require(again == {"noop": True} and original == [(out / n).read_bytes() for n in NAMES],
                "REPLAY_CHANGED")
        next_result = rehearsal_day(root, cohort, second)
        require(next_result["pending"] == 800 and pilot.PILOT == CORE and len(CORE) == 25,
                "RESTORE_25")
        return dict(mode="synthetic", lock=LOCK, companies=len(cohort), first=first_result,
                    second=next_result, noop=True, core=len(CORE), live=False,
                    elapsedMs=round(1000*(monotonic()-started)))


def main(argv=None):
    cli = argparse.ArgumentParser()
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rehearse", action="store_true")
    mode.add_argument("--check-core", type=Path, metavar="ZIP")
    cli.add_argument("--run-meta", type=Path)
    cli.add_argument("--artifact-meta", type=Path)
    args = cli.parse_args(argv)
    if args.rehearse:
        print(json.dumps(rehearsal()))
        return 0
    if not args.run_meta or not args.artifact_meta:
        cli.error("GitHub koşu ve paket üstverisi gerekli.")
    from zipfile import BadZipFile
    try:
        result = natural_core(args.check_core, loads(args.run_meta.read_bytes()),
                              loads(args.artifact_meta.read_bytes()))
    except (ValueError, KeyError, OSError, BadZipFile, AttributeError, TypeError, RuntimeError,
            IndexError, ArithmeticError):
        print(json.dumps({"status": "CORE_REJECTED", "published": False}))
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
