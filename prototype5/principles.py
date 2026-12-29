"""python3 principles.py : what the network learned, read out: which few quantities, common to every whole, tell the act that is needed? First for the act that begins a chain, then for the one that mends it.
The reading is tried as a way of rebuilding of its own, on wholes nobody has seen, of the kind it was read on and of the other kind."""
import sys,json; from invent import *; from scipy.optimize import minimize
class Rule:
    def __init__(s,A): s.A=A # {first or later: (features, weights)}
    def __call__(s,X): f,w,mu,sd=s.A["first" if X[0,12]<.01 else "later"]; return ((X[:,f]-mu)/sd)@w
def lessons_of(mk,T,seed,n,sec=1.):
    r=np.random.default_rng(seed); L=[]
    for i in range(n):
        W=mk[i%len(mk)](r); D=begin(W)
        if D is not None: rebuild(D,T,r,sec,learn=L)
    return L
def read(L,most=3):
    """a choice among open acts as a weighted sum of as few quantities as possible"""
    rng=np.random.default_rng(0); P=[]
    for F,i,g in L:
        if len(F)<5: continue
        o=rng.choice(len(F),min(60,len(F)),replace=False); P.append(np.r_[F[i][None],F[o[o!=i]]][:60])
    A=np.concatenate(P); mu,sd=A.mean(0),A.std(0)+1e-9; cut=int(.75*len(P)); use=[]; path=[]
    def fit(f):
        X=[(p[:,f]-mu[f])/sd[f] for p in P]; Xt=np.concatenate(X[:cut]); n=np.array([len(x) for x in X[:cut]]); st=np.r_[0,np.cumsum(n)[:-1]]; g=np.repeat(np.arange(cut),n)
        def L_(w): z=Xt@w; m=np.maximum.reduceat(z,st); e=np.exp(z-m[g]); S=np.add.reduceat(e,st); q=e/S[g]; return -(z[st]-m-np.log(S)).sum()/cut+1e-3*w@w,-(Xt[st]-np.add.reduceat(q[:,None]*Xt,st,0)).sum(0)/cut+2e-3*w
        w=minimize(L_,np.zeros(len(f)),jac=True,method="BFGS").x; t=[(p[:,f]-mu[f])/sd[f]@w for p in P[cut:]]; return w,float(np.mean([z[0]-z.max()-np.log(np.exp(z-z.max()).sum()) for z in t])),float(np.mean([(z[0]>=z).mean() for z in t]))
    for _ in range(most):
        c=[(fit(use+[j]),j) for j in range(12) if j not in use and sd[j]>1e-6]; (w,ll,rank),j=max(c,key=lambda q:q[0][1])
        if path and ll<path[-1][1]+.02: break
        use.append(j); path.append((w,ll,rank))
    w,ll,rank=path[-1]; return (use,w,mu[use],sd[use]),ll,rank,len(P)
if __name__=="__main__":
    fr,nt=[small_frame],[lambda r:small_net(r,1.),lambda r:small_net(r,1.852)]; TT={k:Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net")}; O={}; rules={}
    for k,mk in(("frame",fr),("net",nt)):
        L=lessons_of(mk,TT[k],4242,40); A={}
        for part,Q in(("first",[l for l in L if l[0][0,12]<.01]),("later",[l for l in L if l[0][0,12]>=.01])):
            a,ll,rank,n=read(Q); A[part]=a; O[f"{k} {part}"]=dict(uses=[(FEATS[j],round(float(w),2)) for j,w in zip(a[0],a[1])],better_than=rank,n=n); print(f"learned on {k}s, {part} act of a chain ({n} lessons): "+", ".join(f"{'more' if w>0 else 'less'} '{FEATS[j]}' ({w:+.2f})" for j,w in zip(a[0],a[1]))+f" | ranks the needed act above {rank:.0%} of the others",flush=True)
        rules[k]=Rule(A)
    for k,mk in(("frame",fr),("net",nt)):
        r=np.random.default_rng(99); Ws=[]
        while len(Ws)<24: D=begin(mk[len(Ws)%len(mk)](r)); Ws+=[D] if D is not None else []
        V={n:np.array([rebuild(D,t,np.random.default_rng(7),2.,shake=60).price for D in Ws]) for n,t in(("blind",None),(f"network (own kind)",TT[k]),("read-out, own kind",rules[k]),("read-out, other kind",rules["net" if k=="frame" else "frame"]))}; B=np.min(list(V.values()),0); O[f"try {k}"]={n:float(np.exp(np.log(v/B).mean())) for n,v in V.items()}; print(k,{n:round(x,4) for n,x in O[f"try {k}"].items()},flush=True)
    json.dump(O,open(f"{H}/run/principles.json","w"))
