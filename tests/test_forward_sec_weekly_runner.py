from datetime import date
from unittest.mock import patch
import unittest

from scripts.us_forward_sec_weekly_runner import scan_issuer_rows, load_request


class WeeklyBridge(unittest.TestCase):
    def test_scanner_receives_only_identity_and_matching_cutoff(self):
        cutoff=date(2026,12,12)
        row={"symbol":"X","issuer_id":"0000000123"}
        with patch("scripts.us_forward_sec_weekly_runner.check_company",return_value=({"cycle_peak":{"state":"unknown"}},[],None)) as check:
            result=scan_issuer_rows([row],cutoff,"sec","html")
            check.assert_called_once_with(row,"sec","html",as_of=cutoff)
        self.assertEqual(result,{"X":{"cycle_peak":{"state":"unknown"}}})

    def test_separate_added_request_and_checked_git_head(self):
        from scripts.us_forward_sec_weekly_runner import REQUEST_ROOT
        head="a"*40
        request=f"{REQUEST_ROOT}/2026-12-07.json"
        body=b'{"schema":"sec-risk-weekly-request-v1","week":"2026-12-07","seal_commit":"prior"}'
        with patch("scripts.us_forward_sec_weekly_runner.git",side_effect=[(head+"\n").encode(),(request+"\n").encode(),body]):
            self.assertEqual(load_request(head),("2026-12-07","prior"))
        with patch("scripts.us_forward_sec_weekly_runner.git",side_effect=[b"different\n"]):
            with self.assertRaises(ValueError):
                load_request(head)
