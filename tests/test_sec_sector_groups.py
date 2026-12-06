import hashlib
import json
import unittest

from scripts.build_us_sec_sector_evidence import issuer_record
from equity_research.sec_sector_groups import concentration, sector_group
from equity_research.forward_sector_attribution import cohort_attribution, classification_index


class SecSectorTests(unittest.TestCase):
    def test_sic_hierarchy_and_canonical_cik_check(self):
        self.assertEqual(sector_group("2834"), "health_care")
        self.assertEqual(sector_group("7374"), "information_technology")
        self.assertEqual(sector_group("4911"), "utilities")
        row = {"issuer_id": "0000000123", "symbol": "ABC-X"}
        src = {"cik": "123", "tickers": ["ABC.X"], "sic": "3674", "sicDescription": "Semiconductors"}
        raw = json.dumps(src).encode()
        r = issuer_record(row, raw, None, "2026-12-06T08:00:00+00:00")
        self.assertEqual(r["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(r["subsector"], "sec_sic_3674")
        self.assertEqual(r["themes"], ["semiconductors"])
        for patch, reason in (({"cik": "125"}, "sec_cik"),
                              ({"tickers": ["XYZ"]}, "sec_ticker"),
                              ({"sic": ""}, "invalid_sic")):
            with self.assertRaisesRegex(ValueError, reason):
                issuer_record(row, json.dumps({**src, **patch}).encode(), None, "2026-12-06T08:00:00+00:00")

    def test_primary_filing_flags_solar_manufacturer_not_chip_comparator(self):
        row = {"issuer_id": "0001274494", "symbol": "FSLR"}
        raw = b'{"cik":1274494,"tickers":["FSLR"],"sic":"3674","sicDescription":"Semiconductors & Related Devices"}'
        out = issuer_record(row, raw, None, "2026-12-06T08:00:00Z")
        self.assertEqual(out["subsector"], "sec_sic_3674")
        self.assertEqual(out["themes"], ["solar_photovoltaic_modules"])
        self.assertTrue(out["business_source_url"].endswith("fslr-20251231.htm"))

    def test_exposures_counts_neutral_watch_only_without_ranking_it(self):
        rows = [{"issuer_id": f"{i:010d}", "symbol": f"T{i}", "score": str(i),
                 "confidence": "very_low" if i == 50 else "high", "published_at_utc": "2027-01-04T23:00:00Z",
                 "kohort_tarihi": "2027-01-04"} for i in range(1, 51)]
        classed = {r["issuer_id"]: {**r, "sector": "industrials", "sec_sic": "3559",
                                   "sec_sic_description": "Machinery", "subsector": "sec_sic_3559",
                                   "themes": [], "source_url": "https://www.sec.gov/example",
                                   "reviewed_at": "2026-12-06T08:00:00Z", "effective_from": "2026-12-06",
                                   "theme_status": "reviewed_no_tracked_theme_match"} for r in rows}
        result = concentration(rows, classed)
        self.assertEqual(result["top_30_pct_by_score"]["n"], 15)
        self.assertEqual(result["all_scored_including_watch_only"]["n"], 50)
        index = classification_index({"schema": "us-forward-classifications-v1", "records": list(classed.values())})
        exposure = cohort_attribution(rows[:-1], 10, index, lambda _: {}, mature=False, cost=0, all_scored_rows=rows)
        self.assertEqual(exposure["top_30_pct"]["population"], 15)
        self.assertEqual(exposure["all_scored"]["subsector_counts"], {"sec_sic_3559": 50})
        self.assertEqual(exposure["all_scored"]["theme_none"], 50)
        self.assertEqual(exposure["all_scored"]["theme_unknown"], 0)
