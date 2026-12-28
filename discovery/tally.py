import json,glob,numpy as np,collections
g=lambda p:[json.load(open(f)) for f in sorted(glob.glob(p))]; f=lambda v:" ".join(f"{x:.0e}" for x in v)
print("official four, 300 CPU s, seeds; NMSE on the authors' tables")
for d in("bactgrow","oscillator1","oscillator2","stressstrain"):
    for n,p in(("neumann",f"run/off_{d}_300_*_1.json"),("no network",f"run/off_{d}_300_*_0.json"),("operon",f"run/operon_{d}_300_*.json")):
        R=g(p)
        if R: print(f"  {d:12s} {n:10s} ID median {np.median([r['id'] for r in R]):.1e} [{f([r['id'] for r in R])}]  OOD median {np.median([r['ood'] for r in R]):.1e} [{f([r['ood'] for r in R])}]  cpu {np.mean([r['cpu'] for r in R]):.0f}")
L=collections.defaultdict(dict)
for m in("neumann","operon"):
    for r in g(f"run/law_{m}_60_1_*.json"): L[r["i"]][m]=r
print("rearranged physics laws (ours), 60 CPU s",len(L)); B=[v for v in L.values() if len(v)==2]
for t in(1e-20,1e-12,1e-8,1e-4): print(f"  below {t:.0e}:",{m:sum(v[m]["test"]<t for v in B) for m in("neumann","operon")},"of",len(B))
print("  neumann nearer in",sum(v["neumann"]["test"]<v["operon"]["test"] for v in B),"| cpu",{m:round(float(np.mean([v[m]["cpu"] for v in B]))) for m in("neumann","operon")}); [print(f"   {v['neumann']['law']:40s} {v['neumann']['test']:.0e}  {v['operon']['test']:.0e}") for k,v in sorted(L.items()) if len(v)==2]
