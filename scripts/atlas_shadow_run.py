"""Opt-in 100-company observation. No primary pilot path, scheduler or credential lookup."""
import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from types import SimpleNamespace
from zipfile import ZipFile

from equity_research.forward_closing import digest, utc
from scripts import atlas_scale as scale, atlas_sector, atlas_core_iex
from functools import partial
from scripts.atlas_scale import LOCK, NAMES, require, schedule
from scripts.atlas_shadow_iex import authorized_transport, collect

VERSION = "atlas-100-iex-shadow"
EMPTY = "0"*64


def key(mode):
    return f"atlas-100-iex/{mode}/{LOCK}"


def restore(store, mode, expected, path, cohort, session):
    """Never infer genesis from an unavailable store. Observer supplies the last digest."""
    raw = store.read(key(mode))
    if expected == EMPTY:
        require(raw is None, "GENESIS_CONFLICT")
        return [], False
    require(isinstance(raw, bytes) and sha256(raw).hexdigest() == expected, "ARCHIVE_MISSING")
    path.mkdir()
    with ZipFile(BytesIO(raw)) as archive:
        require(sorted(archive.namelist()) == sorted(NAMES)
                and sum(i.file_size for i in archive.infolist()) < 32_000_000, "ARCHIVE_FORMAT")
        for name in NAMES:
            (path / name).write_bytes(archive.read(name))
    previous = scale.loads((path / "atlas.json").read_bytes())["session"]
    _, state = scale.read_bundle(path, cohort, previous, VERSION if mode == "observed" else "synthetic")
    require(session in (previous, schedule(previous)[1]), "SESSION_ORDER")
    return state, previous == session


def persist(store, mode, expected, path, cohort, session):
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name in NAMES:
            archive.writestr(name, (path / name).read_bytes())
    raw = buf.getvalue()
    require(len(raw) < 32_000_000, "ARCHIVE_SIZE")
    fingerprint = sha256(raw).hexdigest()
    require(store.compare_and_set(key(mode), expected, raw) is True, "ARCHIVE_CONFLICT")
    _, same = restore(store, mode, fingerprint, path.parent/"reopened", cohort, session)
    require(same, "READBACK")
    return fingerprint


def build(root, cohort, session, prior, data, context, meter, now, pause, mode):
    # An isolated module instance keeps the production PILOT, clock and clients unchanged.
    spec = spec_from_file_location("atlas_private_worker", scale.pilot.__file__)
    worker = module_from_spec(spec)
    spec.loader.exec_module(worker)
    worker.PILOT = {s: r[1] for s, r in cohort.items()}
    worker.VERSION = VERSION if mode == "observed" else "synthetic"
    worker.datetime = SimpleNamespace(now=lambda tz: now())
    flags = {"SEC_USER_AGENT": "injected", "ALPACA_API_KEY_ID": "injected"}
    worker.os = SimpleNamespace(getenv=flags.get, environ=flags)
    members = {s: r[0] for s, r in cohort.items()}
    scores = context.scores
    require(set(scores) == set(members.values()) and all(
        score["session"] <= session for score in scores.values()), "SCORE_CENSUS")
    worker.sources = lambda *_: (members, scores, {}, {"forward": LOCK, "scores": digest(scores)})

    def bars(symbols, day, **_):
        require(day == session and symbols == [*cohort, "SPY"], "TARGET")
        return data["all"], {}, {}, 0

    def measured(kind, fn, *args):
        pause(.26)
        require(utc(now()) < utc(context.proof["expires"]), "EXPIRED")
        return meter.call(kind, fn, *args)

    def basis(symbols, day, adjustment):
        require(day == session and adjustment in ("raw", "split"), "BASIS")
        return {s: {d: (Decimal(str(v)),) for d, v in data[adjustment][s].items()} for s in symbols}

    # Reuse each submission response in RAM rather than spending a third
    # valuation request per issuer. Do not reuse HTML from another accession.
    submissions = {}

    def document(url, accept):
        response = context.document(url, accept)
        if url.startswith("https://data.sec.gov/submissions/") and accept == "application/json":
            submissions[url] = response
        return response

    def fact(url, accept="application/json"):
        if url in submissions and accept == "application/json":
            return submissions.pop(url), None
        return measured("facts", context.facts, url, accept)

    def enrich(rows, day):
        sec = SimpleNamespace(get=fact)
        atlas_sector.enrich(rows, day, read_market=basis, sec=sec,
                            operand=partial(atlas_core_iex.iex_operand, source=atlas_core_iex.SOURCE))

    worker.collect_bars = bars
    worker.SecReader = lambda _, at: scale.MeteredReader(at, measured, document)
    worker.enrich = enrich
    stage = root/"staged"
    with redirect_stdout(StringIO()):
        counts = worker.run(root, stage, live=True, prior=root/"prior"/"state.json" if prior else None)
    meter.check()
    report, state = scale.read_bundle(stage, cohort, session, worker.VERSION)
    require(state[:len(prior)] == prior and counts["accepted"] == 400
            and counts["sourced"] == 100 and counts["filings"] == 100, "COVERAGE")
    return stage, report


def _session(session, context, store, expected, factory, mode, core_digest, now, timer, pause):
    cohort = scale.manifest()
    meter = scale.Budget(timer)
    started = utc(now())
    with TemporaryDirectory() as directory:
        root = Path(directory)
        prior, noop = restore(store, mode, expected, root/"prior", cohort, session)
        if noop:
            return dict(noop=True, archive=expected, session=session, mode=mode)
        require(scale.sec_matches(cohort, context.directory) == {"MATCH": 100}
                and context.proof["directoryDigest"] == digest(context.directory)
                and schedule(session)[0] <= utc(context.proof["identityKnown"]) <= started
                and set(context.scores) == {c for c, _, _ in cohort.values()}
                and all(s["session"] <= session for s in context.scores.values())
                and context.proof["mode"] == mode
                and utc(context.proof["scoresKnown"]) <= started
                and context.proof["scoresDigest"] == digest(context.scores), "INPUTS")
        data, first, last = collect(cohort, session, context.proof, meter, now, pause, factory, mode=mode)
        stage, report = build(root, cohort, session, prior, data, context, meter, now, pause, mode)
        del data
        require(started <= first <= last <= utc(report["at"]) <= utc(now()) < utc(context.proof["expires"]), "FREEZE")
        receipt = dict(mode=mode, session=session, chain=report["chain"], lock=LOCK, feed="iex",
                       coreDigest=core_digest, access="verified" if mode == "observed" else "fixture",
                       identity={"MATCH": 100}, observedSymbols=101, minHistory=316, benchmark="SPY",
                       actionsVerified=100, failures=0, missingSessions=0, duplicates=0,
                       budgetStops=0, forbidden=scale.lab.labels(report), calls=dict(meter.calls),
                       secPeakPerSecond=meter.peak, seconds=meter.check(), started=started.isoformat(),
                       firstSeen=first.isoformat(), lastSeen=last.isoformat(), records=400, pending=report["pending"])
        if mode == "observed":
            scale.capacity(stage, session, receipt)
        meter.check()
        require(utc(now()) < utc(context.proof["expires"]), "EXPIRED")
        receipt["archive"] = persist(store, mode, expected, stage, cohort, session)
        receipt["seconds"] = meter.check()
        return receipt


def observe(session, *, enabled=False, observer=None):
    """Trusted host interface only. No CLI live option or automatic fallback to a local store."""
    require(enabled is True and observer is not None, "DISABLED")
    try:
        records = observer.iex_core_pair()
        core = {"coreDigest": atlas_core_iex.prerequisite(records, session)}
        require(utc(records[-1]["reopened"]) < datetime.now(timezone.utc), "PREDECESSOR")
        context = observer.verified_inputs(session, LOCK, core["coreDigest"])
        require(context.proof["coreDigest"] == core["coreDigest"]
                and context.proof["purpose"] == "atlas100-forward-only"
                and context.proof["historyIsolated"] is True, "SCOPE")
        store, expected = observer.private_checkpoint(key("observed"), session)
        require(store is not None and store.namespace == key("observed")
                and store.private is True and store.durable is True
                and context.proof["checkpoint"] == expected, "PRIVATE_STORAGE")
        def transport():
            return authorized_transport(observer.authorized_headers())
        return _session(session, context, store, expected, transport, "observed", core["coreDigest"],
                        lambda: datetime.now(timezone.utc), monotonic, sleep)
    except Exception:
        # The host must never log HTTP exceptions, headers or opaque provider errors.
        raise ValueError("SHADOW_REJECTED") from None


def main(argv=None):
    cli = argparse.ArgumentParser()
    cli.add_argument("--rehearse", action="store_true", required=True)
    cli.parse_args(argv)
    from scripts.atlas_shadow_fixture import demo
    print(json.dumps(demo()))


if __name__ == "__main__":
    main()
