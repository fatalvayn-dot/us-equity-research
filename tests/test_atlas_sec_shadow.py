from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import atlas_lab as lab, atlas_sec_shadow as shadow
from scripts.iex6_parity import period_kind, pinned
from equity_research.transport import Response
from equity_research.companyfacts import companyfacts_url


class Shadow(unittest.TestCase):
    def test_periods_and_invalid_fields(self):
        begin = date(2022, 1, 1)
        end = date(2022, 6, 30)
        self.assertEqual(period_kind("10-Q", begin, end), "ytd")
        self.assertEqual(period_kind("10-Q", date(2022, 4, 1), end), "quarter")
        self.assertIsNone(period_kind("10-K", begin, end))
        cik = "0000000001"
        filed = date(2022, 8, 1)
        acc = cik+"-22-000001"
        row = dict(accn=acc, form="10-Q", filed=str(filed), start=str(begin), end=str(end), val=1)
        for rows in ([row, row], [dict(row, scale=3)], [dict(row, filed="2022-08-02")],
                     [dict(row, start="2022-04-01")], [dict(row, accn=cik+"-22-000002")]):
            data = dict(cik=cik, entityName="SIM", facts={"us-gaap": {
                "NetIncomeLoss": dict(units=dict(USD=rows, EUR=[row]))}})
            response = Response(companyfacts_url(cik), json.dumps(data).encode(), datetime.now(timezone.utc))
            self.assertFalse(pinned(response, cik, acc, filed, "10-Q", begin, end))

    def test_pilot_shadow_and_rollback(self):
        original = lab.profiles
        original_bundle = lab.inspect_bundle
        fingerprints = []
        def inspect(out, *args):
            fingerprints.append(tuple((out / name).read_bytes() for name in
                                      ("state.json", "atlas.json", "Atlas.html")))
            return original_bundle(out, *args)
        def enabled(rows, session):
            with patch.dict(os.environ, ATLAS_SEC_SHADOW="1"):
                original(rows, session)
        with TemporaryDirectory() as tmp, patch.object(lab, "inspect_bundle", inspect), patch.object(shadow, "private_dir", return_value=Path(tmp)):
            def scan():
                result = lab.rehearse(25)
                self.assertEqual((result["forecasts"], result["forbidden"]), (100, 0))
                return {k:v for k,v in result.items() if not k.endswith("Ms")}
            baseline = scan()
            path = Path(tmp)/"observations.sqlite"
            self.assertFalse(path.exists())
            with patch.object(lab, "profiles", enabled):
                self.assertEqual(scan(), baseline)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM sec_seen").fetchone(), (25,))
                self.assertEqual([x[1] for x in db.execute("PRAGMA table_info(sec_seen)")],
                                 ["cik", "accession", "digest", "first_observed_utc"])
            db.close()
            before = path.read_bytes()
            self.assertEqual(scan(), baseline)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(len(fingerprints), 6)
            for i in range(2, 6):
                self.assertTrue(fingerprints[i] == fingerprints[i % 2])

    def test_same_session_is_not_eligible(self):
        filed = date(2023, 2, 1)
        row = dict(cik="0000000001", filings=[dict(accession="0000000001-23-000001")])
        net = dict(filing_accession=row["filings"][0]["accession"], filed_on=filed,
                   period_start=date(2022, 1, 1), period_end=date(2022, 12, 31))
        with patch.object(shadow, "record_verified") as record, self.assertLogs(shadow.__name__):
            self.assertIsNone(shadow.observe(None, row, filed, {"net_income": net}))
            record.assert_not_called()
