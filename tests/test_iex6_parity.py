import json
import unittest
from datetime import date, datetime, timezone
from equity_research.transport import Response
from equity_research.companyfacts import companyfacts_url
from scripts.atlas_sector import financial_inputs
from scripts.iex6_parity import FIELDS, pinned

CIK = "0000000001"
ACC = "0000000001-22-000001"
DAY = date(2022, 2, 1)
START, END = date(2021, 1, 1), date(2021, 12, 31)
NOW = datetime(2022, 3, 1, tzinfo=timezone.utc)


def fixture(extra=False):
    tags = {}
    for key, spec in FIELDS.items():
        base = dict(accn=ACC, filed=str(DAY), form="10-K", end=str(END), val=1)
        if not spec.instant:
            base["start"] = str(START)
        rows = [base]
        if extra:
            rows += [dict(base, start="2021-10-01", val=2),
                     dict(base, filed="2022-02-15", form="10-K/A",
                          accn="0000000001-22-000002", val=3)]
        tags[spec.tag] = {"units": {"USD": rows}}
    payload = dict(cik=CIK, entityName="SIM", facts={"us-gaap": tags})
    return Response(companyfacts_url(CIK), json.dumps(payload).encode(), NOW)


class Parity(unittest.TestCase):
    def test_live_common_fields(self):
        response = fixture()
        company, _, _ = financial_inputs(response, CIK, "SIM", NOW)
        actual = {r["query"]["field"]: r["fact"]["value"] for r in company["fields"]}
        fixed = pinned(response, CIK, ACC, DAY, "10-K", START, END)
        self.assertEqual(set(actual), set(FIELDS) - {"equity"})
        self.assertEqual(actual, {k: fixed[k] for k in actual})

    def test_revision_and_quarter(self):
        response = fixture(True)
        fixed = pinned(response, CIK, ACC, DAY, "10-K", START, END)
        self.assertEqual(fixed, dict.fromkeys(FIELDS, 1))
        self.assertFalse(pinned(response, CIK, ACC, DAY, "10-Q", START, END))

