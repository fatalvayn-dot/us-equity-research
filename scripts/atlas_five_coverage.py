"""Offline coverage only. No API, account, model, selection or production path.

Pre-register before reading outcomes. Freeze point-in-time identifiers and the
2021 Q3 SEC universe before 2022. No replacements. Develop on 2022, validate
on the first 20 disjoint 2023 five-session windows after 21 warmup sessions.
Do not use for model choice. Non-overlap alone does not prove independence.
The upstream verifier supplies New York sessions, aware evidence timestamps,
historical identity/action coverage and gap-free SIP session masks only.
No prices or provider payloads. Retain the existing E17 lock and rules.
Run directly for synthetic regression tests only.
"""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import unittest

NY = ZoneInfo('America/New_York')
LOCK = datetime(2023, 12, 29, 21, tzinfo=timezone.utc)
HOLIDAYS = set('20220117 20220221 20220415 20220530 20220620 20220704 '
               '20220905 20221124 20221226 20230102 20230116 20230220 '
               '20230407 20230529 20230619 20230704 20230904 20231123 20231225'.split())


def sessions(year):
    days = (date(year, 1, 1) + timedelta(days=i) for i in range(365))
    return tuple(datetime(d.year, d.month, d.day,
                          13 if d.isoformat() in ('2022-11-25','2023-07-03','2023-11-24') else 16,
                          tzinfo=NY)
                 for d in days if d.weekday() < 5 and d.strftime('%Y%m%d') not in HOLIDAYS)


def windows(year):
    days = sessions(year)
    return tuple(days[i-21:i+7] for i in range(21, len(days)-6, 7)
                 if days[i+6] < LOCK)[:20]


def reason(row, issuer, window, boundary):
    cut, end = window[21], window[27]
    if not row:
        return 'absent'
    if row.get('issuer') != issuer or row.get('identity_history') is not True:
        return 'identity'
    if row.get('sip') is not True or not set(window) <= row.get('sessions', set()):
        return 'session_gap'
    if not set(window) <= row.get('spy_sessions', set()):
        return 'spy_gap'
    for key in ('actions_and_exits', 'spy_total_return', 'frozen_costs', 'unseen_labels'):
        if row.get(key) is not True:
            return key
    try:
        if not (row['sec_direct'] is True and row['accepted'] <= row['published']
                <= row['verified'] < cut and row['features_known'] <= cut):
            return 'sec_or_cutoff'
        if not end <= row['label_known'] < boundary:
            return 'immature'
    except (TypeError, KeyError):
        return 'time_evidence'
    return 'paired'


def count(roster, roster_public, rows):
    if (not roster or len(set(roster)) != len(roster) or not roster_public
            or not roster_public < datetime(2022, 1, 1, tzinfo=NY)):
        raise ValueError('ROSTER')
    out = dict(selection=False, live=False, independent_verified=False)
    for year, boundary in ((2022, sessions(2023)[0]), (2023, LOCK)):
        stats = Counter()
        full = 0
        blocks = windows(year)
        for window in blocks:
            codes = [reason(rows.get((uid, window[21])), uid, window, boundary)
                     for uid in roster]
            stats.update(codes)
            full += all(code == 'paired' for code in codes)
        out[year] = dict(planned=len(blocks)*len(roster), complete_blocks=full,
                         counts=dict(stats))
    return out


class Offline(unittest.TestCase):
    def setUp(self):
        self.stamp = datetime(2021, 12, 7, tzinfo=NY)
        self.rows = {}
        for year in (2022, 2023):
            for w in windows(year):
                self.rows['SIM',w[21]] = dict(
                    issuer='SIM', identity_history=True, sip=True, sessions=set(w),
                    spy_sessions=set(w), actions_and_exits=True, spy_total_return=True,
                    frozen_costs=True, unseen_labels=True, sec_direct=True,
                    accepted=self.stamp, published=self.stamp, verified=self.stamp,
                    features_known=w[21], label_known=w[27])

    def summary(self):
        return count(('SIM',), self.stamp, self.rows)

    def test_plan(self):
        self.assertEqual([len(sessions(y)) for y in (2022, 2023)], [251,250])
        self.assertEqual(self.summary()[2023]['complete_blocks'], 20)
        self.assertFalse(self.summary()['selection'])
        self.assertRaises(ValueError, count, ('SIM',), LOCK, self.rows)

    def test_gaps(self):
        for k in ('identity_history','actions_and_exits','spy_sessions','sessions',
                  'sec_direct','unseen_labels','frozen_costs','spy_total_return'):
            row = self.rows['SIM',windows(2023)[0][21]]
            old = row[k]
            row[k] = set() if isinstance(old,set) else False
            self.assertEqual(self.summary()[2023]['complete_blocks'],19)
            row[k] = old

    def test_boundaries(self):
        cut = windows(2023)[0][21]
        self.rows['SIM',cut]['verified'] = cut
        self.rows['SIM',windows(2022)[0][21]]['label_known'] = sessions(2023)[0]
        self.assertEqual(self.summary()[2023]['counts']['sec_or_cutoff'],1)
        self.assertEqual(self.summary()[2022]['counts']['immature'],1)


if __name__ == '__main__':
    unittest.main()
