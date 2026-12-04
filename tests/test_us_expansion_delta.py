"""Disjoint US expansion; candidate discovery is not financial or investment approval."""
import hashlib
import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from equity_research.mvp import validate_candidates


ROOT = Path(__file__).resolve().parents[1]
DELTA = ROOT / "data/expansion/us-expansion-01-2026-12-04.json"


class UsExpansionDeltaTest(unittest.TestCase):
    def test_small_expansion_is_new_by_both_keys(self):
        current = json.loads(DELTA.read_bytes())
        additions = validate_candidates(current)
        self.assertEqual(len(additions), 5)
        references = (
            "docs/evidence/common100/candidates.json",
            "docs/evidence/archived100/candidates-2026-11-19.json",
        )
        self.assertEqual(set(current["unchanged_reference_cohorts"]), set(references))
        for ref in references:
            raw = (ROOT / ref).read_bytes()
            self.assertEqual(current["unchanged_reference_cohorts"][ref], hashlib.sha256(raw).hexdigest())
            previous = validate_candidates(json.loads(raw))
            for key in ("issuer_id", "symbol"):
                self.assertFalse({r[key] for r in additions} & {r[key] for r in previous})

    def test_discovery_does_not_grant_participation_or_buy_approval(self):
        current = json.loads(DELTA.read_bytes())
        self.assertEqual(current["discovery_provider"], "Google Finance")
        self.assertEqual(current["stage"], "discovered_identity_matched_not_scored")
        self.assertRegex(current["identity_source"]["body_sha256"], r"^[0-9a-f]{64}$")
        for r in current["companies"]:
            link = urlsplit(r["discovery_url"])
            self.assertEqual((link.scheme, link.netloc), ("https", "www.google.com"))
            self.assertEqual(link.path, f"/finance/quote/{r['symbol']}:{r['exchange'].upper()}")
            self.assertIn(f"({r['symbol']})", r["discovery_title"])
            self.assertRegex(r["discovery_body_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(r["participation_status"], "unknown")
            self.assertIs(r["research_only"], True)
            self.assertIs(r["investment_approved"], False)


if __name__ == "__main__":
    unittest.main()
