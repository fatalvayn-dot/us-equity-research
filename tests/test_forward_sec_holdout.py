import unittest
from scripts.us_forward_sec_holdout import compare


def row(symbol, **checks):
    return {"symbol":symbol,"checks":{name:{"state":state} for name,state in checks.items()}}


class HoldoutMetricsTest(unittest.TestCase):
    def test_reference_unknown_is_never_counted_as_a_negative(self):
        actual=[row("X",late_filing="flagged",internal_controls="flagged",trading_halt="clear",
                    share_classes="clear",cycle_peak="clear")]
        seen={"X":row("X",late_filing="flagged",internal_controls="unknown",trading_halt="flagged",
                      share_classes="clear",nonrecurring_items="flagged")["checks"]}
        result=compare(actual,seen)
        all_=result["all"]
        self.assertEqual([all_[k] for k in ("caught","missed","false_positive","true_negative",
                                           "unresolved_negative","unverified_ref_flags")],[1,1,1,1,1,1])
        self.assertEqual(all_["recall"],.5)
        self.assertEqual(all_["false_positive_rate"],.5)
        self.assertEqual(all_["reference_negatives"],3)
        self.assertEqual(result["by_level"]["critical"]["false_positive"],1)
