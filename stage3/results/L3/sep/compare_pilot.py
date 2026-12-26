import json,os
D="results/L3/phaseC/sep/runs/"; M={"C-4":("C2c","F0"),"C-5":("C5","F0"),"C-4S":("C2c","E"),"C-5S":("C5","E"),"RESET-4":("C2c","NK"),"RESET-5":("C5","NK")}
n=bad=0; badl=[]
for s in ("REL","REV","UNREL","REL59","HID59","UNREL59"):
    d=json.load(open(f"results/L3/sep/pilot/{s}.json"))
    for r in d["runs"]:
        c,rule=M[r["arm"]]; h=json.load(open(f"{D}{s}_{c}_{rule}_x{r['factor']:g}.json"))
        for x,y in zip(r["tasks"],h["tasks"]):
            n+=1; ok=x["id"]==y["id"] and x["s"]==y["struct"] and x["a"]==y["apps"] and (x["p"] or [])==[v for _,v in y["predictions"]] and x["k"]==y["know_apps"]
            if not ok: bad+=1; badl.append((s,r["arm"],r["factor"],x["id"],x["a"]-y["apps"],x["k"]-y["know_apps"],x["s"]==y["struct"]))
        # same-state probe equals the stream's own answer for C-4
        if r["arm"]=="C-4":
            for x,p in zip(r["tasks"],r["probes"]):
                assert p["C-4"]["s"]==x["s"] and (p["C-4"]["p"] or None)==x["p"], (s,x["id"])
print("task runs compared",n,"different",bad,badl[:10])
print("opened", sorted({o for s in ("REL",) for o in json.load(open(f"results/L3/sep/pilot/{s}.json"))["opened"]}))
