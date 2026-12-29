from datetime import timedelta
import json
import unittest

from scripts.atlas_rehearsal import __main__ as app, sip
from scripts.atlas_rehearsal.fiscal import project, single_article
from scripts.atlas_rehearsal.adapter03 import adapt, check_prefix


class Wire(unittest.TestCase):
    def test_projection(self):
        _, _, _, item = app.fixture()
        article = json.loads(app.envelope(item))[0]
        article.update(headline="fake_title", author="fake_by", content="fake_body",
                       summary="fake_excerpt", images=[{"url":"fake_image"}])
        for change in (dict(source=""), dict(source="other"), dict(url=article["url"]+"?a=b"),
                       dict(url="https://moomoo.com/stock/SIM/news?ref=synthetic")):
            frame = json.dumps([dict(article, **change), article])
            seen, candidate = project(frame)
            self.assertEqual(seen, ("UNSOURCED", None))
            self.assertEqual(candidate[0], "CANDIDATE")
            self.assertEqual(set(candidate[1]), set(item))
            self.assertNotIn("fake_", repr(candidate))
            with self.assertRaises(ValueError):
                single_article(frame)

    def test_bad_frames(self):
        for frame in ('{}','[]','not-json','[{"T":"n","T":"n"}]','[null]',
                      '[{"T":"success"}]', '[{"T":"error"}]', '[{"T":"subscription"}]',
                      '[{"T":"t"}]', '[{"T":"n"},{"T":"b"}]'):
            with self.assertRaises(ValueError):
                project(frame)


class Cutoff(unittest.TestCase):
    def test_close_and_observation(self):
        i = 30
        rows = sip.read(i, True)["SIM"]
        self.assertEqual(rows[-1]["date"], sip.D[i-1])
        check_prefix(rows, i)
        same_day = dict(rows[-1], date=sip.D[i],
                        first_seen=sip.t(i)+timedelta(minutes=16))
        with self.assertRaises(ValueError):
            check_prefix(rows[1:]+[same_day], i)
        for stamp in (None, sip.t(i-1)+timedelta(minutes=15),
                      sip.t(i), sip.t(i)+timedelta(minutes=16)):
            with self.assertRaises(ValueError):
                check_prefix(rows[:-1]+[dict(rows[-1], first_seen=stamp)], i)

    def test_entry_unchanged(self):
        i = 30
        feed = sip.read(i, False)
        result = adapt(feed, sip.D[i], 5, sip.LOCK)
        self.assertEqual((result["entry"], result["end"]), (sip.D[i+1], sip.D[i+6]))
        self.assertEqual(sip.instant(result["known"]), sip.t(i+6)+timedelta(minutes=16))
        self.assertEqual(len(result["features"]), 42)
        feed["SPY"][21]["first_seen"] = sip.t(i)
        with self.assertRaisesRegex(ValueError, "future"):
            adapt(feed, sip.D[i], 5, sip.LOCK)
        feed["SPY"][21].update(date=sip.D[i], first_seen=sip.t(i)+timedelta(minutes=16))
        with self.assertRaisesRegex(ValueError, "identity or gap"):
            adapt(feed, sip.D[i], 5, sip.LOCK)
