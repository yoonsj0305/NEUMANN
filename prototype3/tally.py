"""python3 tally.py [methods]   the comparison table from run/cmp_*.json"""
import json,glob,sys,numpy as np
M=(sys.argv[1] if len(sys.argv)>1 else "p3,p2,operon,net,book").split(); M=M[0].split(",") if len(M)==1 else M
R={}
for f in glob.glob("run/cmp_*.json"):
    r=json.load(open(f)); R.setdefault((r["table"],r["method"]),{})[r["seed"]]=r
def med(t,m,part):
    z=R.get((t,m))
    if not z: return None
    v=[x[part]["test"] for x in z.values() if x[part].get("test") is not None]; return float(np.median(v)) if v else None
T=sorted({t for t,m in R}); print("table".ljust(24)+"".join(f"{m:>11}" for m in M)+"     | edge: "+"".join(f"{m:>9}" for m in M))
for t in T:
    a=[med(t,m,"random") for m in M]; b=[med(t,m,"edge") for m in M]; print(t[:23].ljust(24)+"".join(("%11.4f"%v if v is not None else "%11s"%"-") for v in a)+"     | "+"".join(("%9.4f"%v if v is not None else "%9s"%"-") for v in b))
for part in("random","edge"):
    print(f"\n{part}:")
    for m in M[1:]:
        p=[(med(t,M[0],part),med(t,m,part)) for t in T]; p=[(a,b) for a,b in p if a is not None and b is not None and np.isfinite(a) and np.isfinite(b)]
        if p: print(f"  {M[0]} vs {m}: nearer in {sum(a<b for a,b in p)} of {len(p)} tables; geometric mean of the ratio {np.exp(np.mean([np.log((a+1e-9)/(b+1e-9)) for a,b in p])):.2f}")
z=[json.load(open(f)) for f in glob.glob("run/cmp_p3_*.json")]
if z:
    k=[r["random"].get("k") for r in z if r["random"].get("k") is not None]; cd=[r["random"].get("codes") for r in z if r["random"].get("codes") is not None]
    print(f"\nnumbers that differ between conditions: law {np.mean(k):.2f} on average, the network needed {np.mean(cd):.2f}; the same law survives every hidden part in {np.mean([r['random']['holds']==1 for r in z]):.0%} of runs; inside two bands {np.mean([r['random']['inband'] for r in z]):.0%}")
    e=[r["random"]["explained"] for r in z if r["random"].get("explained")]
    if e: print(f"what differs, said by what is known of the condition: {len(e)} tables, left-out error of those numbers {np.median([np.median(x['err']) for x in e]):.3f} (1.0 = no better than their average)")
