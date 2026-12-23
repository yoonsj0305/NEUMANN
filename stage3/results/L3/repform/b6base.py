import sys,json,collections,statistics as st,math
F=json.load(open("factors.json"))
def base(NAME):
    o={}
    if NAME=="ABS":
        T=json.load(open(B+"abs/truth.json"))
        for g in ("E1","E2","E3","E4","E5"):
            for e in json.load(open(B+f"abs/runs/eval_{g}.json")):
                if e["arm"]=="RESET" and e["n"]==0:
                    for r in e["rows"]: J=T[g]["problems"][r["id"]]["judged"]; o[r["id"]]={"20":(r["p"][0]==J,r["p"][0] is not None,r["a"][0])}
            for r in json.load(open(B+f"abs/runs/learn_{g}.json"))["RESET"]["tasks"]: o[r["id"]]={"20":(r["p"]==T[g]["problems"][r["id"]]["judged"],r["p"] is not None,r["a"])}
    else:
        f,t=json.load(open(B+"sep/sep_fit.json")),json.load(open(B+"sep/sep_truth.json")); J={z["id"]:z["judged"] for s in t for z in t[s]}
        for s in f:
            for k,n in (("0.05","1"),("0.15","3"),("0.5","10"),("1","20"),("4","80")):
                for r in json.load(open(B+f"knowval/runs/{s}_C2c_{k}.json"))["rows"]: v=r["NONE"]; o.setdefault(r["id"],{})[n]=(v["p"]==J[r["id"]],v["p"] is not None,v["a"])
    return o
B="/home/claude/neumann/stage3/results/L3/"
