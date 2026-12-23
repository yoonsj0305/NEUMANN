import json,sys,os
sys.path.insert(0,'../extfail')
from laws import entry; from paths import *
B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json'))
R20=set(); ANY=set(); J={}
for s in f:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        for x in r['tasks']:
            if x['p']==J[x['id']]:
                ANY.add(x['id'])
                if r['arm']=='RESET-5' and r['factor']==1: R20.add(x['id'])
X=__import__('gzip'); SL=json.load(X.open(B+'extfail/sep_laws.json.gz','rt'))
M=10**15
with open('known.txt','w') as g:                      # solved laws, extended by their recurrence where there is one
    ids=sorted(R20); print(len(ids),file=g)
    for a in ids:
        e=entry(a); v=e['v'][:]; c=SL[a]['cfin']
        if c and not any('/' in z for z in c[1]):
            q=[int(z) for z in c[1]]
            while len(v)<4000 and v[-1]<=M and q: v.append(sum(k*v[-1-i] for i,k in enumerate(q)))
        v=[z if 0<=z<=M else -1 for z in v]; print(a,e['off'],len(v),*v,file=g)
with open('targets.txt','w') as g:
    T=[(o['id'],o['offset'],o['fit']+J[o['id']]) for s in f for o in f[s]]; print(len(T),file=g)
    for a,o,v in T: print(a,o,int(a in R20),int(a in ANY),*[z if 0<=z<=M else -1 for z in v],file=g)
print(len(R20),len(T))
