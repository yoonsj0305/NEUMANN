"""python3 safe.py <problem> <seconds> <seeds> <relax> : the cheapest design that also holds when any one part fails"""
import sys; from invent import *; import bench
name,sec,seeds,relax=sys.argv[1],float(sys.argv[2]),[int(s) for s in sys.argv[3].split(",")],float(sys.argv[4]); f=f"{H}/run/safe_{name}.json"; R=json.load(open(f)) if os.path.exists(f) else {}; 
for way in ("both","other","blind","hand","anneal"):
    for s in seeds:
        k=f"{way} {sec:g} {s}"
        if k in R: continue
        W=bench.P[name](); D=begin(W); b=trusty(D,way,np.random.default_rng(s),sec,relax,bench.habit(way,W) if way in("both","other") else None)
        if b is None: print("even the strongest does not hold"); sys.exit()
        # checked in full: every failure solved
        bad=0
        for e in np.flatnonzero(b.z>0): r=b.Rz[np.arange(W.w.E),b.z].copy(); r[e]=np.inf; S=W.w.solve(r); on=(b.z>0)&(np.arange(W.w.E)!=e); x=b.over(S.u[:,W.w.free]@W.M.T,on if W.own is not None else None,relax)[0]; bad+=float(np.sum(x))>1e-4 or not S.stands()
        R[k]=dict(price=b.price,parts=int((b.z>0).sum()),fails=int(bad),minded=b.minded); json.dump(R,open(f,"w"))
    v=[R[f"{way} {sec:g} {s}"] for s in seeds]; print(name,way,[round(x["price"],3) for x in v],"parts",[x["parts"] for x in v],"failures it does not survive",[x["fails"] for x in v],"failures kept in mind",[x["minded"] for x in v],flush=True)
