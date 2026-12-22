import json, collections, sys
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_sep_judge as J
truth,data=J.load(True)
S=("REL","REV","UNREL","REL59","HID59","UNREL59")
N={s:json.load(open(f"/home/claude/neumann/stage3/results/L3/phaseC/act/need_{s}.json")) for s in S}
R={(s,r["arm"],r["factor"]):r for s in S for r in data[s]["runs"]}
def score(rows,s):
    v={t["id"]:J.verdict(t["p"],truth[s][t["id"]],t.get("unk")) for t in rows}
    return {i for i,x in v.items() if x==J.V},{i for i,x in v.items() if x==J.W},sum(t["a"] for t in rows)
print("%-6s %-10s solved wrong work   by stream"%("budget","arm"))
for f in (0.05,0.15,0.5,1,4):
    base={}
    for a in ("C-4","C-5S","RESET-5"):
        z={s:score(R[s,a,f]["tasks"],s) for s in S}; base[a]=z
        print(f"x{f:<5g} {a:10s} {sum(len(z[s][0]) for s in S):4d} {sum(len(z[s][1]) for s in S):4d} {sum(z[s][2] for s in S)/1e9:7.2f}G", [len(z[s][0]) for s in S])
    for n in ("W30","all kept"):
        z={s:score(N[s][f"{n} x{f:g}"],s) for s in S}
        lost=[(s,i) for s in S for i in sorted(base["C-5S"][s][0]-z[s][0])]; gain=[(s,i) for s in S for i in sorted(z[s][0]-base["C-5S"][s][0])]
        nw=[(s,i) for s in S for i in sorted(z[s][1]-base["C-5S"][s][1])]
        km=[(s,i) for s in S for i in sorted(base["RESET-5"][s][0]-z[s][0])]
        both=sum(t["a"] for s in S for t in N[s][f"{n} x{f:g}"] if t["id"] in z[s][0]&base["C-5S"][s][0]); bb=sum(t["a"] for s in S for t in R[s,"C-5S",f]["tasks"] if t["id"] in z[s][0]&base["C-5S"][s][0])
        nd=[N[s][f"{n} x{f:g} totals"]["need"] for s in S]
        print(f"x{f:<5g} {n:10s} {sum(len(z[s][0]) for s in S):4d} {sum(len(z[s][1]) for s in S):4d} {sum(z[s][2] for s in S)/1e9:7.2f}G", [len(z[s][0]) for s in S], f"solved by both: work x{both/bb:.3f} | matching {sum(x[2] for x in nd)/1e9:.3f}G")
        print("        lost vs C-5S",lost); print("        gained",gain); print("        new wrong",nw); print("        K- (solved without any knowledge, not here)",km)
