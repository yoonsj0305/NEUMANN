"""Prototype v1 as a solver. Reads shown terms only. Order: the frozen engine's own answer first; what it leaves is woven (weave.c); every answer is replayed on the 16 shown terms by the engine's semantics."""
import sys,os,json,time
S3=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path[:0]=[S3,S3+'/results/L3/failev']
import fe_run as F, abs_lang as L
from sense import *
OPN=['inc','dec','dbl','half','sq','add','sub','mul','div','mod','max','min']; LV=['x','r1','r2','r3']; HL=['#0','#1']
def post(t):
    if isinstance(t,str): return [12+LV.index(t)] if t in LV else [16+HL.index(t)]
    return [x for c in t[1:] for x in post(c)]+[OPN.index(t[0])]
def lib_tokens(B): return [(c['arity'],post(c['body'])) for c in B if c['arity']>0]
def term(tk,B):
    C=[c for c in B if c['arity']>0]; it=iter(tk)
    def rd():
        t=next(it)
        if t>=12 and t<16: return LV[t-12]
        if t<12: return (OPN[t],)+tuple(rd() for _ in range(1 if t<5 else 2))
        c=C[t-18]; a=[rd() for _ in range(c['arity'])]; return L.subst(c['body'],{f'#{i}':x for i,x in enumerate(a)})
    return rd()
from abs_enum_wide import ev
def readings(o):
    """the shown terms, and their first and second differences while non-negative: the residual step of the engine"""
    f=list(o['fit']); off=o['offset']; out=[]
    for k in range(3):
        if k: f=[b-a for a,b in zip(f,f[1:])]; off+=1
        if min(f)<0: break
        out.append((k,off,f))
    return out
def predict(o,k,t):
    """replay on the shown terms; the next 14 if it fits"""
    c=[list(o['fit'])]
    for _ in range(k): c.append([b-a for a,b in zip(c[-1],c[-1][1:])])
    y=c[-1]; off=o['offset']+k; e=lambda i:{'x':off+i,'r1':y[i-1],'r2':y[i-2],'r3':y[i-3]}
    if any(ev(t,e(i))!=y[i] for i in range(3,len(y))): return None
    out=[]
    for _ in range(14):
        v=ev(t,e(len(y)))
        if v is None: return [None]
        y.append(v)
        for q in reversed(range(k)): c[q].append(c[q][-1]+c[q+1][-1])
        out.append(c[0][-1])
    return out
def weave_problem(o,B,W,K,M,mode,seed=1,maxdiff=1):
    """returns (prediction, term, reading) of the shortest law found over the readings, columns made, columns read"""
    best=None; made=read=0
    for k,off,f in readings(o)[:maxdiff+1]:
        rows=[(off+i,f[i-1],f[i-2],f[i-3]) for i in range(3,len(f))]; tk,s=weave(rows,f[3:],W,K,M,mode,seed); made+=int(s[0]); read+=int(s[1])
        if tk:
            t=term(tk,B); p=predict(o,k,t)
            if p is not None and (best is None or L.ops(t)+k<best[3]): best=(p,t,k,L.ops(t)+k)
    return best,made,read
