import json,sys
B="/home/claude/neumann/stage3/results/L3/"; f=json.load(open(B+"sep/sep_fit.json")); t=json.load(open(B+"sep/sep_truth.json")); fa=json.load(open(B+"abs/fit.json")); ta=json.load(open(B+"abs/truth.json"))
rows=[]
for s in f:
    J={z["id"]:z["judged"] for z in t[s]}
    for o in f[s]: rows.append((o["id"],s,o["offset"],o["fit"]+J[o["id"]]))
if len(sys.argv)>1:
    for g in ("E1","E2","E3","E4","E5"):
        for k in ("learn","eval"):
            for o in fa[g][k]: rows.append((o["id"],g+k,o["offset"],o["fit"]+ta[g]["problems"][o["id"]]["judged"]))
rows=[r for r in rows if len(r[3])>=30]; open("problems.txt","w").write(f"{len(rows)}\n"+"\n".join(f"{a} {s} {o} "+" ".join(map(str,v[:30])) for a,s,o,v in rows)+"\n"); print(len(rows),len({r[0] for r in rows}))
