"""What outlives one home, and what holds between machines.
  Library  the kinds of machines met before: size, how long on, how long off. A candidate that looks like a known kind needs less evidence (it gets the bits by which the known kinds expect it better than ignorance does)
  tie      a relation between two machines: does B being on, or B having just stopped, change how often A starts, beyond what the hour of the day already explains?
  mend     a counterexample put to use: two rises in a row mean that a fall was missed. Look for it again"""
import numpy as np
from core import *
from world import state
class Library:
    WIDE=np.array([1.5,1.8,2.]); NEAR=np.array([.35,.5,.8])                                    # spreads of log size, log on, log off: all machines / one kind
    def __init__(s): s.K=[]; s.names=[]
    @staticmethod
    def vec(up,f,dt): return np.array([np.log(max(up,5)),f.md+np.log(dt),f.mg+np.log(dt)])
    def add(s,M,dt,name=""): s.K+=[s.vec(float(m.da.sum()),m.fit,dt) for m in M]; s.names+=[f"{name}:{k}" for k in range(len(M))]; return s
    def bits(s,ups,fits,dt,most=8.):
        if not s.K: return np.zeros(len(ups))
        x=np.array([s.vec(u,f,dt) for u,f in zip(ups,fits)]); K=np.array(s.K); mid=K.mean(0); g=lambda d,w:np.exp(-.5*(d/w)**2).prod(-1)/w.prod(); near=g(x[:,None]-K[None],s.NEAR).mean(1); wide=g(x-mid,s.WIDE*1.5); return np.clip(np.log2((near+.1*wide)/(1.1*wide)),0,most)
def tie(ev,A,B,a,b,shift=0,model=None):
    """A, B: (labels, trace). Counts of A's starts on samples a..b while B is on / within 5 minutes after it / otherwise, against the hour's habit. model given: judged as it stands"""
    n=ev.Y.shape[1]; g=np.isfinite(ev.Y).all(0); day=int(86400/ev.dt); k=int(300/ev.dt); xb=np.roll(B[1],shift*day); xa=A[1]; t=ev.t[A[0]==1]; t=t[(t>=a)&(t<b)]; off=np.convolve(xb.astype(np.float32),np.ones(k),"full")[:n]>.5; W=np.where(xb,1,np.where(off,2,0)); hr=((np.arange(n)*ev.dt/3600)%24).astype(int); ok=g.copy(); ok[:a]=0; ok[b:]=0; ok&=~xa
    ok[t]=1; hab=(np.bincount(hr[t],minlength=24)+1.)/(np.bincount(hr[ok],minlength=24)+24.*max(ok.sum(),1)/24/max(len(t),1)); hab=(np.roll(hab,1)+hab+np.roll(hab,-1))/3 if model is None else model[1]; before=W[np.maximum(t-2,0)]; c=np.bincount(before,minlength=3).astype(float); W2=np.roll(W,2); e=np.bincount(W2[ok],hab[hr[ok]],minlength=3); 
    if model is None: s=c.sum()/max(e.sum(),1e-9); hab=hab*s; e=e*s; r=(c+.5)/(e+.5)
    else: r=model[0]
    bits=float((c*np.log2(r)-(r-1)*e/np.log(2)).sum())-(0 if model is not None else 1.5*np.log2(max(len(t),2)))
    return bits,(r,hab),c,e
def ties(ev,X,s0,shift=0,least=6.):
    """all ordered pairs: formed on the first 70% of the experience, must also pay on the rest of it"""
    m=int(np.searchsorted(np.cumsum(np.isfinite(ev.Y).all(0)),.7*np.isfinite(ev.Y).all(0)[:s0].sum())); out=[]
    for i in range(len(X)):
        for j in range(len(X)):
            if i==j or (X[i][0][ev.t<m]==1).sum()<8: continue
            g,mod,c,e=tie(ev,X[i],X[j],0,m,shift)
            if g<least: continue
            v,_,cv,_=tie(ev,X[i],X[j],m,s0,shift,mod)
            if v>=2: out.append((i,j,round(g,1),round(v,1),np.round(mod[0],2).tolist(),mod))
    return out
def mend(ev,m,lab,used,n,Z=None,fill=True):
    """-> trace with missed falls looked for again. Z: a learner's view; the candidate fall most like the machine's own falls is taken instead of the nearest in size"""
    x=trace(ev,m,lab,n); i=np.flatnonzero(lab); f=m.fit; most=np.exp(f.md+4*max(f.sd,.2)); got=0; z0=None if Z is None else Z[lab==2].mean(0)
    for a,b in zip(i[:-1],i[1:]):
        if not(lab[a]==1 and lab[b]==1 and ev.seg[a]==ev.seg[b]): continue
        k=np.arange(a+1,b); k=k[(used[k]==0)&(ev.t[k]-ev.t[a]<=most)]; e=None
        if len(k):
            d=np.abs(ev.D[k]-m.db).sum(1)/np.abs(m.db).sum(); u=np.log(np.maximum(ev.t[k]-ev.t[a],1)); q=d*3+.5*((u-f.md)/max(f.sd,.3))**2*.3+(0 if Z is None else 2*np.linalg.norm(Z[k]-z0,axis=1)); q=np.where(d<.6,q,9e9); w=int(q.argmin()); e=ev.t[k[w]] if q[w]<9e8 else None
        if e is None and fill: e=min(ev.t[b],ev.t[a]+int(np.exp(f.md)))
        if e is not None: x[ev.t[a]:e]=1; got+=1
    return x,got
