"""python3 exam.py frame|net sec n : unseen small wholes, the same time for everybody"""
import sys; from invent import *
kind,sec,n=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); mk={"frame":[small_frame],"net":[lambda r:small_net(r,1.),lambda r:small_net(r,1.852)]}[kind]; r=np.random.default_rng(int(os.environ.get("EXAM","99"))); Ws=[]
while len(Ws)<n: W=mk[len(Ws)%len(mk)](r); D=begin(W); Ws+=[D] if D is not None else []
T={k:Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net") if os.path.exists(f"{H}/run/taste_{k}_1.npz")}; R={}
ways=dict(both=lambda D,g:rebuild(D,[T['frame'],T['net']],g,sec,shake=60),blind=lambda D,g:rebuild(D,None,g,sec,shake=60),**{f"learned on {k}s":(lambda D,g,t=t:rebuild(D,t,g,sec,shake=60)) for k,t in T.items()},by_hand=lambda D,g:steep(D,g,sec),genes=lambda D,g:genes(D,g,sec),annealing=lambda D,g:anneal(D,g,sec))
only=sys.argv[4].split(',') if len(sys.argv)>4 else list(ways)
for k,f in ways.items():
    if len(sys.argv)<=4 or k.replace(' ','_') in only: R[k]=np.array([f(D,np.random.default_rng(7)).price for D in Ws])
B=np.min(list(R.values()),0)
for k,v in R.items(): print(f"{kind} {k:20s} price against the best of all {np.exp(np.log(v/B).mean()):.4f}  reaches it in {(v<B*1.0001).sum()} of {n}")
