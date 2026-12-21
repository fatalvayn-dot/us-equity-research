from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock
import sqlite3

from scripts.atlas_iex25_private import Checkpoint, produce
from scripts.atlas_iex25 import rehearse
from test_atlas_iex25 import case, FIRST, SECOND


class PrivateStore(TestCase):
    def test_unbound_before_auth(self):
        host = Mock()
        with self.assertRaisesRegex(ValueError, "UNBOUND"):
            produce(FIRST, host, host, host, enabled=True)
        self.assertFalse(host.mock_calls)

    def test_two_days_cold_readback_and_tamper(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp).resolve()
            pin = prior = None
            for day in (FIRST, SECOND):
                members, days, receipt, data = case(day)
                report, state = rehearse(members, days, receipt, lambda *_: data,
                    at=day+"T22:00:00Z", prior=prior)
                self.assertEqual(len(state[-1]["predictions"]), 100)
                payload = [report, state]
                store = Checkpoint(path)
                new = store.append(day, payload, pin)
                self.assertEqual(store.append(day, payload, pin), new)
                with self.assertRaises(ValueError):
                    store.append(day, [], pin)
                with self.assertRaises(ValueError):
                    store.append(day, {"raw": "forbidden"}, pin)
                pin = new
                prior = Checkpoint(path).read(day, pin)[1]
            db = sqlite3.connect(store.file)
            with db:
                db.execute("UPDATE receipts SET body=? WHERE day=?", (b"[]", FIRST))
            db.close()
            with self.assertRaisesRegex(ValueError, "ARCHIVE_CHAIN"):
                Checkpoint(path).read(SECOND, pin)

    def test_public_or_missing_store(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp).resolve()
            with self.assertRaises(ValueError):
                Checkpoint(path).append(SECOND, [], "missing")
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, "PRIVATE_ROOT"):
                Checkpoint(path)
