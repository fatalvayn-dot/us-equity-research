import unittest
from scripts.atlas_verify import warnings, main


class Verify(unittest.TestCase):
    def test_no_package_no_acceptance(self):
        self.assertEqual(main(["--package","nonexistent-atlas","--session","2026-12-16"]),2)

    def test_separate_evidence_from_model_and_valuation(self):
        row=dict(symbol="SIM",fresh=False,card={"sourced":False},sectorView={"metrics":[]},
                 focus="label",context={"newsStatus":"Kaynak bağlı değil","macroStatus":"Eşleşme yok"})
        flags=warnings(dict(rows=[row],gaps=["2026-12-16"],books=[{"phase":"Giriş verisi eksik"}],
                            availability={"rejected":2},overdue=0))
        for code in ("HISTORY_GAP","STALE_SCORE","CARD_GAP","VALUE_GAP","ENTRY_GAP",
                     "EVENT_REJECTED","NEWS_OFFLINE"):
            self.assertIn(code,flags)
        self.assertNotIn("MODEL_GAP",flags)
        self.assertNotIn("MACRO_OFFLINE",flags)

    def test_legacy_screen_without_optional_fields(self):
        from scripts.atlas_verify import audit
        from unittest.mock import patch
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import json
        with TemporaryDirectory() as d:
            folder = Path(d)
            (folder/"state.json").write_text("[]")
            (folder/"atlas.json").write_text(json.dumps(dict(version="atlas-1", rows=[],
                    total=0, pending=100, overdue=0, books=[])))
            with patch("scripts.atlas_restore.check_seed"), patch("scripts.atlas_bundle.inspect_bundle",
                                                                 return_value=100):
                result = audit(folder, "2026-12-16")
                self.assertEqual(result["records"],100)
