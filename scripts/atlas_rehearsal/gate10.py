from math import comb
from statistics import mean
H=(5,21,63,126)
def adjusted(w,n):
    return min(1,24*sum(comb(n,i) for i in range(w,n+1))/2**n)

def screen(h,plan,data):
    # Frozen plan keys are (decision session ordinal, security ID)
    if h not in H or not plan or set(plan)!=set(data):
        raise ValueError('coverage')
    days=sorted({d for d,s in plan})
    if any(b-a<=h for a,b in zip(days,days[1:])):
        raise ValueError('overlap')
    blocks={d:[] for d in days}
    for k in plan:
        y,m,a,b=data[k]
        if any(type(x)!=bool for x in data[k]):
            raise ValueError('missing')
        blocks[k[0]].append((y,m,a,b,True,False))
    n=len(days)
    out=dict(blocks=n,verified_independent=0,accepted=False,tests={})
    for i in [2,3]:
        for j in [1,4,5]:
            diff=[mean(int(r[i]==r[0])-int(r[j]==r[0]) for r in rows) for rows in blocks.values()]
            p=adjusted(sum(x>0 for x in diff),n)
            varied=all(len({r[c] for r in data.values()})==2 for c in [0,i])
            out['tests'][i,j]=n>=20 and varied and p<=.05 and mean(diff)>=.02
    out['screen']=[i for i in [2,3] if all(out['tests'][i,j] for j in [1,4,5])]
    return out
