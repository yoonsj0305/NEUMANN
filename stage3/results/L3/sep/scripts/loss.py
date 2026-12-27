import json, sys, collections
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_sep_judge as J
D="/home/claude/neumann/stage3/results/L3/sep/"
tr=json.load(open(D+"sep_truth.json"))
for st in ("LINK2","LINK3","LINK4"):
    d=json.load(open(D+f"runs/{st}.json")); truth={o["id"]:o["judged"] for o in tr[st]}
    T={(r["arm"],r["factor"]):{t["id"]:t for t in r["tasks"]} for r in d["runs"]}
    I={(r["arm"],r["factor"]):{x["n"]:x for x in r["items"]} for r in d["runs"]}
    for i in {"LINK2":["A070866","A062026"],"LINK3":["A118002","A118003"],"LINK4":["A158639"]}[st]:
        print("==",st,i)
        for a in ("RESET-4","C-4","C-5","C-4S","C-5S"):
            t=T[a,1][i]; print("  %-7s %-3s size %s work %.0fM active %d offered %d knowledge work %.0fM"%(a,J.verdict(t["p"],truth[i])[:3],t["z"],t["a"]/1e6,t["act"],t["sup"],t["k"]/1e6),t["s"],"uses",t["u"])
        x=[c for c in d["causes"] if c["id"]==i and c["arm"] in("C-5S","C-5")]
        if not x: continue
        x=x[-1]; print("   cells for",x["arm"],x["factor"])
        print("   missing",x["missing"]); print("   added",x["added"][:14], len(x["added"]))
        for n,c in x["cells"].items(): print("     %-22s"%n,"".join("Y" if q["p"]==truth[i] else "-" if q["p"] is None else "W" for q in c),[round(q["a"]/1e6) for q in c],c[2]["u"])
