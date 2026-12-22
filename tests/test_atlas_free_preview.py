import unittest
from scripts.atlas_rehearsal import vendors as v, delivery as d


class FreePreview(unittest.TestCase):
    def test_credits(self):
        self.assertEqual(v.basic_budget(25), (26, 4, 774))
        self.assertEqual(v.basic_budget(100), (101, 13, 699))
        with self.assertRaises(ValueError):
            v.basic_budget(100, 8)

    def test_next_day(self):
        day = "2023-03-13"
        t = "2023-03-14T04:05:00+00:00"
        policy = dict.fromkeys(("private_storage", "private_cloud", "retention",
                               "research_rights", "events_verified", "delists_verified"), True)
        policy.update(plan="Basic", purpose="coverage-only")
        proof = dict(key=("twelve-basic", "SIM", day), identity="SIM1", mic="XNAS",
                     identity_verified=True, terminal=False, adjust="none",
                     observed=t, source_at=t, exit=t, split=t, dividend=t,
                     until="2023-04-01", **{"from": day})
        data = dict(status="ok", meta=dict(symbol="SIM", interval="1day", mic_code="XNAS"),
                    values=[dict(datetime=day)])
        def check(cut="2023-03-14T05:00:00+00:00", rights=policy, **changes):
            return v.basic_preview("SIM", day, cut, {**proof, **changes}, rights, data)
        self.assertFalse(check()["training"])
        for change in [dict(cut=t), dict(cut="2023-03-13T20:00:00+00:00"),
                       dict(source_at="2023-03-14T03:59:00+00:00"), dict(terminal=True),
                       dict(split=None), dict(key=("iex","SIM",day)),
                       dict(rights=dict(policy, purpose="recurring-backtest")),
                       dict(rights=dict(policy, private_storage=False))]:
            with self.assertRaises(ValueError):
                check(**change)

    def test_gdelt(self):
        box = {}
        day = "2026-12-16"
        def at(h):
            return day + f"T{h}:00:00+00:00"
        item = dict(attribution="GDELT", publisher="example.org", issuer="SIM1",
                    link_hash="a"*64, published=at(12), gdelt_seen=at(13), revision=at(12))
        def ingest(**changes):
            return d.gdelt_shadow({**item, **changes}, {("example.org","a"*64):"SIM1"},
                                  at(17), at(18), day, box)
        self.assertTrue(ingest())
        self.assertFalse(ingest())
        self.assertTrue(ingest(revision=at(16)))
        for change in [dict(issuer="SIM2"), dict(attribution=""), dict(published=None),
                       dict(gdelt_seen=at(19)), dict(revision=at(20)), dict(signal="BUY")]:
            with self.assertRaises(ValueError):
                ingest(**change)
        with self.assertRaises(ValueError):
            d.gdelt_shadow(item, {("example.org","a"*64):"SIM1"}, at(17), at(21), day, {})
        self.assertEqual(len(box), 1)
