import sqlite3
import unittest
from datetime import datetime, timezone
from scripts.iex6_observation import record_verified


class Observation(unittest.TestCase):
    def test_local_only(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        args = db, '0000000001', '0000000001-22-000001'
        before = datetime.now(timezone.utc)
        receipt = record_verified(*args, 'a'*64)
        self.assertGreaterEqual(datetime.fromisoformat(receipt['first_observed_utc']), before)
        self.assertIsNone(receipt['public_by_utc'])
        self.assertIsNone(receipt['first_public_utc'])
        with self.assertRaisesRegex(ValueError, 'CONTENT_CHANGED'):
            record_verified(*args, 'b'*64)
        self.assertEqual(receipt, record_verified(*args, 'a'*64))
