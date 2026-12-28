import json,glob,numpy as np,collections,sys
D=collections.defaultdict(dict)
for f in glob.glob("run/real_*.json"): r=json.load(open(f)); D[r["table"],r["split"]][r["method"]]=r
M=sys.argv[1].split(","); T=sorted({k[0] for k in D}); g=lambda t,m,ks:[D[t,k][m]["test"] for k in ks if m in D[t,k]]
print(f"{'table':24s}"+"".join(f"{m:>22s}" for m in M)+"     hidden rows: random (median of 3) | edge")
W=collections.Counter()
for t in T:
    print(f"{t:24s}"+"".join(f"{np.median(g(t,m,['random0','random1','random2'])):13.4f} {(g(t,m,['edge']) or [np.nan])[0]:8.3f}" for m in M))
for a in M[1:]:
    for s,ks in(("random",("random0","random1","random2")),("edge",("edge",))): d=[(D[t,k][M[0]]["test"],D[t,k][a]["test"]) for t in T for k in ks if M[0] in D[t,k] and a in D[t,k]]; print(f"{M[0]} against {a}, {s}: nearer in {sum(x<y for x,y in d)} of {len(d)}; geometric mean of the ratio {np.exp(np.mean([np.log(min(x,1e3)/min(y,1e3)) for x,y in d])):.2f}")
