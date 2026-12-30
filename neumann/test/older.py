"""What was not looked at again since prototype 5, once each and small: python3 test/older.py safe|grid|town
safe  a frame of 41 bars that has to stand when any one bar fails (every failure is solved in full at the end)
grid  a real distribution grid: lines exchanged and sizes chosen anew, against where it began
town  the law of pipes learned in one town, used in another with 964 joints that was never seen, from four states and forty instruments"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; OUT=T_+"/../run/older_08.json"; O=json.load(open(OUT)) if os.path.exists(OUT) else {}
from neumann import Neumann; n=Neumann(); w=sys.argv[1]; t=time.process_time()
if w=="safe":
    import bench; W=bench.P["ten2"](); D,a=n.rebuild(W,60.,0); B=[]
    for s_ in (0,1): W=bench.P["ten2"](); B.append(n.rebuild(W,100.,s_,relax=2.)[1])
    r={}
    for k,d in (("cheapest",a),("safe",B[0]),("safe, again",B[1])):
        bad=0
        for e in np.flatnonzero(d.z>0): R=d.Rz[np.arange(W.w.E),d.z].copy(); R[e]=np.inf; S=W.w.solve(R); on=(d.z>0)&(np.arange(W.w.E)!=e); x=d.over(S.u[:,W.w.free]@W.M.T,on if W.own is not None else None,2.)[0]; bad+=float(np.sum(x))>1e-4 or not S.stands()
        r[k]=dict(price=float(d.price),bars=int((d.z>0).sum()),failures_not_survived=int(bad))
elif w=="grid":
    import bench; from invent import Draft; r={}
    for g in ("power33","oberrhein"): W=bench.P[g](); D,b=n.rebuild(W,40.,0); moved=np.flatnonzero((D.z>0)!=(b.z>0)); r[g]=dict(start=float(D.price),found=float(b.price),lines_exchanged=len(moved),breach=float(b.breach),simulator=W.true(b.z) if hasattr(W,"true") else None)
else:
    from cases import water; c=water(1,K=4,m=40,name="ky4"); a=n.whole(c,"ky4",1); r=dict(settled=bool(a.law),how=a.how[0],miss=float(a.miss),joints=int(c.s.w.J),told=[str(z)[:80] for z in c.told],text=a.text[:200])
r["cpu"]=time.process_time()-t; print(w,json.dumps(r,default=float)); O[w]=r; json.dump(O,open(OUT,"w"),indent=0,default=float)
