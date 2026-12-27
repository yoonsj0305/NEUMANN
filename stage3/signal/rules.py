"""From what a network has learned to rules that can be read and run. The words of the rules are the machines' own states (on, how long, how long ago), the level, the last changes and the hour. A rule is a path of yes/no questions; at its end stand nine quantiles.
  data    the questions are chosen by the changes themselves                     taught   a learner is asked what it expects at the same moments, and at many more; the questions are chosen so that the rules answer like it
How many rules are kept is decided on the last part of the experience, never on the test."""
import numpy as np
from world import *
def words(ev,M,X,t):
    f=[];nm=[]
    for k,(m,(lab,_)) in enumerate(zip(M,X)):
        on,ago,kn=state(ev,m,lab,t); a=np.log(np.clip(np.where(kn,ago,1e6)*ev.dt,1,86400)); f+=[on*1.,np.where(on,a,-1),np.where(on,-1,a)]; nm+=[f"m{k} on",f"m{k} on for (log s)",f"m{k} off for (log s)"]
    p=past(ev,t); n=len(LAG); c=ev.c
    for k in range(c): f+=[p[:,k*n+j] for j in(4,10,17,24,31)]; nm+=[f"phase {k} change over {LAG[j]*2} s" for j in(4,10,17,24,31)]
    f+=[p[:,c*n+k] for k in range(c)]; nm+=[f"level of phase {k}" for k in range(c)]; f.append((t*ev.dt/3600)%24); nm.append("hour"); return np.stack(f,1).astype(np.float32),nm
class Rules:
    def __init__(s,X,Yt,y,leaves=48,least=40,bins=24):
        """Yt: what the questions should tell apart (a vector for every moment); y: the changes, for the quantiles at the ends"""
        s.cut=[np.unique(np.quantile(X[:,j],np.linspace(0,1,bins+1)[1:-1])) for j in range(X.shape[1])]; B=np.stack([np.searchsorted(c,X[:,j],"left") for j,c in enumerate(s.cut)],1); s.tree=[]; s.q=[]; root=np.arange(len(X)); cand=[]; s.node=[None]
        def split(i):
            T=Yt[i]; S=T.sum(0); n=len(i); base=(S*S).sum()/n; best=(0.,None)
            for j in range(B.shape[1]):
                m=len(s.cut[j])+1
                if m<2: continue
                cn=np.bincount(B[i,j],minlength=m); cs=np.stack([np.bincount(B[i,j],T[:,k],minlength=m) for k in range(T.shape[1])],1); a=np.cumsum(cn)[:-1]; A=np.cumsum(cs,0)[:-1]; ok=(a>=least)&(n-a>=least)
                if not ok.any(): continue
                g=np.where(ok,(A*A).sum(1)/np.maximum(a,1)+((S-A)**2).sum(1)/np.maximum(n-a,1)-base,-1); k=int(g.argmax())
                if g[k]>best[0]: best=(float(g[k]),(j,k))
            return best
        s.nodes=[dict(i=root,s=split(root),kids=None,step=0)]; s.order=[]
        while len(s.order)<leaves-1:
            k=max((k for k,z in enumerate(s.nodes) if z["kids"] is None),key=lambda k:s.nodes[k]["s"][0]); z=s.nodes[k]
            if z["s"][1] is None: break
            j,c=z["s"][1]; w=B[z["i"],j]<=c; s.nodes+=[dict(i=z["i"][w],s=split(z["i"][w]),kids=None,step=0),dict(i=z["i"][~w],s=split(z["i"][~w]),kids=None,step=0)]; z["kids"]=(len(s.nodes)-2,len(s.nodes)-1); s.order.append(k)
        for z in s.nodes: z["q"]=np.quantile(y[z["i"]],Q,axis=0).T if y is not None else None
        s.keep=len(s.order)
    def leaf(s,X,keep=None):
        keep=s.keep if keep is None else keep; open_=set(s.order[:keep]); at=np.zeros(len(X),int)
        for k in s.order[:keep]:
            j,c=s.nodes[k]["s"][1]; i=at==k; w=X[:,j]<=s.cut[j][c]; a,b=s.nodes[k]["kids"]; at[i&w]=a; at[i&~w]=b
        return at
    def __call__(s,X,keep=None): at=s.leaf(X,keep); return np.stack([z["q"] for z in s.nodes])[at]
    def choose(s,X,y): s.keep=min(range(0,len(s.order)+1),key=lambda k:float(pin(s(X,k),y).mean()/1)+1e-9*k); return s
    def show(s,nm,n=6): return [f"{nm[s.nodes[k]['s'][1][0]]} <= {s.cut[s.nodes[k]['s'][1][0]][s.nodes[k]['s'][1][1]]:.2f}" for k in s.order[:min(n,s.keep)]]
def squash(y): sc=np.array([30.,60.,100.,120.]); return np.arcsinh(y/sc)
