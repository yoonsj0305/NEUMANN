"""Rebuilding a network of links. One solution of the whole tells what every part is worth to it (the potential at the worst node, answered back through all links); a part that costs more than it is worth is made smaller or taken away, one worth more than it costs is made larger, and only the changes that promise something are worked out exactly.
size 0 = the link does not exist. The laws are the ones found in netlearn.py; nothing is asked of the true system here."""
import numpy as np,time; from network import *
class Build:
    """n nodes, links a-b with a choice of sizes. T[s]: law table of every link at size s (s>=1), cost[l][s], need: potential every node has to have"""
    def __init__(s,n,a,b,fixed,draw,T,cost,need,removable=True):
        s.n,s.a,s.b,s.fixed,s.T,s.cost,s.need=n,np.asarray(a),np.asarray(b),fixed,T,cost,np.asarray(need,float); s.draw=np.asarray(draw,float); s.m=len(a); s.K=len(T); s.net=Net(n,a,b,T[-1]); s.free=np.array([i for i in range(n) if i not in fixed]); s.calls=0; s.lo=0 if removable else 1; s.memo={}; s.nexp=np.gradient(T[-1],np.log(QG),axis=1).mean(1)
    def look(s,z,worth=False):
        """z: size of every link -> cost, margin at the worst node, (potentials, flows, answer of the worst node)"""
        k=z.tobytes()
        if not worth and k in s.memo: return s.memo[k]
        s.calls+=1; C=float(s.cost[np.arange(s.m),z].sum()); s.net.T=np.ascontiguousarray(s.T[np.maximum(z-1,0),np.arange(s.m)]); on=(z>0).astype(np.int32); H,q,ok,_=s.net.run(s.fixed,s.draw,on); g=(H-s.need)[s.free]; w=int(s.free[np.argmin(g)]); M=float(g.min()) if ok else -1e3
        if not worth: s.memo[k]=(C,M); return C,M
        H,q,ok,e=s.net.run(s.fixed,s.draw,on,None,w); return C,M,H,q,e,w
    def answers(s,z,H,q,e):
        """first-order: how the worst node would answer if link l had size t instead (rows: links, columns: sizes 0..K)"""
        d=np.full((s.m,s.K+1),np.nan); lq=np.log(np.maximum(np.abs(q),1e-9)); g0,dg=np.log(QG[0]),np.log(QG[1]/QG[0]); x=np.clip((lq-g0)/dg,0,len(QG)-1.001); i=x.astype(int); f=x-i; L=np.arange(s.m); h=np.array([s.T[t,L,i]*(1-f)+s.T[t,L,i+1]*f for t in range(s.K)]) # log drop at the present flow, sizes x links
        for l in L:
            a,b=s.a[l],s.b[l]; ea=0. if a in s.fixed else e[a]; eb=0. if b in s.fixed else e[b]
            if z[l]>0:
                now=h[z[l]-1,l]; fl=q[l]
                for t in range(1,s.K+1): r=np.exp(-(h[t-1,l]-now)/s.nexp[l]); d[l,t]=(eb-ea)*fl*(r-1)
                d[l,0]=-(eb-ea)*fl
            else: # a link that is not there: it would carry what the difference of potentials drives
                dH=H[a]-H[b]
                for t in range(1,s.K+1): lh=np.log(max(abs(dH),1e-9)); qq=np.exp(np.interp(lh,s.T[t-1,l],np.log(QG))); d[l,t]=(eb-ea)*np.sign(dH)*qq*.5
                d[l,0]=0.
        return d
def redesign(B,sec=20.,seed=0,start=None,log=None,use_worth=True,calls=10**9,slack=0.):
    """-> best sizes, its cost, and the course (calls, cost)"""
    reach=1; rng=np.random.default_rng(seed); t0=time.process_time(); m,K=B.m,B.K; L=np.arange(m); z=np.full(m,K) if start is None else start.copy(); best=None; course=[]; go=lambda: time.process_time()-t0<sec and B.calls<calls
    def note(z,C,M):
        nonlocal best
        if M>=slack and (best is None or C<best[0]-1e-9): best=(C,z.copy()); course.append((B.calls,C))
    def descend(z):
        C,M,H,q,e,w=B.look(z,True); note(z,C,M)
        while go(): # make cheaper as long as it holds: most saved for least lost
            d=B.answers(z,H,q,e); save=B.cost[L,z][:,None]-B.cost; ok=np.ones_like(d,bool); ok[:,:B.lo]=False; ok[L,z]=False; ok&=np.abs(np.arange(K+1)[None]-z[:,None])<=reach; got=False
            if M<slack: # it does not hold: what brings most for least
                gain=np.where(ok&(d>0),np.minimum(d,2*(slack-M)+.5)/np.maximum(-save,1e-9*B.cost.max()),0); c=np.argsort(-gain,axis=None)[:6] if use_worth else rng.permutation(gain.size)[:6]
                R=[]
                for i in c:
                    l,t=divmod(int(i),K+1)
                    if not ok[l,t]: continue
                    y=z.copy(); y[l]=t; C1,M1=B.look(y); R.append(((M1-M)/max(C1-C,1e-9*B.cost.max()) if M1>M and C1>C else (1e9 if M1>M else -1),y))
                if not R or max(R,key=lambda r:r[0])[0]<=0: return z,C,M
                z=max(R,key=lambda r:r[0])[1]; C,M,H,q,e,w=B.look(z,True); note(z,C,M); continue
            val=np.where(ok&(save>0),save/(np.maximum(-d,0)+1e-3),0); val[(-d)>1.5*(M-slack)+.3]=0; c=np.argsort(-val,axis=None)[:12] if use_worth else rng.permutation(val.size)[:24]
            for i in c:
                l,t=divmod(int(i),K+1)
                if not ok[l,t] or save[l,t]<=0 or (use_worth and val[l,t]<=0): continue
                y=z.copy(); y[l]=t; C1,M1=B.look(y)
                if M1>=slack: z=y; got=True; break
            if not got: # trade: one larger, one or two smaller
                P=[]; up=[(l,t) for l in L for t in range(1,K+1) if abs(t-z[l])<=2 and t!=z[l] and save[l,t]<0 and (d[l,t]>0 or not use_worth)]; dn=[(l,t) for l in L for t in range(B.lo,K+1) if abs(t-z[l])<=2 and t!=z[l] and save[l,t]>0]
                for l,t in up:
                    for l2,t2 in dn:
                        if l2==l: continue
                        s_=save[l,t]+save[l2,t2]
                        if s_>1e-9 and (not use_worth or M-slack+d[l,t]+d[l2,t2]>-.6): P.append((s_*(1 if use_worth else rng.random()),l,t,l2,t2))
                if use_worth: P=sorted(P,key=lambda p:-(p[0]+B.cost.max()*.02*min(0,M-slack+d[p[1],p[2]]+d[p[3],p[4]])))[:60]
                else: P=[P[i] for i in rng.permutation(len(P))[:60]]
                for _,l,t,l2,t2 in P:
                    if not go(): break
                    y=z.copy(); y[l]=t; y[l2]=t2; C1,M1=B.look(y)
                    if M1>=slack: z=y; got=True; break
            if not got: return z,C,M
            C,M,H,q,e,w=B.look(z,True); note(z,C,M)
        return z,C,M
    z,C,M=descend(z); cur=(C if M>=slack else 1e99,z)
    while go(): # shaken a little, more where nothing helps
        y=cur[1].copy() if rng.random()<.8 or best is None else best[1].copy(); i=int(rng.integers(m)); near=[l for l in L if len({B.a[l],B.b[l]}&{B.a[i],B.b[i]})]; pick=near if rng.random()<.5 else rng.choice(m,rng.integers(2,7),replace=False) # shaken in one neighbourhood, or here and there
        for l in pick: y[l]=int(np.clip(y[l]+rng.choice([-1,1,1,2]),B.lo,K)) if y[l]>0 else int(rng.choice([0,1,1,2]))
        y,C,M=descend(y)
        if M>=slack and rng.random()<np.exp(-max(0,C/cur[0]-1)/(.012*(1-min(1,max((time.process_time()-t0)/sec,B.calls/calls)))+1e-4)): cur=(C,y)
    if log and best: log(f"  {B.calls} whole-network solutions, cost {best[0]:.4f}")
    return best,course
def rethink(B,sec=1200,seed=0,calls=10**9,slack=0.,use_worth=True):
    """first the best within what is given, with every part in place; only then is it asked whether each part is needed at all"""
    lo=B.lo; B.lo=1; c0=B.calls; a,ca=redesign(B,sec*.45,seed,slack=slack,calls=c0+(calls-c0)*.45 if calls<1e8 else calls,use_worth=use_worth); B.lo=lo; b,cb=redesign(B,sec*.55,seed+50,start=None if a is None else a[1],slack=slack,calls=calls,use_worth=use_worth); return (b if a is None or (b is not None and b[0]<a[0]) else a),ca+cb,a
def genetic(B,calls,seed=0,pop=100,slack=0.):
    """the usual comparison: a genetic algorithm (tournaments, uniform crossing, elites) on the same solver, same number of solutions"""
    r=np.random.default_rng(seed); Z=r.integers(B.lo,B.K+1,(pop,B.m)); scale=B.cost.max(1).sum(); f=lambda z:(lambda C,M:C+(scale*.02*(slack-M)+scale*.02 if M<slack else 0))(*B.look(z)); F=np.array([f(z) for z in Z]); best=None; course=[]
    while B.calls<calls:
        A=[Z[i].copy() for i in np.argsort(F)[:2]]
        while len(A)<pop:
            a,b=[min(r.integers(pop,size=3),key=lambda i:F[i]) for _ in range(2)]; y=np.where(r.random(B.m)<.5,Z[a],Z[b]) if r.random()<.9 else Z[a].copy(); u=r.random(B.m)<1.2/B.m; y[u]=np.clip(y[u]+r.choice([-2,-1,1,2],u.sum()),B.lo,B.K); A.append(y)
        Z=np.array(A); n0=B.calls; F=np.array([f(z) for z in Z]); 
        if B.calls==n0: Z[pop//2:]=r.integers(B.lo,B.K+1,(pop-pop//2,B.m)); F=np.array([f(z) for z in Z])
        for z,v in zip(Z,F):
            C,M=B.look(z)
            if M>=slack and (best is None or C<best[0]-1e-9): best=(C,z.copy()); course.append((B.calls,C))
    return best,course
