"""Concept numbers of the widened enumerator: libraries with more than 20 one-hole and 20 two-hole concepts, C program against the plain Python version (term and work, several deadlines).
Uses the candidate lists of the two throwaway worlds only. python3 fe_codes.py <dir of fe_smoke.py>"""
import sys,random
import fe_run as F, abs_enum_wide as E, abs_lang as L
from nsub import supply
d=sys.argv[1]; r=random.Random(7); C=[]; seen=set()
for w in ('Z1','Z2'):
    for c in F.con(F.rd(f'{d}/{w}_start.json')['pool']):
        k=L.PROBE.raw(c['body'])
        if k not in seen: seen.add(k); C.append(c)
one=[c for c in C if c['arity']==1]; two=[c for c in C if c['arity']==2]; P=F.rd(f'{d}/Z1_fit.json')['learn']+F.rd(f'{d}/Z2_fit.json')['learn']; ok=m=0; sizes=[]; used=0
for j in range(6):
    a,b=((8,8),(21,3),(3,21),(24,24),(26,20),(20,26))[j]; l=L.Lang(r.sample(one,min(a,len(one)))+r.sample(two,min(b,len(two)))); sizes.append(l.counts())
    for o in r.sample(P,12):
        tab={o['offset']+i:v for i,v in enumerate(o['fit'])}; xs,ys,base=supply.observed(tab)
        for mode in (0.002,0.01,1,2):
            cx=[E.context(mode if mode<1 else 1) for _ in range(2)]
            for c in cx: c.lang=l; c.apps[0]=0
            E.MEMO.clear(); q=[fn(base,ys,c,20*mode if mode<1 else 1e9,None if mode<1 else mode) for fn,c in ((E.enum_first,cx[0]),(E.plain,cx[1]))]; m+=1; ok+=q[0]==q[1] and cx[0].apps[0]==cx[1].apps[0]; used+=q[0] is not None and mode>=1
print('one-hole',len(one),'two-hole',len(two),'libraries',sizes,'C = Python',[ok,m],'with a term found',used); assert ok==m
