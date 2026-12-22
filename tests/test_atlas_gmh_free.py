import json
import subprocess
import sys
import unittest
from datetime import timedelta
from unittest.mock import patch

from scripts.atlas_rehearsal import gmh_free as g


class FreeAccount(unittest.TestCase):
    def test_entry(self):
        result = subprocess.run([sys.executable, "-B", "-m", "scripts.atlas_rehearsal",
                                 "--gmh-plan"], text=True, capture_output=True, check=True)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["calendar_sessions"], 501)
        self.assertEqual(plan["checked"], 52)
        self.assertEqual(plan["daily_actions"]["total"], 41600)
        self.assertEqual(plan["with_marks"]["total"], 67600)
        self.assertFalse(plan["with_20_full_refreshes"]["within_budget"])
        self.assertFalse(plan["training"] or plan["client_enabled"] or plan["real_coverage"])
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            self.assertEqual(g.rehearse(), plan)

    def test_free_limits(self):
        self.assertEqual(g.page_cost(0, "actions"), 0)
        self.assertEqual(g.page_cost(1, "actions"), 1000)
        self.assertEqual(g.page_cost(1001, "actions"), 1100)
        self.assertEqual(g.page_cost(501, "1d"), 600)
        self.assertFalse(g.plan(501, 41599)["within_budget"])
        self.assertFalse(g.can_request("actions", 2, 0, 200))
        self.assertTrue(g.can_request("actions", 3, 1, 200))
        self.assertFalse(g.can_request("1d", 1, 2, 200))
        for code in (402, 429):
            self.assertFalse(g.can_request("1d", 10, 0, code))

    def test_no_implicit_account(self):
        account = dict(login="github", free_only=True, paid_bars=0, min_interval="1h",
                       private_binding=True, account_verified=True, terms_verified=True,
                       purpose="private-research", free_remaining=41600)
        g.check_account(account, 41600)
        for change in [dict(login="email"), dict(free_remaining=41599), dict(paid_bars=1),
                       dict(private_binding=False), dict(account_verified=False)]:
            with self.assertRaises(ValueError):
                g.check_account({**account, **change}, 41600)

    def test_no_substitute(self):
        key, daily, auction, cut, sec = g.sample(0)
        for kind, row in [("1d", auction), ("auction-close", daily),
                          ("auction-close", dict(auction, rows=0)),
                          ("auction-close", dict(auction, venue="other")),
                          ("auction-close", dict(auction, published=daily["published"])),
                          ("auction-close", dict(auction, printed_at=cut))]:
            with self.assertRaises(ValueError):
                g.check_session(kind, key, row, cut, sec)

    def test_as_known(self):
        key, bar, _, cut, sec = g.sample(1)
        for change in [dict(adjust="all"), dict(cursor="next"), dict(source="iex"),
                       dict(corrections=dict(bar["corrections"], observed=cut)),
                       dict(actions=dict(bar["actions"], verified=False)),
                       dict(identity=dict(bar["identity"], key=g.sample(2)[0])),
                       dict(as_published=False), dict(gap_fill=True), dict(exit_unresolved=True),
                       dict(observed=cut)]:
            with self.assertRaises(ValueError):
                g.check_session("1d", key, dict(bar, **change), cut, sec)
        for limit in (g.close_utc(key[2]), bar["observed"], g.LOCK+timedelta(seconds=1)):
            with self.assertRaises(ValueError):
                g.check_session("1d", key, bar, limit, sec)
        for wrong in [(*sec[:3], "v2"), (sec[0], sec[1], {}, "v1"), g.sample(2)[-1]]:
            with self.assertRaises(ValueError):
                g.check_session("1d", key, bar, cut, wrong)
