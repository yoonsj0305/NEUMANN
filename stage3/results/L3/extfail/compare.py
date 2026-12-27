"""Learned templates against unlearned ones at equal numbers of opened tables (fast2.json, made by fast2.py). Counts are problems the engine did not solve at 20 s."""
import json,collections
from paths import *
R=load('fast2.json'); X=load('sep_laws.json'); t=json.load(open(L3+'sep/sep_truth.json')); J={}; R20=set(); ANY=set()
for s in t:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        for x in r['tasks']:
            if x['p']==J[x['id']]:
                ANY.add(x['id'])
                if r['arm']=='RESET-5' and r['factor']==1: R20.add(x['id'])
hard={a for a in J if X[a]['cfin'] and not X[a]['laws']}; write={a for a in J if X[a]['laws']}
def at(n,c): return {a for a,(ok,o,u) in R[n].items() if ok and o<=c}, sum(ok is False and o<=c for ok,o,u in R[n].values()), sum(min(o,c) for ok,o,u in R[n].values())/len(J)
print('problems',len(J),'| engine at 20 s',len(R20),'| more than three lags',len(hard),'of these unsolved',len(hard-R20))
for c in (5,10,30,100):
    A=at('learned',c)[0]-R20
    for n in R:
        s,w,z=at(n,c); N=s-R20
        print(f'at most {c} tables | {n}: new {len(N)} = writable {len(N&write)} + more than three lags {len(N&hard)} + other {len(N-write-hard)}; wrong {w}; tables per problem {z:.1f}'+('' if n=='learned' else f'; only learned {len(A-N)}, only this {len(N-A)}; within more than three lags {len((A-N)&hard)} against {len((N-A)&hard)}'))
print('templates in the learned gain at 10 tables',collections.Counter(tuple(u) for a in sorted(at('learned',10)[0]-R20) for u in R['learned'][a][2]).most_common())
print('steps used',collections.Counter(tuple(map(tuple,R['learned'][a][2])) for a in sorted(at('learned',10)[0]-R20)).most_common(12))
