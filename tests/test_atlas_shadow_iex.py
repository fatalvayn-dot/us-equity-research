from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from unittest import TestCase
from unittest.mock import Mock, patch
from zipfile import ZipFile

from scripts import atlas_scale as scale
from scripts import atlas_shadow_iex as iex
from scripts import atlas_shadow_run as runner
from scripts.atlas_shadow_fixture import Memory, Sample


class Shadow(TestCase):
    day = "2026-12-28"

    def test_default_closed_and_no_natural_core_no_client(self):
        host = Mock()
        with self.assertRaisesRegex(ValueError, "DISABLED"):
            runner.observe(self.day, observer=host)
        self.assertFalse(host.mock_calls)
        host.core.return_value = (None, {"event": "workflow_dispatch"}, {})
        with self.assertRaisesRegex(ValueError, "SHADOW_REJECTED"):
            runner.observe(self.day, enabled=True, observer=host)
        host.verified_inputs.assert_not_called()
        host.authorized_headers.assert_not_called()
        host.private_checkpoint.assert_not_called()

    def test_slot_is_pinned_and_late_run_cannot_select_itself(self):
        repo = {"id": 1442650965, "full_name": "fatalvayn-dot/us-equity-research"}
        run = dict(event="schedule", status="completed", conclusion="success",
                   head_branch="main", head_sha=scale.BASE, workflow_id=458189619, id=1,
                   repository=repo, head_repository=repo, run_attempt=1,
                   created_at="2026-12-22T06:00:00Z")
        artifact = dict(id=2, digest="sha256:"+"f"*64)
        self.assertEqual(scale.reviewed_slot(run, artifact), (scale.DAY, ()))
        for bad in (dict(head_sha=scale.BASE[:7]), dict(head_sha="f"*40),
                    dict(created_at="2026-12-23T06:00:00Z"), dict(run_attempt=2),
                    dict(created_at="2026-12-22T22:00:00Z"), dict(head_branch="fork")):
            with self.assertRaises(ValueError):
                scale.reviewed_slot({**run, **bad}, artifact)
        # Even the correct slot alone never grants access.
        with self.assertRaisesRegex(ValueError, "PACKAGE_HASH"):
            scale.natural_core(scale.Path(__file__), run, {"name": "unrelated"})

    def test_calendar_dst_early_close_and_window(self):
        self.assertIsNone(iex.closing("2026-07-03"))
        self.assertIsNone(iex.closing("2025-11-27"))
        self.assertEqual(iex.closing("2026-12-24").hour, 18)
        self.assertEqual(iex.closing("2026-06-22").hour, 20)
        self.assertEqual(iex.sessions(self.day)[0], "2025-09-25")
        self.assertEqual(len(iex.sessions(self.day)), 316)
        with self.assertRaisesRegex(ValueError, "CALENDAR_RANGE"):
            iex.closing("2027-07-01")
        early = Sample("2026-12-24")
        early.start = iex.closing(early.session)
        early.proof.update(scoresKnown=early.start.isoformat(), identityKnown=early.start.isoformat())
        with self.assertRaisesRegex(ValueError, "OBSERVATION_WINDOW"):
            early.run(Memory(), runner.EMPTY)
        self.assertEqual(early.calls, 0)

    def test_evidence_before_transport(self):
        for field, value in (("feed", "sip"), ("revoked", True), ("calendarChecked", False),
                             ("scope", "news"), ("mode", "observed"), ("case", "unknown"),
                             ("expires", "2026-12-28T23:00:00Z"), ("scoresDigest", "changed")):
            item = Sample(self.day)
            item.proof[field] = value
            with self.assertRaises(ValueError):
                item.run(Memory(), runner.EMPTY)
            self.assertEqual(item.calls, 0)
        for change in (dict(unresolved=1), dict(classes=["split"]), dict(cik="other"),
                       dict(known="2026-12-29T01:00:00Z"), dict(continuity=False)):
            item = Sample(self.day)
            item.proof["events"]["SPY"].update(change)
            with self.assertRaises(ValueError):
                item.run(Memory(), runner.EMPTY)
            self.assertEqual(item.calls, 0)

    def test_bad_pages_never_write_or_print_payload(self):
        for fault in ("token", "repeat", "missing", "unexpected", "wrong", "late", "transport"):
            item = Sample(self.day)
            store = Memory()
            def request(query, timeout):
                page = item.page(query, timeout)
                bars = page["bars"]
                first = bars[next(iter(bars))]
                if fault == "token":
                    page["next_page_token"] = "fixture-page-2"
                if fault == "repeat":
                    first.append(first[0])
                if fault == "missing" and item.calls == 1:
                    for series in bars.values():
                        series.pop()
                if fault == "unexpected":
                    bars["UNKNOWN"] = []
                if fault == "wrong":
                    page["feed"] = "sip"
                if fault == "late":
                    item.proof["expires"] = item.now().isoformat()
                if fault == "transport":
                    raise OSError("do-not-save")
                return page
            with self.assertRaises(ValueError) as failure:
                item.run(store, runner.EMPTY, request)
            self.assertNotIn("do-not-save", str(failure.exception))
            self.assertEqual(store.writes, 0)

    def test_quota_stops_before_additional_page(self):
        item = Sample(self.day)
        with patch.dict(scale.LIMITS, iex=2), self.assertRaisesRegex(ValueError, "REQUEST_LIMIT"):
            item.run(Memory(), runner.EMPTY)
        self.assertEqual(item.calls, 2)

    def test_real_cli_path_is_synthetic_and_reopens(self):
        with redirect_stdout(StringIO()) as stream:
            runner.main(["--rehearse"])
        result = json.loads(stream.getvalue())
        self.assertEqual(result, dict(mode="synthetic", records=[400, 400], pages=[36, 36],
                                     writes=2, repeatCalls=0, pending=800, forbidden=0,
                                     live=False, durable=False))
        self.assertEqual(scale.pilot.PILOT, scale.CORE)

    def test_private_namespace_and_damaged_checkpoint(self):
        store = Memory()
        receipt = Sample(self.day).run(store, runner.EMPTY)
        self.assertNotEqual(runner.key("synthetic"), runner.key("observed"))
        with ZipFile(BytesIO(store.payload)) as archive:
            self.assertEqual(set(archive.namelist()), set(scale.NAMES))
            for name in scale.NAMES:
                self.assertNotIn(b"do-not-save", archive.read(name))
                self.assertNotIn(b"fixture-page-2", archive.read(name))
        sample = Sample("2026-12-29")
        with self.assertRaisesRegex(ValueError, "GENESIS_CONFLICT"):
            sample.run(store, runner.EMPTY)
        original = store.payload
        for damaged in (None, original[:-1], original+b"x"):
            store.payload = damaged
            with self.assertRaisesRegex(ValueError, "ARCHIVE_MISSING"):
                sample.run(store, receipt["archive"])
        self.assertEqual(sample.calls, 0)
        self.assertEqual(store.writes, 1)

    def test_fixed_client_delegates_only_iex_to_the_existing_transport(self):
        fake = {"APCA-API-KEY-ID": "fixture", "APCA-API-SECRET-KEY": "fixture"}
        with patch("scripts.forward_alpaca.fetch", return_value={}) as send:
            read = iex.authorized_transport(fake)
            with self.assertRaisesRegex(ValueError, "FEED"):
                read(dict(feed="sip", timeframe="1Day"), 5)
            send.assert_not_called()
            read(dict(feed="iex", timeframe="1Day"), 5)
            self.assertEqual(send.call_count, 1)

    def test_failed_commit_not_retried(self):
        store = Memory()
        store.compare_and_set = Mock(return_value=False)
        with self.assertRaisesRegex(ValueError, "ARCHIVE_CONFLICT"):
            Sample(self.day).run(store, runner.EMPTY)
        self.assertEqual(store.compare_and_set.call_count, 1)
        self.assertIsNone(store.payload)
