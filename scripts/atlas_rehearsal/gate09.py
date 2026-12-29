"""UTC seconds. One horizon per run. Frozen roster and nonoverlapping windows.
Net strategy and SPY returns include respective costs over the same interval.
Percentile CI resamples entire windows, assuming independent blocks.
Diagnostic only. No authorisation to trade or train."""
from collections import Counter
from statistics import mean
from random import Random
from math import isfinite

def require(ok):
    if not ok:
        raise ValueError('invalid evidence')

def audit(h, windows, rows, asof):
    require(h in (5,21,63,126) and windows and asof < 1704067200)
    pending = {}
    prev = 0
    for decision,entry,end,fit_known,ids in windows:
        require(prev < decision < entry < end <= asof and 0 < fit_known < decision)
        require(ids and len(set(ids))==len(ids))
        pending[decision]=set(ids)
        prev=end
    plan={d:(a,b) for d,a,b,_,_ in windows}
    gaps=Counter()
    scores={d:[] for d in plan}
    for d,s,feature,entry,end,known,net,spy,reason in rows:
        require(d in pending and s in pending[d] and 0<feature<=d and plan[d]==(entry,end))
        pending[d].remove(s)
        if reason:
            require(reason in ('fund_exit','symbol_exit','index_exit','missing','benchmark') and net is None and known is None)
            gaps[reason]+=1
            continue
        require(end<=known<=asof and isfinite(net) and isfinite(spy))
        scores[d].append(net-spy)
    gaps.update(['absent']*sum(map(len,pending.values())))
    result=dict(missing=dict(gaps),paired=sum(map(len,scores.values())),ci95=None)
    if gaps or len(scores)<20:
        return result
    blocks=[mean(v) for v in scores.values()]
    rng=Random(9)
    dist=sorted(mean(rng.choices(blocks,k=len(blocks))) for _ in range(2000))
    return dict(result,delta=mean(blocks),ci95=(dist[49],dist[1949]))
