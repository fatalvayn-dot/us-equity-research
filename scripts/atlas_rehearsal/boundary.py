"""2024-25 sealed before first 2024 entry. No market observations."""
from datetime import date,datetime,time,timezone
from zoneinfo import ZoneInfo
NY=ZoneInfo('America/New_York')
UTC=timezone.utc
LOCK=datetime(2023,12,29,16,0,tzinfo=NY).astimezone(UTC)
def instant(s):
    v=datetime.fromisoformat(s) if isinstance(s,str) else s
    if not isinstance(v,datetime) or v.utcoffset() is None:raise ValueError('AWARE_TIME_REQUIRED')
    return v.astimezone(UTC)
def close_utc(s):
    d=date.fromisoformat(s)
    if d.year not in (2022,2023) or d.weekday()>4:raise ValueError('SESSION')
    early=s in {'2022-11-25','2023-07-03','2023-11-24'}
    return datetime.combine(d,time(13 if early else 16),NY).astimezone(UTC)
def before(h,exit_at,known_at,first_test):
    if type(h)!=int or h not in (5,21,63,126):raise ValueError('HORIZON')
    return instant(exit_at)<=instant(known_at)<min(LOCK,instant(first_test))
def mature_at(h,exit_at,times,first_test):
    # The last required input controls when a label becomes knowable.
    if not times: raise ValueError('MISSING_TIMESTAMP')
    return before(h,exit_at,max(map(instant,times)),first_test)
def embargo(known,first):
    # Date-only availability is conservatively taken at NY day end.
    late=datetime.combine(date.fromisoformat(known),time.max,NY)
    early=datetime.combine(date.fromisoformat(first),time.min,NY)
    return late.astimezone(UTC)<min(LOCK,early.astimezone(UTC))

