"""does the interpreter agree with the program? Only on arm N and only on the 46 tasks outside both gate sets, so that nothing of the gate is counted here. python3 check.py"""
import json,glob; from laws import *
S="../results/L3/"; Q=set(json.load(open(S+"midq/cause.json"))); old=set()
for a in("FIX","STD","RES","RES_RETAIN"): old|={r["id"] for r in json.load(open(S+f"ar59/lruns/eval_{a}.json"))["rows"] if r["verdict"]=="VERIFIED"}
n=same=0
for f in glob.glob("../mid1/run1/N.*.jsonl"):
    for l in open(f):
        r=json.loads(l)
        if r["id"] in Q or r["id"] in old or not r["law"]: continue
        E=[(json.loads(e["input"]),json.loads(e["target"])) for e in json.load(open(S+f"ar59/listfn/{r['id']}.json"))["examples"][:32]]; E=[(x,y if isinstance(y,list) else [y]) for x,y in E]; p=P(r["law"]).frame(); g=[run(p,x)==y for x,y in E]; n+=1; ok=all(g[:16]) and (all(g[16:])==(r["v"] in(1,-3)) or r["v"]==-2); same+=ok
        if not ok: print(r["id"],r["v"],r["law"],g)
print("laws re-run",n,"in agreement",same)
