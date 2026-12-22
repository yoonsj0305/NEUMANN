import json
d=json.load(open("/home/claude/neumann/stage3/results/L3/sep/sep_fit.json"))["LINK3"]; ids=[o["id"] for o in d]
print({i:ids.index(i) for i in ("A115067","A116720","A117717","A117855","A118002","A118003")})
r=json.load(open("/home/claude/neumann/stage3/results/L3/sep/runs/LINK3.json"))
for x in r["runs"]:
    if x["factor"]==1 and x["arm"] in ("C-5","C-5S"):
        for it in x["items"]:
            if it["n"] in ("FA115067_0","FA116720_0"): print(x["arm"],it["n"],"used by",it["used_by"],"promoted",it["promoted"])
        for t in x["tasks"]:
            if t["id"] in ("A116720","A117717"): print(x["arm"],t["id"],t["z"],t["s"])
