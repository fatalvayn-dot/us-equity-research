from datetime import timedelta
import unittest
from unittest.mock import Mock, patch

from scripts.atlas_rehearsal import __main__ as app
from scripts.atlas_rehearsal.boundary import before, LOCK
from scripts.atlas_lab import labels


class Isolation(unittest.TestCase):
    def test_channels(self):
        for allowed, other in (("sip", "fiscal"), ("fiscal", "sip")):
            client = Mock()
            with patch.dict(app.APPROVED, {allowed: frozenset({("account", "ref")})}):
                for args in ((other,"account","ref"), (allowed,"other","ref"),
                             (allowed,"account","fixture"), ("fed","account","ref")):
                    with self.assertRaises(PermissionError):
                        app.dispatch(*args, client)
                client.assert_not_called()
                app.dispatch(allowed, "account", "ref", client)
                client.assert_called_once_with()
            with self.assertRaises(PermissionError):
                app.dispatch(allowed, "account", "ref", client)
            self.assertEqual(client.call_count, 1)

    def test_fiscal(self):
        day, seen, registry, item = app.fixture()
        cut = app.closing(day)
        stream = app.PressFixture()
        for bad in (dict(item, source=""), dict(item, source="SEC"), dict(item, source="Fed"),
                    dict(item, updated_at=cut), dict(item, url=item["url"]+"?track=x"),
                    dict(item, symbols=["OTHER"]), {}):
            with self.assertRaises(ValueError):
                app.stage(stream, bad, registry, seen, day)
        with self.assertRaises(ValueError):
            app.stage(stream, item, registry, cut, day)
        packet = app.stage(stream, item, registry, seen, day)
        digest = app.seal(packet)
        inbox = {}
        for proof, at in ((None,seen), (digest,cut), ("tampered",seen),
                          (digest,None), (digest,seen-timedelta(seconds=1))):
            with self.assertRaises(ValueError):
                app.deliver(packet, proof, at, day, inbox)
        self.assertFalse(inbox)
        self.assertTrue(app.deliver(packet, digest, seen, day, inbox))
        later = seen+timedelta(minutes=1)
        update = app.stage(stream, dict(item,updated_at=later), registry, later, day)
        self.assertTrue(app.deliver(update, app.seal(update), later, day, inbox))
        with self.assertRaises(ValueError):
            app.deliver(packet, digest, seen, day, inbox)

    def test_seal(self):
        self.assertFalse(before(5, LOCK, LOCK, LOCK))
        reader = Mock()
        with self.assertRaises(ValueError):
            app.sip.reveal((31,), app.sip.digest((30,)), reader)
        with self.assertRaises(ValueError):
            app.sip.features(30, True, reader)
        reader.assert_not_called()

    def test_command(self):
        report = app.rehearse()
        self.assertEqual(labels(report), 0)
        self.assertEqual(report, dict(mode="synthetic", fiscal=1, mature=20, paired=20,
                         synthetic_fit=False, sip_enabled=False, fiscal_enabled=False,
                         real_selection=False))
