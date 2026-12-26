"""The failures whose law fits in three lags after at most two differences (9 and 97): is the term really executable in the engine's language, whatever its length?"""
import json,sys
from linear import *
from solved import RES
W_=load('witness.json'); X=load('laws.json'); S=load('sep_laws.json'); t=json.load(open(L3+'sep/sep_truth.json')); J={}; R20=set()
for s in t:
    for o in t[s]: J[o['id']]=o['judged']
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        if r['arm']=='RESET-5' and r['factor']==1: R20|={x['id'] for x in r['tasks'] if x['p']==J[x['id']]}
def works(v,off,laws):
    best=None
    for d,c in laws:
        w=v
        for _ in range(d): w=[b-a for a,b in zip(w,w[1:])]
        if min(w[:16])<0: continue
        T=affine(c[:4],['r1','r2','r3','x'],c[4]); n=0
        for j in range(3,len(w)):
            try: q=ev(T,{'x':off+d+j,'r1':w[j-1],'r2':w[j-2],'r3':w[j-3]})
            except (Big,KeyError): break
            if q!=w[j]: n=-1; break
            n+=1
        if n>=min(20,len(w)-3) and (best is None or ops(T)<best): best=ops(T)
    return best
for name,I,L_ in (('ABS',[a for a in X if X[a]['side']=='eval' and W_[a]['laws'] and a not in RES],lambda a:W_[a]['laws']),('separation',[a for a in J if S[a]['laws'] and a not in R20],lambda a:S[a]['laws'])):
    r={a:works(entry(a)['v'][:30],entry(a)['off'],L_(a)) for a in I}; k=[x for x in r.values() if x is not None]
    print(name,'failures within three lags',len(I),'executed terms',len(k),'operations min, median, max',min(k),sorted(k)[len(k)//2],max(k),'not executed',[a for a in r if r[a] is None])
