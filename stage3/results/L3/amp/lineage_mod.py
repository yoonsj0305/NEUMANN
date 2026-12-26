import json,re
B="/home/claude/neumann/stage3/results/L3/"; t=json.load(open(B+"sep/sep_truth.json")); f=json.load(open(B+"sep/sep_fit.json")); J={z["id"]:z["judged"] for s in t for z in t[s]}
def dep(budget):
    """{answer right with the engine's own knowledge and not without it: generation}"""
    G={}
    for s in f:
        gen={}
        for r in json.load(open(B+f"knowval/runs/{s}_C2c_{budget}.json"))["rows"]:
            z=re.findall(r"z=[LF](A\d+)",r["OWN"]["s"] or ""); g=0
            if r["OWN"]["p"]==J[r["id"]] and r["NONE"]["p"]!=J[r["id"]] and z: g=1+max(gen.get(a,0) for a in z); G[r["id"]]=g
            gen[r["id"]]=g
    return G
