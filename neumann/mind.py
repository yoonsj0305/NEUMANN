"""Foreseeing with the law of changes. The state of a whole is kept as what each part feels (under the loads, under pushes where something is measured, under pushes across every other part).
The law says how one change alters any of these, itself included: so any chain of changes is followed without solving the whole again. The whole is solved in full only to check."""
import numpy as np
from law import known
LAW=None
def law():
    global LAW
    LAW=LAW or known(); return LAW
class Mind:
    def __init__(s,S,M):
        """S: a solved State; M: measures (many, free places)"""
        w=S.w; s.w,s.S,s.L=w,S,S.L; s.same=w.curve.straight; q=1 if s.same else s.L; s.r=S.r.copy()
        s.s=S.s.copy(); s.f=S.f.copy(); s.k=(S.k[:1] if s.same else S.k).copy(); A=w.Af; s.C=np.stack([A@S.Ki[l]@A.T for l in range(q)]); s.T=np.stack([M@S.Ki[l]@A.T for l in range(q)]); s.v=S.u[:,w.free]@M.T
    def cp(s): o=object.__new__(Mind); o.__dict__.update(s.__dict__); [setattr(o,k,getattr(s,k).copy()) for k in("r","s","f","k","C","T","v")]; return o
    def one(s,e,r):
        """parts e (many) each given resistance r (many): the measures afterwards, (many, cases, measures), without solving"""
        F=law(); e=np.asarray(e); R=s.C[:,e,e]; T=np.moveaxis(s.T[:,:,e],2,0); k=s.k[:,e]; K=np.where(np.isfinite(r),1/np.where(np.isfinite(r),r,1),0.)
        if s.same: return s.v[None]+F(k=k[0][:,None,None],K=K[:,None,None],s=s.s[:,e].T[:,:,None],t=T[:,0][:,None,:],R=R[0][:,None,None])
        k,R=k.T,R.T; f=s.f[:,e].T; pull=np.where(k>0,f/np.where(k>0,k,1),0.); d=lambda t:F(k=k,K=0.,s=pull,t=t,R=R) # taken out: read with the stretch a straight part of the same slope would have
        R0=R+F(k=k,K=0.,s=R,t=R,R=R); s0=s.s[:,e].T+d(R); T0=T+F(k=k[:,:,None],K=0.,s=R[:,:,None],t=T,R=R[:,:,None]); r=np.broadcast_to(np.asarray(r)[:,None],f.shape)
        fn=s.put(e,r,R0,s0,f); return s.v[None]-(fn-f)[:,:,None]*T0
    def put(s,e,r,R0,s0,f):
        """a part with resistance r set between the ends of a rest that opens to s0 and yields R0: what it will carry"""
        on=np.isfinite(r); r_=np.where(on,r,1.); x=np.where(on,np.where(f!=0,f,1e-3),0.); E=np.broadcast_to(np.asarray(e)[:,None],f.shape)
        for _ in range(25): c,dc=s.w.curve(x,E); st=(r_*c+R0*x-s0)/(r_*dc+R0); x=np.where(on,x-st,0.)
        return x
    def change(s,e,r):
        """carry one change out in the mind: everything felt is brought up to date by the same law"""
        F=law(); q=len(s.C); K=np.zeros(q)
        for l in range(q):
            R=s.C[l,e,e]; k=s.k[l,e]; c=s.C[l,e,:].copy(); t=s.T[l,:,e].copy(); ls=range(s.L) if s.same else [l]
            if s.same: K=1/r if np.isfinite(r) else 0.; pull=s.s[:,e].copy()
            else:
                R0=R+F(k=k,K=0.,s=R,t=R,R=R); s0=s.s[l,e]+F(k=k,K=0.,s=s.f[l,e]/k if k else 0.,t=R,R=R); fn=s.put([e],np.array([[r]]),np.array([[R0]]),np.array([[s0]]),np.array([[s.f[l,e]]]))[0,0]; sn=s0-R0*fn; d=fn-s.f[l,e]; g=d/(1-k*R) if abs(1-k*R)>1e-12 else 0.; c_,dc=s.w.curve(np.array([fn]),np.array([e])); K=1/(r*dc[0]) if np.isfinite(r) else 0.
            for m in ls:
                if s.same: s.v[m]+=F(k=k,K=K,s=pull[m],t=t,R=R); s.s[m]+=F(k=k,K=K,s=pull[m],t=c,R=R)
                else: s.v[m]-=g*t; ds=-g*c; s.s[m]+=ds; s.f[m]+=s.k[l]*ds; s.f[m,e]=fn
            s.T[l]+=F(k=k,K=K,s=t[:,None],t=c[None,:],R=R); s.C[l]+=F(k=k,K=K,s=c[:,None],t=c[None,:],R=R); s.k[l,e]=K
        if s.same: s.f=s.s*s.k
        s.r[e]=r; return s
