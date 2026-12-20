from dataclasses import replace
from datetime import timedelta
from unittest import TestCase
from unittest.mock import Mock, patch

from scripts.atlas_rehearsal import access as gate, __main__ as app
from scripts.atlas_rehearsal.daily import D
from scripts.atlas_lab import labels


class Access(TestCase):
    def setUp(self):
        self.day, self.clock, registry, item = app.fixture()
        self.client = Mock()
        self.client.metadata.return_value = item
        self.factory = Mock(return_value=self.client)
        self.account = "a"*64
        self.grants = {c:gate.Grant(c, self.account, purpose, "b"*64,
                       (self.clock-timedelta(days=1)).isoformat(),
                       (self.clock+timedelta(days=1)).isoformat())
                       for c,purpose in gate.PURPOSE.items()}
        self.pins = {}
        self.sip = dict(sessions=tuple(D[:7]), symbols=("SIM", "SPY"))
        self.news = dict(day=self.day, stream=app.PressFixture(), registry=registry)
        for ctx in (patch.object(gate, "REVIEWED", self.pins),
                    patch.object(gate, "now", side_effect=lambda:self.clock),
                    patch("socket.socket.connect", side_effect=AssertionError("NETWORK"))):
            ctx.start()
            self.addCleanup(ctx.stop)

    def allow(self, channel):
        self.pins[channel,self.account] = gate.fingerprint(self.grants[channel])

    def test_no_construction(self):
        for channel, other, fn, kwargs in [
                ("sip","fiscal",gate.sip_coverage,self.sip),
                ("fiscal","sip",gate.prepare_fiscal,self.news)]:
            grant = self.grants[channel]
            self.allow(other)
            for invalid in (grant,None,{},self.grants[other]):
                with self.assertRaises(PermissionError):
                    fn(self.account, invalid, self.factory, **kwargs)
            for invalid in (replace(grant, expires=self.clock.isoformat()),
                            replace(grant, valid_from="bad"),
                            replace(grant, purpose=gate.PURPOSE[other])):
                self.pins[channel,self.account] = gate.fingerprint(invalid)
                with self.assertRaises(PermissionError):
                    fn(self.account, invalid, self.factory, **kwargs)
            self.allow(channel)
            with self.assertRaises(PermissionError):
                fn(self.account, replace(grant,evidence_sha256="c"*64), self.factory, **kwargs)
            with self.assertRaises(PermissionError):
                fn("c"*64, grant, self.factory, **kwargs)
            self.pins.clear()
            with self.assertRaises(PermissionError):
                fn(self.account, grant, self.factory, **kwargs)
        self.factory.assert_not_called()
        self.assertFalse(self.client.mock_calls)

    def test_coverage_only(self):
        self.allow("sip")
        args = self.account, self.grants["sip"], self.factory
        with self.assertRaises(ValueError):
            gate.sip_coverage(*args, sessions=tuple(D[-7:]), symbols=self.sip["symbols"])
        self.factory.assert_not_called()
        self.client.daily_dates.return_value = [("SPY",d) for d in D[:7]]
        out = gate.sip_coverage(*args, **self.sip)
        self.assertEqual(out, dict(mode="coverage_only", expected=14, matched=7,
                                   missing=7, selection=False))
        self.assertEqual(labels(out),0)
        self.client.daily_dates.assert_called_once_with(feed="sip",**self.sip)
        self.client.metadata.assert_not_called()
        self.pins.clear()
        with self.assertRaises(PermissionError):
            gate.sip_coverage(*args, **self.sip)
        self.factory.assert_called_once()

    def test_private_delivery(self):
        self.allow("fiscal")
        args = self.account, self.grants["fiscal"]
        packet = gate.prepare_fiscal(*args, self.factory, **self.news)
        self.assertEqual(packet[-1], self.clock)
        self.client.daily_dates.assert_not_called()
        inbox = {}
        def confirm(proof):
            return gate.confirm_fiscal(*args, packet, private_lookup=Mock(return_value=proof), inbox=inbox)
        delivered = self.clock + timedelta(minutes=1)
        self.clock += timedelta(hours=1)
        digest = app.seal(packet)
        for invalid in (None, (self.day,"bad",delivered), (self.day,digest,app.closing(self.day))):
            with self.assertRaises(ValueError):
                confirm(invalid)
        self.assertFalse(inbox)
        proof = self.day,digest,delivered
        self.assertTrue(confirm(proof))
        self.assertFalse(confirm(proof))
        self.pins.clear()
        with self.assertRaises(PermissionError):
            confirm(proof)
