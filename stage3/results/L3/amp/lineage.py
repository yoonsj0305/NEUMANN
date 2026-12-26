# recorded lineage, no new run: a dependent answer is right with the engine's own knowledge and not right without it (same budget). Generation = 1 + the generation of the source of the knowledge it uses
import json,re,collections,sys
B="/home/claude/neumann/stage3/results/L3/"; t=json.load(open(B+"sep/sep_truth.json")); f=json.load(open(B+"sep/sep_fit.json")); J={z["id"]:z["judged"] for s in t for z in t[s]}
def run(budget):
    tot=collections.Counter(); ex=[]; lost=0; used=0; kids=collections.defaultdict(list)
    for s in f:
        d=json.load(open(B+f"knowval/runs/{s}_C2c_{budget}.json")); gen={}
        for r in d["rows"]:
            n,o=r["NONE"],r["OWN"]; no=n["p"]==J[r["id"]]; ok=o["p"]==J[r["id"]]; z=re.findall(r"z=[LF](A\d+)",o["s"] or "")
            if ok and z: used+=1
            if no and not ok: lost+=1
            if ok and not no:
                src=[gen.get(a,0) for a in z]; g=1+max(src) if z else 0; gen[r["id"]]=g if z else 0; tot[s[:-1],g if z else "no knowledge in it"]+=1
                for a in z: kids[a].append((r["id"],g))
                if g>=2: ex.append((s,r["id"],g,o["s"]))
            else: gen[r["id"]]=0
    return tot,used,lost,ex,kids
for b,n in (("0.15","3 s"),("1","20 s"),("4","80 s")):
    tot,used,lost,ex,kids=run(b); print(n,"right answers that contain knowledge",used,"| dependent answers by generation",dict(tot),"| lost",lost,"| sources with a dependent child",len(kids),"most children",max((len(v) for v in kids.values()),default=0))
    for e in ex: print("   ",e)
L=json.load(open(B+"abs/truth.json"))
print("ABS LAW arm (whole answers kept), learning streams")
for kind in ("W","U","E"):
    c=collections.Counter(); ex=[]
    for g in range(1,11):
        try: a=json.load(open(B+f"abs/runs/law_{kind}{g}.json")); r=json.load(open(B+f"abs/runs/learn_{kind}{g}.json"))["RESET"]["tasks"]
        except FileNotFoundError: continue
        P=L[f"{kind}{g}"]["problems"]; T=a["tasks"] if isinstance(a,dict) and "tasks" in a else a[0].get("tasks") if isinstance(a,list) and isinstance(a[0],dict) else None
        if T is None: print(type(a), list(a)[:5] if isinstance(a,dict) else a[0].keys()); break
    print(kind,c)
