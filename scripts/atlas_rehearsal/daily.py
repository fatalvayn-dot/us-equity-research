from datetime import date,timedelta
from .boundary import LOCK,close_utc,mature_at
H=(5,21,63,126)
GATES=('independent_channel','daily_rights','derived_output_rights','point_in_time_membership',
       'price_and_volume_coverage','spy_total_return','verified_actions','terminal_cash_and_stock',
       'identity_timeline','as_published_features','exchange_calendar','halt_and_auction','cost_model')
def readiness(review):
    return [k for k in GATES if review.get(k) is not True]
def clock():
    closures=set('20220117 20220221 20220415 20220530 20220620 20220704 20220905 20221124 20221226 20230102 20230116 20230220 20230407 20230529 20230619 20230704 20230904 20231123 20231225'.split())
    out=[]
    for i in range(730):
        d=date(2022,1,1)+timedelta(days=i)
        if d.weekday()<5 and d.strftime('%Y%m%d') not in closures:out.append(d.isoformat())
    return out
D=clock()
I={s:i for i,s in enumerate(D)}
