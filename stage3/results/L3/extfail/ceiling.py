"""One human template on the separation data: linear recurrence of any order, coefficients solved from the 16 shown terms, at least m terms left to check."""
from paths import *
import json; from laws import bm,rat
B=L3; f=json.load(open(B+'sep/sep_fit.json')); t=json.load(open(B+'sep/sep_truth.json')); P=(1<<61)-1
R=load('sep_laws.json'); J={}; R20=set(); R80=set(); ANY=set()
for s in f:
    Z={o['id']:o['judged'] for o in t[s]}
    for o in f[s]: J[o['id']]=(o['fit'],Z[o['id']])
    for r in json.load(open(SEP_RUNS+f'{s}.json'))['runs']:
        for x in r['tasks']:
            if x['p']==J[x['id']][1]:
                ANY.add(x['id']); 
                if r['arm']=='RESET-5' and r['factor']==1: R20.add(x['id'])
                if r['arm']=='RESET-5' and r['factor']==4: R80.add(x['id'])
def lr(v,m):
    L,q=bm([z%P for z in v])
    if 2*L+m>len(v): return None
    q=[rat(z) for z in q]
    if any(z.denominator!=1 for z in q) or any(v[n]!=sum(c*v[n-1-i] for i,c in enumerate(q)) for n in range(L,len(v))): return None
    w=list(v)
    for _ in range(14): w.append(int(sum(c*w[-1-i] for i,c in enumerate(q))))
    return w[len(v):]
for m in (1,2,3,4,6):
    p={a:lr(v,m) for a,(v,z) in J.items()}; ok={a for a in J if p[a]==J[a][1]}; bad={a for a in J if p[a] and p[a]!=J[a][1]}
    print(f'm={m}: right {len(ok)} wrong {len(bad)} new against 20 s {len(ok-R20)}, against 80 s {len(ok-R80)}, against every arm {len(ok-ANY)}; engine right, template not {len(R20-ok)}')
