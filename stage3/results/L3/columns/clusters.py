"""Used data: how many failures hang on one column? Failed problems of one stream are joined when one is a term of <=2 operations of the other at the same n on all 30 terms (rel.json, both directions of use counted once)."""
import json,collections,sys
sys.argv=['x']
from chains import F,holds
rel=json.load(__import__('gzip').open('rel.json.gz','rt')); R20=set()
for l in open('targets.txt'):
    p=l.split()
    if len(p)>3 and p[2]=='1': R20.add(p[0])
for s in rel:
    ids=rel[s]['ids']; fail=[a for a in ids if a not in R20]; par={a:a for a in fail}
    def root(a):
        while par[a]!=a: a=par[a]
        return a
    dep=set(); from_solved=set()
    for r in rel[s]['rel']:
        if len(r)<4: continue
        a,b=ids[int(r[0])],ids[int(r[1])]
        if b in R20 or b not in par: continue
        if F[a][1]==F[b][1] or not holds(a,b,r[3]): continue
        if a in par: par[root(b)]=root(a); dep.add(b)
        else: from_solved.add(b)
    c=collections.Counter(root(a) for a in fail); z=collections.Counter(c.values())
    print(s,'failed',len(fail),'groups',len(c),'in groups of two or more',sum(k*v for k,v in z.items() if k>1),'largest',max(c.values()),'sizes',sorted(z.items()),'also a term of a solved law',len(from_solved))
