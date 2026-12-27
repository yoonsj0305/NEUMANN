"""Analysis tool. For a problem whose true law is linear: can the engine's language write it, and how large is the shortest way?
Language: value = T(x, r1, r2, r3) over 0, 1 or 2 nested differences.  Linear terms are vectors (c1,c2,c3,cx,c0) built by inc dec dbl add sub.
Sizes are exact up to 2*MAXL+1 for trees whose two halves have at most MAXL operations.  Every witness is executed in the engine's
arithmetic (a - b below 0 gives 0) on all 30 terms; only executed witnesses count."""
from paths import *
import json, gzip, itertools, sys, pickle, os
from fractions import Fraction
import numpy as np
MAXL=4; LIM=10**15
def levels(maxl=MAXL,extra0=(),cap=60):
    """S[k]: vector -> how it was made, smallest size first. extra0: concept leaves as vectors"""
    S=[{}]; seen={}
    for i,n in enumerate(('r1','r2','r3','x')): 
        v=[0]*5; v[i]=1; S[0][tuple(v)]=n; seen[tuple(v)]=0
    for n,v in extra0:
        if v not in seen: S[0][v]=n; seen[v]=0
    for k in range(1,maxl+1):
        cur={}
        def put(v,how):
            if v not in seen and max(map(abs,v))<=cap: cur.setdefault(v,how)
        for v in S[k-1]:
            put(v[:4]+(v[4]+1,),('inc',v)); put(v[:4]+(v[4]-1,),('dec',v)); put(tuple(2*a for a in v),('dbl',v))
        for i in range(k):
            for a in S[i]:
                for b in S[k-1-i]:
                    if i<=k-1-i: put(tuple(p+q for p,q in zip(a,b)),('add',a,b))
                    put(tuple(p-q for p,q in zip(a,b)),('sub',a,b))
        for v in cur: seen[v]=k
        S.append(cur)
    return S,seen
def build(v,S,seen):
    h=S[seen[v]][v]
    return h if isinstance(h,str) else (h[0],)+tuple(build(u,S,seen) for u in h[1:])
def size(t): return 0 if isinstance(t,str) else 1+sum(map(size,t[1:]))
def val(t,e):
    if isinstance(t,str): return e[t]
    a=val(t[1],e)
    if a is None: return None
    if t[0]=='inc': r=a+1
    elif t[0]=='dec': r=max(0,a-1)
    elif t[0]=='dbl': r=2*a
    else:
        b=val(t[2],e)
        if b is None: return None
        r=a+b if t[0]=='add' else max(0,a-b)
    return None if r>LIM else r
def table(v,d):
    w=list(v)
    for _ in range(d):
        w=[b-a for a,b in zip(w,w[1:])]
    return w
def runs(t,w,n0):
    return all(val(t,{'x':n0+j,'r1':w[j-1],'r2':w[j-2],'r3':w[j-3]})==w[j] for j in range(3,len(w)))
def solve(rows,y):
    M=[list(map(Fraction,r))+[Fraction(z)] for r,z in zip(rows,y)]; c=len(rows[0]); r=0
    for j in range(c):
        p=next((i for i in range(r,len(M)) if M[i][j]!=0),None)
        if p is None: return None
        M[r],M[p]=M[p],M[r]; M[r]=[x/M[r][j] for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][j]!=0: f=M[i][j]; M[i]=[x-f*z for x,z in zip(M[i],M[r])]
        r+=1
    return None if any(m[-1]!=0 for m in M[r:]) else [M[i][-1] for i in range(c)]
def linear(v,off):
    """[(depth, vector)]: sparse integer linear laws on all 30 terms"""
    out=[]
    for d in (0,1,2):
        w=table(v,d); n0=off+d
        if min(w[:16-d])<0: break                      # the engine opens a difference only if the shown part is not negative
        if min(w)<0: continue
        X=[(w[j-1],w[j-2],w[j-3],n0+j,1) for j in range(3,len(w))]; y=w[3:]; got=[]
        for k in range(0,6):
            for s in itertools.combinations(range(5),k):
                if any(set(g)<=set(s) for g in got): continue
                if k==0:
                    if not any(y): out.append((d,(0,)*5)); got.append(s)
                    continue
                q=solve([[r[i] for i in s] for r in X],y)
                if q is None or any(z==0 for z in q): continue
                got.append(s)
                if all(z.denominator==1 for z in q):
                    c=[0]*5
                    for i,z in zip(s,q): c[i]=int(z)
                    out.append((d,tuple(c)))
    return out
def smallest(target,S,seen,w,n0):
    """(size, term) of the smallest executed witness of the vector"""
    if target in seen:
        t=build(target,S,seen)
        if runs(t,w,n0): return size(t),t
    best=None; L=len(S)-1
    for k in range(1,2*L+2):
        if best: break
        for i in range(min(k,L+1)):
            j=k-1-i
            if j<0 or j>L or i<j-0 and False: continue
            A,B=(S[i],S[j]) 
            for a in (A if len(A)<=len(B) else ()):
                for b,op in ((tuple(t-p for t,p in zip(target,a)),'add'),(tuple(p-t for t,p in zip(target,a)),'sub')):
                    if b in B:
                        t=(op,build(a,S,seen),build(b,S,seen))
                        if runs(t,w,n0): best=(size(t),t); break
                if best: break
            if best: break
            for b in (B if len(B)<len(A) else ()):
                a=tuple(t+p for t,p in zip(target,b))
                if a in A:
                    t=('sub',build(a,S,seen),build(b,S,seen))
                    if runs(t,w,n0): best=(size(t),t); break
                a=tuple(t-p for t,p in zip(target,b))
                if a in A:
                    t=('add',build(a,S,seen),build(b,S,seen))
                    if runs(t,w,n0): best=(size(t),t); break
            if best: break
    return best
if __name__=='__main__':
    S,seen=levels(); print('vectors by size',[len(s) for s in S],flush=True)
    B=L3+'abs/'; f=json.load(gzip.open(B+'fit.json.gz')); tr=json.load(gzip.open(B+'truth.json.gz')); X=load('laws.json'); out={}
    for g in f:
        if g[0]!='E': continue
        for k in('learn','eval'):
            for o in f[g][k]:
                v=o['fit']+tr[g]['problems'][o['id']]['judged']; L=linear(v,o['offset']); best=None
                for d,c in L:
                    b=(0,'zero') if not any(c) else smallest(c,S,seen,table(v,d),o['offset']+d)
                    if b and (best is None or b[0]+d<best[0]+best[1]): best=(b[0],d,c,b[1])
                out[o['id']]={'laws':L,'best':best}
    json.dump(out,open('witness.json','w')); print('done',sum(x['best'] is not None for x in out.values()),sum(bool(x['laws']) for x in out.values()))
