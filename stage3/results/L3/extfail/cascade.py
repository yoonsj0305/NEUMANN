"""Offline question on known laws (no engine run): if the engine's residual step could use a template other than y(n)-y(n-1), taken from laws
it has already solved, how many more linear laws would come within its window of three lags?
A template is a monic integer factor q(E) of degree 1-3: u(n)=y(n)-c1 y(n-1)-c2 y(n-2)-c3 y(n-3). At most two residual steps, as today.
Conditions kept from the engine: every opened residual is non-negative on the shown terms, at least 8 rows, and the inner law has an executed
witness of at most KMAX operations (default 4, what the engine reaches without help). The 14 judged terms must follow."""
import json,sys,itertools,collections,gzip
import sympy as sp
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from paths import *; import witness as W
from laws import entry
E=sp.symbols('E')
def factors(cf):
    L,c,sk=cf; p=sp.Poly([1]+[-int(z) for z in c],E); return [(tuple(int(z) for z in f.all_coeffs()),m) for f,m in p.factor_list()[1]]
def template(poly): return tuple(-z for z in poly[1:])                         # E^k - c1 E^(k-1) ... -> (c1,..)
def residual(w,t): k=len(t); return [w[j]-sum(c*w[j-1-i] for i,c in enumerate(t)) for j in range(k,len(w))]
def products(fs):
    """monic divisors of degree 1..3"""
    items=[]
    for f,m in fs:
        if f==(1,0): continue
        items+=[f]*m
    out=set()
    for k in range(1,min(4,len(items)+1)):
        for s in itertools.combinations(items,k):
            p=sp.Poly(1,E)
            for f in s: p=p*sp.Poly(list(f),E)
            if 1<=p.degree()<=3: out.add(template(tuple(int(z) for z in p.all_coeffs())))
    return out
CACHE={}
def inner(w,n0,S,seen,kmax):
    """smallest executed linear law with three lags on this table"""
    key=(tuple(w),n0)
    if key not in CACHE:
        X=[(w[j-1],w[j-2],w[j-3],n0+j,1) for j in range(3,len(w))]; y=w[3:]; best=None; got=[]
        for k in range(0,6):
            for s in itertools.combinations(range(5),k):
                if any(set(g)<=set(s) for g in got): continue
                if k==0:
                    if not any(y): got.append(s); best=(0,'0')
                    continue
                q=W.solve([[r[i] for i in s] for r in X],y)
                if q is None or any(z==0 for z in q): continue
                got.append(s)
                if all(z.denominator==1 for z in q):
                    c=[0]*5
                    for i,z in zip(s,q): c[i]=int(z)
                    b=W.smallest(tuple(c),S,seen,w,n0)
                    if b and (best is None or b[0]<best[0]): best=b
        CACHE[key]=best
    b=CACHE[key]; return b if b and b[0]<=kmax else None
def reach(v,off,T,S,seen,kmax=4,shown=16):
    """(templates used, inner size) for the first success with at most two residual steps from the set T"""
    todo=[((),v,off,shown)]; 
    for depth in range(3):
        nxt=[]
        for used,w,n0,sh in todo:
            if len(w[:sh])>=8:
                b=inner(w,n0,S,seen,kmax)
                if b: return used,b[0],b[1]
            if depth<2:
                for t in T:
                    u=residual(w,t)
                    if sh-len(t)>=8 and min(u[:sh-len(t)])>=0 and min(u)>=0: nxt.append((used+(t,),u,n0+len(t),sh-len(t)))
        todo=nxt
    return None
