"""python3 tally.py methods,... [seeds] [seconds]    medians over seeds; p3, operon, net, book, p2 are read from prototype 3's record of the same hidden rows"""
import json,glob,sys,os,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); import data
M=sys.argv[1].split(","); seeds=[int(s) for s in (sys.argv[2] if len(sys.argv)>2 else "1,2").split(",")]; T=list(data.NEW if os.environ.get("NEW") else data.T); R={}
for m0 in M:
    m,key=(m0.split(":")+["said"])[:2]
    for t in T:
        for s in seeds:
            old=m in("p3","operon","net","book","p2") and not os.environ.get("NEW"); F=glob.glob(f"{H}/../prototype3/run/cmp_{m}_{t.replace(' ','-')}_60_{s}.json" if old else f"{H}/run/cmp_{m}_{t.replace(' ','-')}_*_{s}.json")
            for f in F[:1]:
                r=json.load(open(f))
                for q in("random","edge"):
                    if q in r and r[q].get("test") is not None: R.setdefault((m0,t,q),[]).append((r[q].get(key,r[q]["test"]),r[q].get("cover",r[q].get("inband",np.nan)),r[q].get("score",np.nan),r[q].get("cpu",np.nan)))
g=lambda m,t,q,i=0:float(np.median([z[i] for z in R[m,t,q]])) if (m,t,q) in R else np.nan
for q in("random","edge"):
    print(q.ljust(22)+"".join(m.rjust(11) for m in M)+"   covered / interval score"); 
    for t in T: print(t.ljust(22)+"".join(("%.4f"%g(m,t,q)).rjust(11) for m in M)+"   "+" ".join("%.2f/%.2f"%(g(m,t,q,1),g(m,t,q,2)) for m in M if not np.isnan(g(m,t,q,2))))
    for m in M[1:]: z=np.array([np.log(g(M[0],t,q)/g(m,t,q)) for t in T]); z=z[np.isfinite(z)]; print(f"  {M[0]} against {m}: nearer in {(z<0).sum()} of {len(z)}, error ratio {np.exp(z.mean()):.2f} (median {np.exp(np.median(z)):.2f})")
    for m in M:
        c=[z[1] for t in T for z in R.get((m,t,q),[])]; w=[z[2] for t in T for z in R.get((m,t,q),[])]
        if np.isfinite(c).any(): print(f"  {m}: covered {np.nanmean(c):.3f} (should be .95), interval score median {np.nanmedian(w):.2f}, cpu {np.nansum([z[3] for t in T for z in R.get((m,t,q),[])]):.0f}")
