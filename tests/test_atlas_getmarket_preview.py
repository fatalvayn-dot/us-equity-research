from unittest import TestCase
from scripts.atlas_rehearsal.getmarket_preview import preview, FEED


class Keyless(TestCase):
    def test_gate(self):
        day = "2023-03-13T"
        meta = dict(source=FEED, interval="1d", cost=0, purpose="private-research",
                    start=day+"13:30:00+00:00", end=day+"20:00:00+00:00", published=day+"20:15:00+00:00",
                    observed=day+"20:16:00+00:00", upstream_verified=True, terms_verified=True,
                    identity_verified=True, complete_sessions=True, events_verified=True,
                    splits_verified=True, revision_history=True, as_published=True,
                    gap_fill=False, corrected_after_cut=False)
        def run(previous="20:15:30+00:00", **changes):
            return preview({**meta, **changes}, day+"20:16:00+00:00", day+previous, day+"20:17:00+00:00")
        self.assertFalse(run()["training"])
        for diff in [dict(previous="20:15:31+00:00"), dict(cost=1), dict(source="iex"),
                     dict(start="2021-01-04T00:00:00+00:00"), dict(gap_fill=True),
                     dict(corrected_after_cut=True), dict(upstream_verified=False),
                     dict(as_published=False), dict(splits_verified=False)]:
            with self.assertRaises(ValueError):
                run(**diff)
