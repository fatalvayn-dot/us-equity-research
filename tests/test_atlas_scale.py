import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import atlas_scale as scale
from scripts.atlas_bundle import NAMES
from scripts.atlas_pilot import PILOT


class AtlasScale(unittest.TestCase):
    def setUp(self):
        self.cohort = scale.manifest()
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "atlas-100-synthetic"
        self.first, self.second = "2026-12-28", "2026-12-29"

    def test_locked_census_and_directory_conflicts(self):
        self.assertEqual(list(self.cohort)[:25], list(PILOT))
        self.assertEqual(len(self.cohort), 100)
        rows = [[int(c), "", s, x] for s, (c, _, x) in self.cohort.items()]
        directory = dict(fields=["cik", "name", "ticker", "exchange"], data=rows)
        self.assertEqual(scale.sec_matches(self.cohort, directory), {"MATCH": 100})
        rows[0][0] = 0
        rows[1][3] = None
        rows.pop()
        rows.append(rows[2])
        self.assertEqual(scale.sec_matches(self.cohort, directory),
                         dict(CIK=1, EXCHANGE=1, DUPLICATE=1, MISSING=1, MATCH=96))
        with patch.object(scale, "LOCK", "0"*64), self.assertRaisesRegex(ValueError, "MANIFEST"):
            scale.manifest()

    def test_entry_point_offline_and_safe_output(self):
        before = dict(PILOT)
        with redirect_stdout(StringIO()) as output, patch("socket.socket.connect") as network:
            scale.main(["--rehearse"])
        network.assert_not_called()
        record = json.loads(output.getvalue())
        self.assertEqual((record["mode"], record["noop"], record["live"]), ("synthetic", True, False))
        for day in ("first", "second"):
            row = record[day]
            self.assertEqual((row["contracts"], row["cards"], row["sourced"], row["forbidden"]),
                             (400, 100, 100, 0))
            self.assertEqual(row["calls"], {"iex": 18, "documents": 200, "facts": 100})
        self.assertEqual(record["second"]["pending"], 800)
        self.assertEqual(scale.pilot.PILOT, before)
        self.assertEqual(scale.lab.labels(record), 0)

    def test_errors_retain_prior_and_allow_recovery(self):
        core = self.root / "atlas"
        core.mkdir()
        for n in NAMES:
            (core / n).write_text("isolated")
        for missing in ("SPY", next(iter(self.cohort))):
            with self.assertRaisesRegex(ValueError, "SYMBOL_GAP"):
                scale.rehearsal_day(self.root, self.cohort, self.first, omit=missing)
            self.assertFalse(self.out.exists())
        row = scale.rehearsal_day(self.root, self.cohort, self.first, missing_score="MSFT")
        self.assertEqual((row["cards"], row["sourced"]), (100, 99))
        original = [(self.out / n).read_bytes() for n in NAMES]
        with self.assertRaisesRegex(ValueError, "SYMBOL_GAP"):
            scale.rehearsal_day(self.root, self.cohort, self.second, omit="SPY")
        with self.assertRaisesRegex(ValueError, "SESSION_ORDER"):
            scale.already_done(self.out, self.cohort, "2026-12-30")
        with self.assertRaises(ValueError):
            scale.already_done(self.out, self.cohort, "2026-12-27")
        self.assertEqual(original, [(self.out / n).read_bytes() for n in NAMES])
        scale.rehearsal_day(self.root, self.cohort, self.second)
        with self.assertRaisesRegex(ValueError, "SESSION_ORDER"):
            scale.already_done(self.out, self.cohort, self.first)
        self.assertTrue(all((core / n).read_text() == "isolated" for n in NAMES))
        (self.out / "state.json").unlink()
        with self.assertRaisesRegex(ValueError, "INCOMPLETE"):
            scale.rehearsal_day(self.root, self.cohort, self.second)

    def test_capacity_limits_abort_before_publish(self):
        for code, name, value in (("TIME_LIMIT", "SECONDS", 60),
                                  ("REQUEST_LIMIT", "LIMITS", dict(scale.LIMITS, documents=122))):
            with patch.object(scale, name, value), self.assertRaisesRegex(ValueError, code):
                scale.rehearsal_day(self.root, self.cohort, self.first)
            self.assertFalse(self.out.exists())
            self.assertEqual(len(scale.pilot.PILOT), 25)
        meter = scale.Budget(lambda: 0)
        for _ in range(4):
            meter.call("facts", lambda: None)
        with self.assertRaisesRegex(ValueError, "SEC_RATE"):
            meter.call("documents", self.fail)
        with self.assertRaisesRegex(ValueError, "SEC_RATE"):
            meter.call("iex", self.fail)

    def test_shared_missing_day_and_duplicate_grid(self):
        days = [str(scale.date.fromisoformat(self.first) - scale.timedelta(days=i))
                for i in range(319, -1, -1)]
        data = {s: dict.fromkeys(days, 1) for s in ("SPY", "MSFT")}
        for series in data.values():
            del series[days[10]]
        with self.assertRaisesRegex(ValueError, "SERIES_GAP"):
            scale.verify_series(data, list(data), days, self.first)
        with self.assertRaisesRegex(ValueError, "SESSION_GRID"):
            scale.verify_series(data, list(data), days + [days[-1]], self.first)

    def test_no_synthetic_promotion_or_wrong_core(self):
        with self.assertRaisesRegex(ValueError, "NATURAL_25_REQUIRED"):
            scale.review(None, {"event": "push"}, {}, None, None, None)
        with self.assertRaisesRegex(ValueError, "IEX_EVIDENCE"):
            scale.capacity(None, self.first, {"mode": "observed", "feed": "sip"})
        scale.rehearsal_day(self.root, self.cohort, self.first)
        with self.assertRaisesRegex(ValueError, "INVALID_CHAIN"):
            scale.capacity(self.out, self.first, dict(mode="observed", feed="iex", access="verified",
                lock=scale.LOCK, session=self.first, identity={"MATCH": 100}))
        with self.assertRaises(ValueError):
            scale.inspect_bundle(self.out, PILOT, self.first)

    def test_core_command_rejects_empty_or_non_natural_evidence(self):
        run = self.root / "run.json"
        far = self.root / "artifact.json"
        run.write_text('{"event":"workflow_dispatch"}')
        far.write_text('{}')
        with redirect_stdout(StringIO()) as stream:
            status = scale.main(["--check-core", str(self.root/"none.zip"), "--run-meta",
                                 str(run), "--artifact-meta", str(far)])
        self.assertEqual(status, 2)
        self.assertEqual(json.loads(stream.getvalue()), dict(status="CORE_REJECTED", published=False))

    def test_completed_shadow_still_requires_observed_budget_and_same_chain(self):
        # Isolate evidence validation from the bundle audit tested above.
        report = {"at": "2026-12-28T22:01:00Z", "chain": "x",
                  "rows": [{"technical": True, "card": {"sourced": True}}] * 100}
        receipt = dict(mode="observed", feed="iex", access="verified", lock=scale.LOCK,
                       session=self.first, identity={"MATCH": 100}, actionsVerified=100,
                       chain="x", failures=0, missingSessions=0, duplicates=0, observedSymbols=101,
                       minHistory=316, benchmark="SPY", budgetStops=0, forbidden=0, seconds=60,
                       started="2026-12-28T22:00:00Z", firstSeen="2026-12-28T22:00:01Z",
                       lastSeen="2026-12-28T22:00:59Z",
                       calls=dict(iex=18, documents=200, facts=100), secPeakPerSecond=4)
        with patch.object(scale, "read_bundle", return_value=(report, [{"hash": "x"}])):
            self.assertEqual(scale.capacity(None, self.first, receipt)["records"], 400)
            for bad in (dict(minHistory=315), dict(secPeakPerSecond=5), dict(actionsVerified=99),
                        dict(missingSessions=1), dict(seconds=1080), dict(duplicates=1),
                        dict(chain="y"), dict(lastSeen="2026-12-28T22:01:01Z")):
                with self.assertRaises(ValueError):
                    scale.capacity(None, self.first, {**receipt, **bad})
