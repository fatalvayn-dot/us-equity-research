from datetime import date
import unittest
from scripts.us_exclusion_review import next_review, review_queue


class ExclusionReview(unittest.TestCase):
    def setUp(self):
        self.record = {"symbol": "TEST", "issuer_id": "0000000001",
                       "last_confirmed_on": "2026-12-03", "review_due_on": "2027-06-03",
                       "reason": "prohibited_activity_confirmed", "source_url": "https://example.com/source"}

    def test_month_end_in_leap_and_nonleap_year(self):
        self.assertEqual(next_review(date(2027, 8, 31)), date(2028, 2, 29))
        self.assertEqual(next_review(date(2026, 8, 31)), date(2027, 2, 28))

    def test_six_calendar_months_and_early_explicit_review(self):
        registry = {"exclusions": [self.record]}
        self.assertEqual(review_queue(registry, date(2027, 6, 2)), [])
        self.assertEqual(review_queue(registry, date(2027, 6, 3))[0]["trigger"], "six_calendar_months")
        row = review_queue(registry, date(2027, 1, 1), ["TEST"])[0]
        self.assertFalse(row["eligible_to_score"])
        self.assertEqual(row["trigger"], "explicit_request")

    def test_missing_data_cannot_be_permanent(self):
        with self.assertRaises(ValueError):
            review_queue({"exclusions": [dict(self.record, reason="missing_data")]}, date(2027, 6, 3))
