from copy import deepcopy
from datetime import datetime, timezone
import unittest

from scripts.atlas_model import HORIZONS, estimate
from scripts.atlas_pilot import PILOT, VERSION, freeze

SESSION = "2026-12-16"
NOW = datetime(2026, 12, 17, 4, tzinfo=timezone.utc)


def sample():
    forecasts = [dict(estimate([1]*500, h), alternative=None) for h in HORIZONS]
    return [dict(symbol=s, rank=50, action="BEKLE", coverage=50, risk=False, reason="test",
                 fresh=True, forecasts=deepcopy(forecasts)) for s in PILOT]


class Acceptance(unittest.TestCase):
    def test_retry_96_then_100(self):
        rows = sample()
        state = []
        try:
            freeze(state, rows[:-1], SESSION, NOW, {})
        except ValueError:
            pass
        freeze(state, rows, SESSION, NOW, {})
        self.assertEqual(len(state[-1]["predictions"]), 100)
        self.assertEqual(len(state), 1)

    def test_no_partial_or_mutated_day_and_no_late_entry(self):
        rows = sample()
        state = []
        with self.assertRaises(ValueError):
            freeze(state, rows[:-1], SESSION, NOW, {})
        self.assertEqual(state, [])
        with self.assertRaises(ValueError):
            freeze(state, rows, SESSION, NOW.replace(hour=21), {})
        freeze(state, rows, SESSION, NOW, {})
        before = deepcopy(state)
        rows[0]["forecasts"][0]["alternative"] = 0.5
        with self.assertRaises(ValueError):
            freeze(state, rows, SESSION, NOW, {})
        self.assertEqual(before, state)

    def test_pair_and_publication(self):
        from scripts.atlas_acceptance import accept
        state, rows = [], sample()
        freeze(state, rows, SESSION, NOW, {})
        report = dict(session=SESSION, at=NOW.isoformat(), inputs={}, version=VERSION,
                      rows=rows, chain=state[-1]["hash"], query=None, overdue=0,
                      pending=100, total=0, results=[])
        self.assertEqual(accept(report, state, PILOT, SESSION), 100)
        for field, value in [("session","2026-12-15"), ("chain","other"), ("overdue",1),
                             ("raw", {}), ("inputs", {"scores":"bad"})]:
            with self.assertRaises(ValueError):
                accept(dict(report, **{field:value}), state, PILOT, SESSION)
        p = rows[-1]["forecasts"]
        p[-1] = p[0]
        with self.assertRaises(ValueError):
            accept(report, state, PILOT, SESSION)

    def test_history_gap(self):
        from scripts.atlas_acceptance import history
        state = []
        freeze(state, sample(), SESSION, NOW, {})
        freeze(state, sample(), "2026-12-18", NOW.replace(day=19), {})
        self.assertEqual(history(state, PILOT)[1], ["2026-12-17"])

    def test_failed_run_is_never_downloaded(self):
        from scripts import atlas_restore as restore
        from unittest.mock import patch
        run = dict(head_branch="main", event="schedule", status="completed", conclusion="failure",
                   head_repository={"full_name":"repo"}, id=99)
        with patch.dict(restore.os.environ, GITHUB_REF_NAME="main", GITHUB_RUN_ID="100",
                        GITHUB_REPOSITORY="repo"), patch.object(
                restore, "api", side_effect=[{"workflow_id":1},{"workflow_runs":[run],"total_count":100}]), patch.object(
                restore.subprocess, "run") as download:
            with self.assertRaises(ValueError):
                restore.restore()
            download.assert_not_called()

    def test_public_entry_retry_and_files(self):
        from scripts import atlas_pilot as app
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from datetime import timedelta
        import json
        members = {s:str(i).zfill(10) for i,s in enumerate(PILOT)}
        dates = [str(NOW.date()-timedelta(days=i)) for i in range(501,0,-1)]
        data = {s:dict.fromkeys(dates, 1) for s in [*members,"SPY"]}
        partial = dict(data)
        del partial[next(iter(PILOT))]
        with TemporaryDirectory() as tmp, patch.object(app,"sources",return_value=(members,{}, {}, {})), \
                patch.object(app,"collect_bars",side_effect=[(partial,{},None,None),(data,{},None,None)]), \
                patch.dict(app.os.environ, SEC_USER_AGENT="", RADAR_FREE_LLM_ENABLED="false"), \
                patch.object(app,"datetime") as clock:
            clock.now.return_value = NOW
            out = Path(tmp)
            with self.assertRaises(ValueError):
                app.run(out, out, live=True)
            self.assertEqual(list(out.iterdir()), [])
            self.assertEqual(app.run(out, out, live=True)["accepted"],100)
            report = json.loads((out/"atlas.json").read_text())
            state = json.loads((out/"state.json").read_text())
            self.assertEqual(state[-1]["hash"], report["chain"])
            self.assertEqual(len(state[-1]["predictions"]), 100)
            self.assertIn("ATLAS", (out/"Atlas.html").read_text())

    def test_report_decision_and_snapshot_are_bound(self):
        from scripts.atlas_acceptance import accept
        from scripts.atlas_pilot import VERSION
        state, rows = [], sample()
        freeze(state, rows, SESSION, NOW, {})
        report = dict(session=SESSION, at=NOW.isoformat(), inputs={}, version=VERSION, rows=rows,
                      chain=state[-1]["hash"], query=None, overdue=0, pending=100, total=0, results=[])
        for field, value in (("action","AL"), ("rank", 99), ("warning","changed")):
            with self.subTest(field=field):
                modified = deepcopy(report)
                modified["rows"][0][field] = value
                with self.assertRaises(ValueError):
                    accept(modified, state, PILOT, SESSION)

    def test_no_future_score_or_tape(self):
        from scripts.atlas_pilot import analyze
        s = dict(session="2026-12-17", score=98, coverage_pct=100)
        r = analyze("MSFT","0000789019",s,{"MSFT":{"2026-12-17":"Yukarı"}},
                    {},SESSION,None,[],None)
        self.assertIsNone(r["score"])
        self.assertEqual(r["tape"], [])
