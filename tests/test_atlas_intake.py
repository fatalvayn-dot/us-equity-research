from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.atlas_context import annotate
from scripts.atlas_intake import capture, read_intake
from scripts.atlas_acceptance import publication_guard


def sample():
    item = dict(title="discard this", categories=[], url="https://www.reuters.com/test/",
                published_at_utc="2026-12-16T17:55:00Z")
    return dict(kind="news", scope="MSFT", topic="supply",
                news=dict(status="ok", retrieved_at_utc="2026-12-16T18:00:00Z",
                          source_sha256="a"*64, items=[item,item]))


class Intake(TestCase):
    def setUp(self):
        self.rows = [dict(symbol="MSFT", sector="Yazılım")]
        self.now = datetime(2026,12,16,19,tzinfo=timezone.utc)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"atlas-intake.json"

    def check(self, batches, when=None):
        doc = capture(batches, when or self.now)
        self.assertNotIn("discard", json.dumps(doc))
        self.path.write_text(json.dumps(doc))
        stats = annotate(self.rows, "2026-12-16", None, read_intake(self.path))
        publication_guard([self.rows,stats])
        return stats

    def test_digest_to_signal_and_replay(self):
        stats = self.check([sample()])
        self.assertEqual((stats["accepted"],stats["duplicates"]),(1,1))
        signal = self.rows[0]["context"]["signals"][0]
        self.assertEqual(signal["feedHash"],"a"*64)
        self.assertEqual(signal["seen"],self.now.isoformat())
        self.assertEqual(self.rows[0]["context"]["macroStatus"],"Kaynak bağlı değil")
        self.path.write_text(self.path.read_text().replace("supply","contract"))
        with self.assertRaises(ValueError):
            read_intake(self.path)

    def test_missing_empty_old_and_late(self):
        self.assertIsNone(read_intake(self.path))
        bag = sample()
        self.assertEqual(self.check([bag],self.now.replace(hour=22))["late"],2)
        bag["news"]["items"][0]["published_at_utc"]="2026-12-01T18:00:00Z"
        self.assertEqual(self.check([bag])["stale"],2)
        bag["news"]["items"]=[]
        self.assertEqual(self.check([bag])["accepted"],0)
        self.assertEqual(self.rows[0]["context"]["newsStatus"],"Eşleşme yok")
        bag["news"]["status"]="not_configured"
        self.assertEqual(self.check([bag])["unavailable"],1)
        self.assertEqual(self.rows[0]["context"]["newsStatus"],"Kaynak bağlı değil")

    def test_host_time_hash_and_undated(self):
        for key, value in [("source_sha256","bad"),("retrieved_at_utc","2026-12-16T20:00:00Z")]:
            bag=sample()
            bag["news"][key]=value
            self.assertEqual(self.check([bag])["invalid"],1)
        for key,value in [("published_at_utc",None),("published_at_utc","2026-12-16T18:01:00Z"),
                          ("url","https://www.reuters.com/foo?x=bad")]:
            bag=sample()
            bag["news"]["items"][0][key]=value
            self.assertEqual(self.check([bag])["invalid"],2)
