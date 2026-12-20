from .intake import *
from .sec12 import Version,select
from .gate09 import audit
from .gate10 import screen
from .boundary import before
from math import sin
from datetime import timedelta
from hashlib import sha256
from unittest.mock import Mock
from .train import require
S=('fixture','simulation','pre2024')
P={k:dict(scope=S,allowed=True,purpose=k,document='fixture-'+k) for k in FIELDS}
def t(i):return close_utc(D[i])
def ts(i):return int(t(i).timestamp())
def read(i,prefix):
    f,m={},{}
    def memory():
        for u in ('SIM','SPY'):
            f[u]=[]
            for j in (range(i-21,i+1) if prefix else range(i-20,i+7)):
                m[u,D[j]]=(u+'Co',u,t(j))
                f[u].append(dict(id=u,date=D[j],known=t(j),source=S[1],issuer=u+'Co',
                    ticker=u,status='open',events=[],events_verified=True,basis='synthetic_raw',
                    mark=100+sin(j/(4 if u=='SIM' else 7))))
        return f
    status=intake(S,P,memory,5,m,i=i,prefix=prefix)
    require(status['code']==('PREFIX_ONLY' if prefix else 'FIXTURE_ONLY'),'intake')
    return f
K=('SIM','prior','feature','unit','scope')
def features(i,late=False,reader=read):
    a,b=Version(K,'A','',t(0)),Version(K,'B','A',t(100))
    first=t(i)+timedelta(minutes=16) if late else t(1)
    decision=t(i)+timedelta(minutes=16)
    v=select(K,decision,[a,b],{'A':(a,first,first,'proofA'),'B':(b,t(101),t(101),'proofB')})
    require(v is not None,'publication')
    rows=reader(i,True)['SIM']
    require(all(instant(r["known"])+timedelta(minutes=15)<decision for r in rows),"DELAY")
    return (rows[-1]['mark']/rows[0]['mark']-1,v=='B')
def result(i,bound):
    r=adapt(read(i,False),D[i],5,bound)
    r['known']=(instant(r['known'])+timedelta(minutes=16)).isoformat()
    require(before(5,t(i+6),r['known'],bound),'purge')
    return r
def digest(x):return sha256(repr(x).encode()).hexdigest()
def reveal(frozen,seal,reader):
    require(digest(frozen)==seal,'tamper')
    return reader(frozen[0],LOCK)
def negative(fn,spy):
    try:fn()
    except ValueError:spy.assert_not_called()
    else:raise AssertionError


def exercise(fit):
    spy=Mock()
    negative(lambda:features(30,True,spy),spy)
    negative(lambda:reveal((31,),digest((30,)),spy),spy)
    train=range(30,170,7)
    test=range(180,320,7)
    X=[features(i) for i in train]
    past=[result(i,t(test[0])) for i in train]
    known=max(int(instant(r['known']).timestamp()) for r in past)
    Y=[r['net']>0 for r in past]
    models=[]
    if fit:
        from sklearn.linear_model import LogisticRegression
        from sklearn.tree import DecisionTreeClassifier
        models=[LogisticRegression(),DecisionTreeClassifier(max_depth=2,random_state=0)]
        for model in models:model.fit(X,Y)
    plan={(i,'SIM') for i in test}
    rows=[];windows=[];data={}
    for i in test:
        x=features(i)
        frozen=(i,'SIM',x[0]>0,True,False,*(bool(m.predict([x])[0]) for m in models))
        seal=digest(frozen)
        r=reveal(frozen,seal,result)
        windows.append((ts(i)+960,ts(i+1),ts(i+6),known,['SIM']))
        rows.append((ts(i)+960,'SIM',ts(i)+960,ts(i+1),ts(i+6),int(instant(r['known']).timestamp()),r['net'],r['benchmark'],None))
        data[i,'SIM']=(r['net']>0,frozen[2],*frozen[-2:])
    a=audit(5,windows,rows,ts(321))
    if not fit:
        require(a['paired']==20 and not a['missing'],'benchmark')
        return dict(mature=len(past),paired=a['paired'],synthetic_fit=False)
    b=screen(5,plan,data)
    require(a['paired']==b['blocks']==20 and not a['missing'] and a['ci95'] is not None and not b['accepted'],'audit')
    return dict(mature=len(past),paired=a["paired"],synthetic_fit=True)
