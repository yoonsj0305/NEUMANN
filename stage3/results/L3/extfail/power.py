"""How large would the proposed test have to be? From used data only: the engine for a short time on the problem itself, then the same short time on each transformed table
(a table counts as solved when its law has at most 3 operations, which the engine finds in 1 s in 98% of the cases), against the engine for 20 s on the problem itself."""
import json,math,random
from paths import *
R=load('fast3.json'); t=json.load(open(L3+'sep/sep_truth.json')); J={}; E={}; W={}
for s in t:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        if r['arm']=='RESET-5':
            for x in r['tasks']:
                (E if x['p']==J[x['id']] else W).setdefault(r['factor'],set()).add(x['id']) if x['p'] is not None else None
print('engine alone, factor: right, wrong',{k:(len(E[k]),len(W.get(k,()))) for k in sorted(E)})
lo=min(E)
def tail(n,a,b):                                    # power of the one-sided sign test at 2.5% with n problems, win rate a, loss rate b (simulation)
    rng=random.Random(1); hit=0
    for _ in range(400):
        w=sum(rng.random()<a for _ in range(n)); l=sum(rng.random()<b for _ in range(n)); m=w+l
        hit+= m>0 and sum(math.comb(m,k) for k in range(w,m+1))/2**m<0.025
    return hit/400
for name in ('unlearned <=2 | greedy','learned | greedy'):
    for cap in (5,10,20):
        T={a for a,(ok,o,u) in R[name].items() if ok and o<=cap}; B={a for a,(ok,o,u) in R[name].items() if ok is False and o<=cap}
        U=E[lo]|(T-W.get(lo,set())); win,loss=len(U-E[1]),len(E[1]-U)
        print(f'{name}, up to {cap} tables: {len(U)} against {len(E[1])} at 20 s; gained {win}, lost {loss}; power at n=1000/1500/2000:',*[tail(n,win/len(J),loss/len(J)) for n in (1000,1500,2000)])
