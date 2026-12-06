from datetime import date, datetime, timezone
import unittest

from equity_research.annual_label_review import AnnualAnchor, inspect_tag


AT = datetime(2026, 12, 6, tzinfo=timezone.utc)
END = date(2025, 12, 31)
OLD = date(2024, 12, 31)
POST = date(2026, 3, 1)
BASE = "0000000001-26-000001"
AMEND = "0000000001-26-000002"
AN = AnnualAnchor("10-K", END, {BASE: ("10-K", POST, END),
                               AMEND: ("10-K/A", date(2026, 4, 1), END)}, OLD)
TAG = "NetCashProvidedByUsedInOperatingActivities"


def fact(**kwargs):
    return dict({"start": "2025-01-01", "end": "2025-12-31", "val": 100, "accn": BASE,
                 "filed": "2026-03-01", "form": "10-K"}, **kwargs)


def inspect(unitrows, *, instant=False):
    return inspect_tag({TAG: {"units": unitrows}}, TAG, anchor=AN, target=END, as_of=AT, instant=instant)


class AnnualLabelTests(unittest.TestCase):
    def test_exact_and_identical_amendment_keep_literal_definition(self):
        x, reasons = inspect({"USD":[fact(), fact(form="10-K/A", accn=AMEND, filed="2026-04-01")]})
        self.assertFalse(reasons)
        self.assertEqual((x["duration_days"], x["form"], x["accounting_definition"]),
                         (365, "10-K/A", "us-gaap:" + TAG))

    def test_real_disagreement_never_choose_newer_record(self):
        x, why = inspect({"USD":[fact(), fact(form="10-K/A", accn=AMEND, filed="2026-04-01", val=101)]})
        self.assertIsNone(x)
        self.assertIn("conflicting_annual_values_or_starts",why)

    def test_specific_reasons_short_segment_currency_wrong_form_end_accession(self):
        x, why = inspect({"USD":[fact(start="2025-10-02"), fact(segment={"a":"b"}),
                                  fact(form="10-Q"), fact(end="2024-12-31"),
                                  fact(accn="0000000001-26-000009")], "CAD":[fact()]})
        self.assertIsNone(x)
        self.assertEqual(set(why), {"duration_days:91", "segment_or_dimensions", "not_usd:CAD",
                                    "not_10k_or_10ka:10-Q", "end_not_latest_completed_fiscal_year",
                                    "not_verified_matching_annual_accession"})

    def test_balance_sheet_is_instant_not_fake_year_duration(self):
        row = fact()
        del row["start"]
        x, _ = inspect({"USD":[row]}, instant=True)
        self.assertIsNotNone(x)
        self.assertIsNone(x["duration_days"])
        self.assertEqual(inspect({"USD":[row]})[1], {"missing_duration":1})

    def test_duration_exact_boundaries(self):
        for start,n,admitted in [("2025-01-16",350,True),("2025-01-17",349,False),
                                 ("2024-12-17",380,True),("2024-12-16",381,False)]:
            with self.subTest(start=start):
                x, _ = inspect({"USD":[fact(start=start)]})
                self.assertEqual(x is not None, admitted)
                if x is not None:
                    self.assertEqual(x["duration_days"],n)

    def test_official_submissions_selects_latest_report_end_not_newest_upload(self):
        import json
        from equity_research.annual_label_review import annual_anchor
        from equity_research.submissions import submissions_url
        from equity_research.transport import Response
        cik="0000000001"
        body={"cik":1,"filings":{"recent":{
          "form":["10-K","10-K/A","10-K"],
          "reportDate":["2025-12-31","2024-12-31","2026-01-02"],
          "filingDate":["2026-03-01","2026-09-01","2026-12-06"],
          "accessionNumber":[BASE,AMEND,"0000000001-26-000009"]}}}
        r=Response(submissions_url(cik),json.dumps(body).encode(),AT)
        x=annual_anchor(r,cik,AT)
        self.assertEqual(x.report_end,END)
        self.assertEqual(x.previous_end,OLD)
        self.assertEqual(set(x.accepted),{BASE,AMEND})
