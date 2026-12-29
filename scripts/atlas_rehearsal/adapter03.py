"""Offline diagnostic. No provider adapter, raw data persistence or orders."""
from .daily import D,I,H,close_utc
from .boundary import LOCK,instant,mature_at
from .train import require
from math import isfinite
from datetime import timedelta


def observed(row):
    """First observation is evidence, never inferred from the delay policy."""
    seen = instant(row.get("first_seen"))
    require(close_utc(row["date"]) + timedelta(minutes=15) < seen, "delay")
    return seen


def check_prefix(rows, i):
    # 22 observations for 21 returns, ending on the prior exchange session.
    require(i >= 22 and [r["date"] for r in rows] == D[i-22:i], "prefix dates")
    require(all(observed(r) < close_utc(D[i]) for r in rows), "future")


def adapt(feed,cut,h,first,fee_bp=10):
    require(h in H and cut in I and I[cut]>=22 and I[cut]+1+h<len(D),'calendar')
    require(type(fee_bp)==int and 0<=fee_bp<=100,'fee')
    bound=min(instant(first),LOCK)
    t=close_utc(cut)
    i=I[cut]
    entry,end=D[i+1],D[i+1+h]
    require(close_utc(end)<bound,'purge')
    require(set(feed)=={'SIM','SPY'},'pair')
    stamps=[]
    def leg(uid):
        rows=iter(feed[uid])
        wealth=1.
        previous=None
        seen=set()
        features=[]
        for d in D[i-22:i] + D[i+1:i+h+2]:
            r=next(rows,None)
            require(r and r['date']==d and r['id']==uid and r['basis']=='synthetic_raw','identity or gap')
            require(r['status']=='open' and r['events_verified'] is True,'unresolved halt/exit/actions')
            known=observed(r)
            px=r['mark']
            require(isfinite(px) and px>0 and close_utc(d)<=known<bound,'bar')
            split=1.;cash=0.
            for kind,value,key,at in r['events']:
                require(key and key not in seen and kind in ('split','cash') and isfinite(value) and value>0,'event')
                seen.add(key)
                known=max(known,instant(at))
                if kind=='split':split*=value
                else:cash+=value
            require(known<bound,'late')
            if d<cut:require(known<t,'future')
            stamps.append(known)
            if previous is not None:
                # Dividends per pre-event share, reinvested at ex-close.
                factor=(split*px+cash)/previous
                require(isfinite(factor) and factor>0,'factor')
                if d<cut:features.append(factor-1)
                if d>entry:wealth*=factor
            previous=px
        require(next(rows,None) is None,'extra')
        cost=fee_bp/10000
        return tuple(features),wealth*(1-cost)/(1+cost)-1
    x,a=leg('SIM')
    y,b=leg('SPY')
    require(mature_at(h,close_utc(end),stamps,bound),'maturity')
    return dict(h=h,cut=cut,entry=entry,end=end,known=max(stamps).isoformat(),
                features=x+y,net=a,benchmark=b,excess=a-b,live=False)

