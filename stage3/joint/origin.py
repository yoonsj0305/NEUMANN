"""The judge's second question. Not `is this machine a whole appliance` but `do the events it claims come from one source`. Opens the circuits; only for homes already open."""
from levels import *
def origin(h,ev,t0):
    """for every event: the circuit whose own change is the change of the total, or -1"""
    n=ev.Y.shape[1]; nm,T=truth(h,ev.dt,t0,n); T=np.nan_to_num(T); w=max(3,int(8/ev.dt)); tot=ev.D.sum(1); o=np.full(ev.n,-1); err=np.full(ev.n,1e9)
    for k,c in enumerate(T):
        i=ev.t[:,None]; a=np.median(c[np.clip(i-w+np.arange(-3,0),0,n-1)],1); b=np.median(c[np.clip(i+w+np.arange(0,3),0,n-1)],1); e=np.abs(b-a-tot); g=e<np.minimum(err,.3*np.abs(tot)+8); o[g]=k; err[g]=e[g]
    return nm,o
def purity(who,o,a,b):
    """on events a..b whose source is known: how often two events of one machine share the source (weighted by events), how many are claimed, sources that own a machine of at least 80%"""
    w,u=who[a:b],o[a:b]; k=u>=0; w,u=w[k],u[k]; n=len(u); hit=0; got={}; claimed=0
    for m in np.unique(w[w>=0]):
        z=np.bincount(u[w==m]); c=z.sum(); claimed+=c; hit+=z.max()
        if c>=8 and z.max()>=.8*c: got[int(z.argmax())]=got.get(int(z.argmax()),0)+int(z.max())
    rich=[q for q in np.unique(u) if (u==q).sum()>=16]; return dict(pure=round(hit/max(claimed,1),3),claimed=round(claimed/max(n,1),3),owned=len(got),of=len(rich),right=round(hit/max(n,1),3))
def greedy(ev,end):
    M=discover(ev,end=end)[0]; X=run(ev,np.zeros((ev.n,1),np.float32),M); who=np.full(ev.n,-1)
    for k,(lab,_) in enumerate(X): who[(lab>0)&(who<0)]=k
    return who,M,X
