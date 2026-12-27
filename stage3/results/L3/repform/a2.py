# characteristic polynomials: what is left after the factors (E-1) that n itself absorbs, and does it split into parts of order <=3?
import json,gzip,collections,sys
from sympy import Poly, symbols, factor_list, Rational
E=symbols("E"); H="/home/claude/neumann/stage3/results/L3/extfail/"
L=json.load(gzip.open(H+"laws.json.gz")); S=json.load(gzip.open(H+"sep_laws.json.gz")); D={}
for d in (S,L):
    for a,r in d.items():
        if r.get("cfin"): D[a]=(r["cfin"],r["N"])
def fac(c):
    o,k,sk=c
    if o==0: return 0,[],1
    p=Poly([1]+[-Rational(x) for x in k],E); f=factor_list(p)[1]; a=0; Q=[]
    for g,m in f:
        if g==Poly(E-1,E): a=m
        elif g==Poly(E,E): pass
        else: Q.append((g.degree(),m,str(g.as_expr())))
    return a,sorted(Q),sum(d*m for d,m,_ in Q)
R={a:fac(c) for a,(c,N) in D.items()}
json.dump(R,open("factors.json","w"))
print("sequences with constant-coefficient recurrence",len(R))
q=collections.Counter(); ir=collections.Counter()
for a,(k,Q,_) in R.items():
    d=sum(x*m for x,m,_ in Q); q[min(d,13)]+=1
    if d>=4: ir[max(x for x,m,_ in Q)]+=1
print("order left after (E-1) factors",sorted(q.items())); print("among those >=4: largest irreducible part",sorted(ir.items()))
LO=json.load(open("layer_only.json"))
for k in LO:
    c=collections.Counter()
    for e in LO[k]:
        a=e[0]
        if a in R: c[min(4,sum(x*m for x,m,_ in R[a][1]))]+=1
        else: c["not C-finite or unknown"]+=1
    print("only on a difference table,",k,dict(c))
