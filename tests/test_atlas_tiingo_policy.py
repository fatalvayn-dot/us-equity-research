import unittest
from datetime import timedelta
from scripts.atlas_rehearsal import iex, vendors


class TiingoPolicy(unittest.TestCase):
    def setUp(self):
        d = iex.D[0]
        t = iex.close_utc(d)
        self.p = dict(plan="Individual Power", active=True, starts=t, ends=t+timedelta(days=1),
                      destination="private-personal", purpose="training",
                      model="non-generative-predictive", raw="memory-only",
                      after_expiry=["aggregate-metrics"])
        self.proof = dict(key=("tiingo", "SIM", d), identity="S1", until=iex.D[1],
                          observed=t, source_at=t, split=t, dividend=t, exit=t,
                          terminal=False, **{"from": d})
        self.data = dict(feed="tiingo", requested="SIM", identity="S1", response=[
            dict(date=d+"T00:00:00Z", open=1, low=1, high=1, close=1, splitFactor=1, divCash=0)])
        self.news = dict(source="tiingo", symbol="SIM", published=t, observed=t, event="split")
        self.args = dict(policy=self.p, now=t, symbol="SIM", identity="S1", day=d,
                         bound=iex.close_utc(iex.D[1]), proof=self.proof, payload=self.data,
                         news=self.news)

    def test_private_projection(self):
        out = vendors.tiingo_preview(**self.args)
        self.assertEqual(out, dict(feed="tiingo", sessions=1, event_hints=0, news=self.news))
        with self.assertRaises(PermissionError):
            vendors.connect("tiingo", lambda: self.fail("client"))

    def test_policy_and_origin(self):
        for key, changes in [
            ("policy", [dict(active=False), dict(plan="Free"), dict(destination="public"),
                        dict(destination="api"), dict(purpose="commercial"), dict(model="generative"),
                        dict(raw="disk"), dict(after_expiry=["news"])]),
            ("proof", [dict(identity="S2"), dict(terminal=True), dict(exit=self.args["bound"]),
                       dict(until=self.args["day"]), dict(split=None)]),
            ("payload", [dict(feed="sip"), dict(feed="iex")]),
            ("news", [dict(content="fixture"), dict(source="iex"), dict(event="text"),
                      dict(observed=self.args["bound"])])]:
            for change in changes:
                with self.subTest(key=key, change=change), self.assertRaises(ValueError):
                    vendors.tiingo_preview(**{**self.args, key: {**self.args[key], **change}})
        with self.assertRaises(ValueError):
            vendors.tiingo_preview(**{**self.args, "now": self.p["ends"]})
