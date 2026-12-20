"""Research-only IEX metadata audit. No network, training or SIP fallback.

Protocol: freeze a dated subset of the original 2021 Q3 universe before any
query. No replacements. No live pilot or separate strategy sample. The
2022/2023 windows are inherited, never inferred from available observations.
Session maps contain timestamp evidence only. Each event ledger includes
the publication timestamp of the completeness check even for no-event days.
"""
from collections import Counter
from datetime import timedelta
import unittest
from scripts.atlas_five_coverage import windows, sessions, LOCK

KINDS = ('exit', 'split', 'dividend')


def inspect_year(year, roster, public, rows, benchmark):
    if year not in (2022, 2023) or not roster or len(set(roster)) != len(roster):
        raise ValueError('PLAN')
    if not public or public >= sessions(2022)[0].replace(month=1,day=1,hour=0):
        raise ValueError('ROSTER_TIME')
    bound = sessions(2023)[0] if year == 2022 else LOCK
    blocks = windows(year)
    stats = Counter()
    gap = set()
    absent = set()
    dates = set()
    for w in blocks:
        decision = w[21]
        complete = True
        for uid in (*roster, 'SPY'):
            if 'SPY' in roster:
                raise ValueError('BENCHMARK')
            row = (benchmark if uid == 'SPY' else rows).get((uid, decision))
            losses = set()
            if not row or row.get('feed') != 'iex':
                losses.add('no_iex_evidence')
            else:
                for d in w:
                    key = (uid,d)
                    dates.add(key)
                    cutoff = decision if d <= decision else bound
                    if d > decision and row.get('known'):
                        cutoff = min(bound,row['known']+timedelta(microseconds=1))
                    if row.get('identity',{}).get(d) != uid:
                        losses.add('identity')
                    bars = row.get('bars',{})
                    if d not in bars:
                        absent.add(key)
                        losses.add('unknown_day')
                    elif bars[d] is None:
                        gap.add(key)
                        losses.add('empty_day')
                    elif bars[d] < d or (bars[d] > decision if d <= decision else bars[d] >= cutoff):
                        losses.add('bar_time')
                    for kind in KINDS:
                        evidence = row.get(kind,{}).get(d)
                        if not evidence:
                            losses.add(kind+'_unknown')
                        elif any(t is None or t >= cutoff for t in evidence):
                            losses.add(kind+'_late')
                if uid != 'SPY':
                    if not row.get('sec_direct') or not row.get('sec_public') or row['sec_public'] >= decision:
                        losses.add('sec')
                    if row.get('unseen') is not True:
                        losses.add('reuse_unknown')
                    if row.get('costs_fixed') is not True:
                        losses.add('cost')
                elif row.get('total_return') is not True:
                    losses.add('spy_return')
                if not row.get('known') or not w[-1] <= row['known'] < bound:
                    losses.add('immature')
            stats.update(losses)
            if losses:
                complete = False
        stats['complete'] += int(complete)
    return dict(feed='iex',research_only=True,planned=len(blocks),
                unique_checked=len(dates),empty_days=len(gap),unknown_days=len(absent),
                counts=dict(stats),independence_verified=False,selection=False)


class Tests(unittest.TestCase):
    def setUp(self):
        self.public=sessions(2022)[0]-timedelta(days=30)
        self.rows={}
        for w in windows(2023):
            for uid in ('SIM','SPY'):
                self.rows[uid,w[21]]=dict(feed='iex',identity={d:uid for d in w},
                    bars={d:d for d in w},sec_direct=True,sec_public=self.public,
                    unseen=True,costs_fixed=True,total_return=True,known=w[-1],
                    **{k:{d:[d-timedelta(minutes=1)] for d in w} for k in KINDS})

    def audit(self):
        return inspect_year(2023,('SIM',),self.public,self.rows,self.rows)

    def test_blocks(self):
        self.assertEqual(self.audit()['counts']['complete'],20)
        self.assertEqual(self.audit()['unique_checked'],322)
        self.assertRaises(ValueError,inspect_year,2024,('SIM',),self.public,{},{})

    def test_events(self):
        d=windows(2023)[0][21]
        row=self.rows['SIM',d]
        del row['exit'][d]
        row['split'][d]=[d]
        row['dividend'][d]=[d+timedelta(hours=1)]
        c=self.audit()['counts']
        self.assertEqual([c[k] for k in ('exit_unknown','split_late','dividend_late','complete')],[1,1,1,19])

    def test_feed_gap(self):
        w=windows(2023)[0]
        self.rows['SIM',w[21]]['feed']='sip'
        self.rows['SPY',w[21]]['bars'][w[0]]=None
        del self.rows['SPY',w[21]]['bars'][w[1]]
        a=self.audit()
        self.assertEqual((a['empty_days'],a['unknown_days'],a['counts']['no_iex_evidence']),(1,1,1))

    def test_cutoff(self):
        d=windows(2023)[0][21]
        self.rows['SIM',d].update(sec_public=d,known=LOCK,unseen=False)
        c=self.audit()['counts']
        self.assertEqual((c['sec'],c['immature'],c['reuse_unknown']),(1,1,1))


if __name__ == '__main__':
    unittest.main()
