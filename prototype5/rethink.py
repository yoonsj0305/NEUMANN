"""python3 rethink.py <problem> <seconds> : the question itself looked at again. Which of the things asked decide the design at all, what does each of them cost, and does the design stay right when only those are kept in mind?"""
import sys,json,copy; from invent import *; import bench
name,sec=sys.argv[1],float(sys.argv[2]); T=[Taste.load(f"{H}/run/taste_{k}_1.npz") for k in("frame","net")]; W=bench.P[name](); g=np.random.default_rng(1); D=begin(W); b=rebuild(D,T,g,3*sec,shake=60); b=steep(b,g,sec); u=b.use(b.m[0].v); on=np.ones(u.shape[1],bool) if W.own is None else (W.own<0)|(b.z>0)[np.maximum(W.own,0)]; u=np.where(on,u,0).max(0); tight=np.flatnonzero(u>.97); order=np.argsort(-u); print(name,"price",round(b.price,4),"| things asked",len(u),"| near their limit in the design:",len(tight))
def loosened(keep,soft): # keep: which measures stay; soft: factor on the room of each
    V=copy.copy(W); V.M=W.M[keep]; s=soft[keep]
    if np.isscalar(W.hi): V.M=V.M/s[:,None]; V.own=None if W.own is None else W.own[keep]
    else: V.lo=(W.mid-(W.mid-W.lo[keep])*s); V.hi=W.hi[keep]
    return V
R=dict(price=b.price,asked=int(len(u)),tight=int(len(tight)),each={}); one=np.ones(len(u)); allm=np.arange(len(u))
base=min(steep(Draft(W,b.z),np.random.default_rng(2),sec).price,rebuild(Draft(W,b.z),T,np.random.default_rng(2),sec,shake=60).price)
for i in order[:5]:
    s=one.copy(); s[i]=1.1; V=loosened(allm,s); d=Draft(V,b.z); p=min(steep(d,np.random.default_rng(2),sec).price,rebuild(d,T,np.random.default_rng(2),sec,shake=60).price); nm=(f"joint {W.w.joints[W.w.free[i]//W.w.d]+1}" if W.own is None or W.own[i]<0 else f"strength of part {W.own[i]+1}"); R["each"][nm]=[float(u[i]),1-p/base]; print(f"  {nm}: used {u[i]:.3f}; a tenth more room there saves {1-p/base:.2%}",flush=True)
keep=order[:max(len(tight),3)]; V=loosened(keep,one); t=time.process_time(); d=rebuild(begin(V),T,np.random.default_rng(3),2*sec,shake=60); f=Draft(W,d.z); full=rebuild(begin(W),T,np.random.default_rng(3),2*sec,shake=60); R["few"]=dict(kept=int(len(keep)),price=d.price,breach_of_all=f.breach,price_all=full.price); print(f"  with only {len(keep)} of {len(u)} things asked kept in mind: price {d.price:.4f}, what was left out is broken by {f.breach:.2g} (all kept: {full.price:.4f})"); json.dump(R,open(f"{H}/run/rethink_{name}.json","w"),default=float)
