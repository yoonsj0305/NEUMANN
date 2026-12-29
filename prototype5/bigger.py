"""python3 bigger.py : what was learned from one town (Net3, from the whole alone) used on a network of a thousand joints it has never seen (Kentucky, EPANET); its own work folded"""
import sys,time,json; from fold import *; from cases import *
seed=int(sys.argv[1]) if len(sys.argv)>1 else 1; K0=json.load(open(f"{H}/run/whole_water_{seed}.json")); ref=water(seed); s0=ref.s; s0.f1=float(np.abs(s0.w.load).sum(-1).sum(-1).max()/np.sqrt(s0.w.E)); mu=np.log(s0.X).mean(0); th=np.array(K0["law"])
c=water(seed,K=4,m=40,name="ky4"); w=c.s.w; X=c.s.X; w.curve=Curve(th[1]); w.r=np.where(np.isfinite(w.r),np.exp(th[0]-th[1]*np.log(s0.f1)+(np.log(X)-mu)@th[2:]),np.inf); w.hold(c.s.held); load0=w.load.copy(); asked=c.asked.reshape(load0.shape); pos=c.s.at; n=[0,0.]
def go(x,r=None,ks=slice(None)):
    keep=w.r,w.load,w.val,w.s0; w.r=w.r if r is None else r; w.load=(load0+x*asked)[ks]; w.hold(c.s.held[ks]); t=time.process_time(); f,un=fold(w); T=f.solve(); u=un(T)[0] if T is not None else None; n[0]+=1; n[1]+=time.process_time()-t; n[2:]=[f.J,f.E]; w.r,w.load,w.val,w.s0=keep; return u
miss=lambda x:(lambda u:float(np.sqrt(np.median((u[:,pos]-c.s.y)**2))) if u is not None else 1e9)(go(x))
g=np.linspace(-.8,.6,15); m=[miss(x) for x in g]; i=int(np.argmin(m)); lo,hi=g[max(i-1,0)],g[min(i+1,14)]
for _ in range(14): a,b=lo+.382*(hi-lo),lo+.618*(hi-lo); lo,hi=(lo,b) if miss(a)<miss(b) else (a,hi)
x=(lo+hi)/2; used=np.array(sorted({z for a,b in zip(w.a[np.isfinite(w.r)],w.b[np.isfinite(w.r)]) for z in(a,b)})); u=go(x); print("hidden consumption factor",round(1+x,4),"median miss at the instruments",round(miss(x),4),"| every place, ordinary states: rms",round(float(np.sqrt(np.mean((u-c.Y)[:,used]**2))),3),"median",round(float(np.median(np.abs(u-c.Y)[:,used])),4),"| joints",w.J,"folded to",n[2],"parts",int(np.isfinite(w.r).sum()),"to",n[3],"| each folded solve",round(1e3*n[1]/n[0],1),"ms")
t=time.process_time(); w.load=(load0+x*asked)[:1]; w.hold(c.s.held[:1]); S=w.solve(); print("   the same without folding:",round(1e3*(time.process_time()-t),1),"ms for one state, difference",float(np.abs(S.u-u[:1])[:,used].max()))
json.dump(dict(factor=1+x,joints=w.J,folded=n[2],rms=float(np.sqrt(np.mean((u-c.Y)[:,used]**2))),median=float(np.median(np.abs(u-c.Y)[:,used]))),open(f"{H}/run/bigger_{seed}.json","w"))
