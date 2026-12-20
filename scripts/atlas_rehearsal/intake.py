from .adapter03 import adapt,D,H,LOCK,close_utc,instant
from datetime import datetime,timezone
from re import fullmatch

FIELDS=('account_feed','historical_training','private_cloud_ram_only','retain_derived_model')
# No approved real scopes. Fixture is restricted to the offline test suite.
def intake(scope,proof,loader,h,registry,*,i=20,prefix=False):
    def receipt(reason,calls=0):
        return dict(code=reason,fixture_reads=calls,external_calls=0,authorized=False)
    if scope!=('fixture','simulation','pre2024') or h not in H:
        return receipt('SCOPE')
    for key in FIELDS:
        item=proof.get(key) if isinstance(proof,dict) else None
        if not (isinstance(item,dict) and item.get('scope')==scope and
                item.get('allowed') is True and item.get('purpose')==key and
                item.get('document')=='fixture-'+key):
            return receipt('DENY_'+key)
    try:
        feed=loader()
        for uid in ('SIM','SPY'):
            for row in feed[uid]:
                d=row['date']
                if row.get('source')!=scope[1]:return receipt('SOURCE',1)
                match=registry.get((uid,d))
                if not match or not all(match) or match[:2]!=(row.get('issuer'),row.get('ticker')):
                    return receipt('IDENTITY',1)
                if instant(match[2])>close_utc(d):return receipt('LATE_MAPPING',1)
        if prefix:
            if set(feed)!={'SIM','SPY'} or i<21 or close_utc(D[i])>=LOCK:
                return receipt('WINDOW',1)
            for rows in feed.values():
                if [r['date'] for r in rows]!=list(D[i-21:i+1]) or any(
                    instant(r['known'])!=close_utc(r['date']) or r['events'] or
                    r['events_verified'] is not True or r['status']!='open' or
                    r['basis']!='synthetic_raw' for r in rows):
                    return receipt('PREFIX',1)
            return receipt('PREFIX_ONLY',1)
        result=adapt(feed,D[i],h,LOCK)
        if result['end']!=D[i+1+h] or result['entry']!=D[i+1]:
            return receipt('LABEL',1)
    except Exception:
        return receipt('TECHNICAL_REJECT',1)
    return receipt('FIXTURE_ONLY',1)
