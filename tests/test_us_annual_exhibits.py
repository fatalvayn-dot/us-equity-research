from hashlib import sha256
import unittest
from unittest.mock import patch

from scripts.audit_us_annual_exhibits import PROOFS, replay


class ExhibitAuditTests(unittest.TestCase):
    def test_requires_all_documents_and_unchanged_bytes(self):
        with self.assertRaisesRegex(ValueError, "filing bytes"):
            replay("CLX", (b"wrong",))
        with self.assertRaisesRegex(ValueError, "filing bytes"):
            replay("SENEA", (b"altered",))

    def test_no_valid_facts_cannot_create_score(self):
        issuer = PROOFS["SENEA"]
        body = (b'<html xmlns:us-gaap="http://fasb.org/us-gaap/2026" '
                b'xmlns:iso4217="http://www.xbrl.org/2003/iso4217"></html>')
        fake = (*issuer[:-1], (("unverified/path.html", sha256(body).hexdigest()),))
        with patch.dict(PROOFS, SENEA=fake):
            row = replay("SENEA", (body,))
        self.assertEqual(row["after_component_count"], 0)
        self.assertIsNone(row["after_score"])
        self.assertFalse(row["approved_for_live"])
        self.assertEqual(row["current_fields"]["revenue"]["accounting_definition"],
                         "issuer_reported_net_sales_tag_including_assessed_tax")
