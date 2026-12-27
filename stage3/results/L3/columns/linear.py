"""The external problems whose law is a linear recurrence that needs more than three lags (112 of ABS, 443 of the separation test): proofs, not searches.
For each one, from its characteristic polynomial over Z (computed from the listed OEIS terms):
  closed    all roots are 0 or roots of unity, so the law is a quasi-polynomial: a finite term in x alone over the engine's operations is built and executed
  cascade   all irreducible factors have degree <= 3: columns c1 -> c2 -> ... -> y, each y(n) = lags up to 3 of itself + the previous column at the same n
            (the form T[term, z] the engine already has), kept only if every column is non-negative on all listed terms; executed
  proof     an irreducible factor of degree >= 4: no affine system of columns with at most three lags each, of any size or depth, produces it (the
            annihilator of such a system divides a product of polynomials of degree <= 3)
  address   lags obtained by composing references (r1 of r1 ...): the direct recurrence, executed
Execution uses the engine's operations with its bound on every node (terms after the bound is reached are not compared, at least 30 terms must be)."""
import sys,json,os,itertools,collections,math
from fractions import Fraction as Fr
import sympy as sp
sys.path.insert(0,'../extfail'); sys.path.insert(0,'../../..')
from paths import *; from laws import entry
from nsub.sem import NatAR58
sem=NatAR58(); U,B=sem.U,sem.B; E=sp.symbols('E')
class Big(Exception): pass
def ev(t,env):
    if isinstance(t,str): return env[t]
    v=U[t[0]](ev(t[1],env)) if len(t)==2 else B[t[0]](ev(t[1],env),ev(t[2],env))
    if v is None: raise ZeroDivisionError
    if v>10**15: raise Big
    return v
def ops(t): return 0 if isinstance(t,str) else 1+sum(ops(c) for c in t[1:])
def const(n):
    t=('sub','x','x')
    for b in (bin(n)[2:] if n else ''):
        if t!=('sub','x','x'): t=('dbl',t)
        if b=='1': t=('inc',t)
    return t
def times(k,t): return t if k==1 else ('dbl',t) if k==2 else ('mul',const(k),t)
def add(ts): 
    r=None
    for z in ts: r=z if r is None else ('add',r,z)
    return r
def affine(cs,names,c0=0):                                 # integer combination, positive part minus negative part
    p=[times(c,n) for c,n in zip(cs,names) if c>0]+([const(c0)] if c0>0 else []); m=[times(-c,n) for c,n in zip(cs,names) if c<0]+([const(-c0)] if c0<0 else [])
    P=add(p) or const(0); return ('sub',P,add(m)) if m else P
def cyclo(f):                                              # order of the root of unity or None
    d=sp.Poly(f,E).degree()
    for m in range(1,6*d*d+13):
        if sp.totient(m)==d and sp.Poly(sp.cyclotomic_poly(m,E),E)==sp.Poly(f,E): return m
    return None
def closed(v,off,skip,fs):
    """quasi-polynomial of period m: y = sum_j [x mod m = j] P_j(x) / D, P_j of degree < number of repetitions; Horner form with the sign split"""
    m=1; deg=1
    for f,k in fs:
        c=cyclo(f); m=m*c//math.gcd(m,c); deg=max(deg,k)
    if m*deg>len(v)-skip-4: return None
    parts=[]; D=1; P={}
    for j in range(m):
        pts=[(off+i,v[i]) for i in range(skip,len(v)) if (off+i)%m==j]
        if len(pts)<deg+1: return None
        x=sp.symbols('x'); q=sp.Poly(sp.interpolate(pts[:deg],x) if deg>1 else sp.Integer(pts[0][1]),x); cs=[Fr(int(c.p),int(c.q)) for c in q.all_coeffs()][::-1]
        if any(sum(c*n**i for i,c in enumerate(cs))!=y for n,y in pts): return None
        P[j]=cs
        for c in cs: D=D*c.denominator//math.gcd(D,c.denominator)
    def poly(cs):
        def hor(z):
            z=list(z)
            while z and z[-1]==0: z.pop()
            if not z: return None
            r=const(z[-1])
            for c in reversed(z[:-1]): r=('mul',r,'x'); r=('add',r,const(c)) if c else r
            return r
        a=[int(c*D) for c in cs]; p,n=hor([max(c,0) for c in a]),hor([max(-c,0) for c in a]); return p and (('sub',p,n) if n else p)
    if len({tuple(c) for c in P.values()})==1: t=poly(P[0])
    else:
        r=('mod','x',const(m)); one=const(1); ts=[]
        for j in range(m):
            q=poly(P[j]); d=r if j==0 else ('add',('sub',r,const(j)),('sub',const(j),r))
            if q: ts.append(('mul',('sub',one,d),q))
        t=add(ts) or const(0)
    return t if D==1 else ('div',t,const(D))
def check_closed(t,v,off,skip):
    n=0
    for i in range(skip,len(v)):
        try: z=ev(t,{'x':off+i})
        except Big: break
        if z!=v[i]: return 0
        n+=1
    return n
def cascade(v,skip,fs):
    fl=[f for f,k in fs for _ in range(k)]; w=v[skip:]
    # group small factors together so that few columns are needed, degree <= 3 per group
    polys=[sp.Poly(f,E) for f in fl]; best=None; tried=set()
    def groups(ps):
        if not ps: yield []; return
        a,rest=ps[0],ps[1:]
        for k in range(0,3):
            for s in itertools.combinations(range(len(rest)),k):
                g=a
                for i in s: g=g*rest[i]
                if g.degree()<=3:
                    for r in groups([rest[i] for i in range(len(rest)) if i not in s]): yield [g]+r
    lim=0
    for gs in groups(polys):
        key=tuple(sorted(str(g.all_coeffs()) for g in gs))
        if key in tried: continue
        tried.add(key)
        for o in itertools.permutations(gs):
            lim+=1
            if lim>3000: return None
            cols=[w]; ok=True                               # from y down: apply the last factor, then the one before ...
            for g in reversed(o[1:]):
                c=[int(z) for z in g.all_coeffs()]; u=cols[-1]; k=len(c)-1; u=[sum(c[i]*u[n-i] for i in range(k+1)) for n in range(k,len(u))]
                if len(u)<6 or min(u)<0: ok=False; break
                cols.append(u)
            if not ok: continue
            cols=cols[::-1]; terms=[]; good=True; n_ok=99
            for q,g in enumerate(o):
                c=[-int(z) for z in g.all_coeffs()][1:]; k=len(c); y=cols[q]; z=cols[q-1] if q else None; T=affine(c+([1] if q else []),['r1','r2','r3'][:k]+(['z'] if q else [])); done=0
                sh=len(y)-len(z) if q else 0
                for n in range(k,len(y)):
                    try: r=ev(T,{'x':1,**{f'r{i+1}':y[n-1-i] for i in range(k)},'z':z[n-sh] if q else 0})
                    except Big: break
                    if r!=y[n]: good=False; break
                    done+=1
                terms.append(T); n_ok=min(n_ok,done)
                if not good: break
            if good and n_ok>=5: return terms,n_ok
    return None
def address(v,skip,c):
    w=v[skip:]; L=len(c); t=affine(c,[f'r{i+1}' for i in range(L)]); n=0
    for i in range(L,len(w)):
        try: z=ev(t,{'x':1,**{f'r{j+1}':w[i-1-j] for j in range(L)}})
        except Big: break
        if z!=w[i]: return None
        n+=1
    return t,n,L
if __name__=='__main__':
    from multiprocessing import Pool
    def job(a):
        i,c=a; e=entry(i); L,cs,skip=c
        if any('/' in x for x in cs): return i,{'not_integral':L}     # Fatou: an integer sequence with a linear recurrence has a minimal one over Z, so this fit is an accident of the listed terms
        cs=[int(x) for x in cs]; p=sp.Poly([1]+[-x for x in cs],E); fs=[(f.as_expr(),k) for f,k in p.factor_list()[1]]; r={'order':L}
        z=[k for f,k in fs if f==E]; fs=[(f,k) for f,k in fs if f!=E]; skip+=sum(z)
        degs=[sp.Poly(f,E).degree() for f,k in fs]; cyc=[cyclo(f) for f,k in fs]; r['degrees']=degs; r['cyclotomic']=[c for c in cyc]
        ad=address(e['v'],skip-sum(z),cs); r['address']=ad and [ops(ad[0])+sum(range(ad[2])),ad[1]]
        if all(cyc):
            t=closed(e['v'],e['off'],skip,fs)
            if t: r['closed']=[ops(t),check_closed(t,e['v'],e['off'],skip),len(e['v'])-skip]
        if max(degs,default=1)<=3:
            q=cascade(e['v'],skip,fs)
            if q: r['cascade']=[len(q[0]),sum(ops(t) for t in q[0]),q[1]]
        r['proof']=max(degs,default=1)>=4
        return i,r
    X=load('laws.json'); Wt=load('witness.json'); S=load('sep_laws.json'); sep={o['id'] for q in json.load(open(L3+'sep/sep_fit.json')).values() for o in q}
    J=[(a,X[a]['cfin']) for a in X if X[a]['side']=='eval' and X[a]['cfin'] and not Wt[a]['laws']]; J2=[(a,S[a]['cfin']) for a in S if a in sep and S[a]['cfin'] and not S[a]['laws']]
    print(len(J),len(J2),flush=True)
    import builtins; builtins.job=job
    with Pool(2) as p: out=dict(p.imap_unordered(job,J+J2,chunksize=4))
    json.dump({'abs':[a for a,_ in J],'sep':[a for a,_ in J2],'results':out},open('linear.json','w'))
