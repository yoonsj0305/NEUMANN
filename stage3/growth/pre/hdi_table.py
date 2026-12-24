"""What HDI's own published result tables say about one random start. Reading only; the code is not run. python3 -I hdi_table.py <repo>  (github.com/adh18/HiddenDynamicsInference dfa49bcc)
A start is 'near' when its error on the shown data is at most 2 times the smallest error any start of the same degrees reached (noise floor for FitzHugh-Nagumo at 10% noise)."""
import csv,sys,math,collections
def rd(f): r=csv.reader(open(f),delimiter="\t"); h=next(r); return h,[x for x in r]
fl=lambda x:float("nan") if x in("NaN","") else float(x)
for nm,f,k in(("FitzHugh-Nagumo, w hidden, 10% noise","fhn_2D_noise10",2),("Lorenz, x and y seen, z hidden, no noise","lorenz_3D_noise0",3)):
    h,R=rd(f"{sys.argv[1]}/examples/{f}_sweep_results.csv"); G=collections.defaultdict(list); it=h.index("train_loss"); te=h.index("test_delay_loss") if k==2 else h.index("validation_loss")
    for r in R: G[tuple(int(float(z)) for z in r[:k])].append((fl(r[k]),fl(r[it]),fl(r[te])))
    print("==",nm,"| starts in the table",len(R),"| penalties",sorted({a for v in G.values() for a,_,_ in v})); allb=min(b for v in G.values() for _,b,_ in v if b==b); print("   smallest error of all",f"{allb:.3g}")
    for d in sorted(G):
        v=G[d]; ok=[b for _,b,_ in v if b==b and math.isfinite(b)]; m=min(ok); near=sum(b<=2*m for b in ok); good=sum(b<=2*allb for b in ok); by=collections.Counter(a for a,b,_ in v); hit=collections.Counter(a for a,b,_ in v if b==b and b<=2*allb); best=max(by,key=lambda a:hit[a]/by[a])
        print(f"   degrees {d}: starts {len(v)}, finished {len(ok)}, best error {m:.3g} | within 2x of the best of ALL: {good} = {100*good/len(v):.2f}% of starts | best penalty {best:g}: {hit[best]}/{by[best]}")
