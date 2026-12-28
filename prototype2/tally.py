import json,glob,numpy as np,collections
L=lambda p:[json.load(open(f)) for f in sorted(glob.glob(p))]; ex=1e-12
print("twenty unseen laws, 60 s"); D=collections.defaultdict(dict)
for m in("neumann","p1","operon"):
    for r in L(f"run/law2_{m}_60_1_*.json"): D[r["i"]][m]=r
for m in("neumann","p1","operon"): v=[d[m]["test"] for d in D.values() if m in d]; print(f"  {m:8s} exact {sum(a<ex for a in v)}  below 1e-8 {sum(a<1e-8 for a in v)}  below 1e-4 {sum(a<1e-4 for a in v)} of {len(v)}  cpu {np.mean([d[m]['cpu'] for d in D.values() if m in d]):.0f}")
print("  nearer than operon in",sum(d["neumann"]["test"]<d["operon"]["test"] for d in D.values()),"of",len(D)); [print(f"    {d['neumann']['law']:38s}"+"".join(f"{d[m]['test']:10.0e}" if m in d else "      -" for m in("neumann","p1","operon"))) for i,d in sorted(D.items())]
v=[r["test"] for r in L("run/law_neumann_60_1_*.json")]; print("twenty-four development laws: exact",sum(a<ex for a in v),"of",len(v),"cpu %.0f"%np.mean([r["cpu"] for r in L("run/law_neumann_60_1_*.json")]))
print("stream, 40 s each"); A={m:[r for s in(1,2,3) for r in json.load(open(f"run/stream_{m}_40_{s}.json"))] for m in(0,1)}
for m in(0,1):
    R=A[m]; F=[r for i,r in enumerate(R) if i%10]; print("  memory" if m else "  alone ","exact",sum(r["test"]<ex for r in R),"of",len(R),"| from the second problem on",sum(r["test"]<ex for r in F),"of",len(F),"cpu %.0f, median %.0f"%(sum(r["cpu"] for r in F),np.median([r["cpu"] for r in F])))
    for a,b in((1,4),(4,7),(7,10)): G=[r for i,r in enumerate(R) if a<=i%10<b]; print(f"     place {a+1}-{b}: exact {sum(r['test']<ex for r in G)} of {len(G)}, cpu {np.mean([r['cpu'] for r in G]):.0f}")
try: v=[r["test"] for r in json.load(open("run/stream_operon.json"))]; print("  operon exact",sum(a<ex for a in v),"median %.0e"%np.median(v))
except Exception as e: print(e)
for r in L("run/off_*.json"): print("official",r["problem"],"seed",r["seed"],"ID %.1e OOD %.1e cpu %.0f"%(r["id"],r["ood"],r["cpu"]))
for r in L("run/rate_*.json"): print("rate",r["rate"][:40],"ID %.1e OOD %.1e cpu %.0f"%(r["id"],r["ood"],r["cpu"]))
