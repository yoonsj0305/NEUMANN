import json, sys, collections
sys.path.insert(0,"/home/claude/neumann/stage3")
import l3pc_sep_judge as J
D="/home/claude/neumann/stage3/results/L3/sep/"; tr=json.load(open(D+"sep_truth.json"))
d=json.load(open(D+"runs/LINK3.json")); truth={o["id"]:o["judged"] for o in tr["LINK3"]}
T={(r["arm"],r["factor"]):{t["id"]:t for t in r["tasks"]} for r in d["runs"]}
ids=[t["id"] for t in d["runs"][0]["tasks"]]
for i in ("A115067","A117855","A101353"):
    for a in ("RESET-5","C-4","C-5","C-5S"):
        t=T[a,1][i]; print(i,a,J.verdict(t["p"],truth[i])[:3],t["z"],round(t["a"]/1e6),"act",t["act"],"k",round(t["k"]/1e6),t["s"],t["u"],"formed",t["nf"],"kept",t["ne"])
# first difference between C-5 and C-5S in LINK3 at 20 s
for i in ids:
    a,b=T["C-5",1][i],T["C-5S",1][i]
    if a["s"]!=b["s"]: print("differs",i,ids.index(i),J.verdict(a["p"],truth[i])[:3],a["s"],"|",J.verdict(b["p"],truth[i])[:3],b["s"], "acts",a["act"],b["act"])
# all losses under C-5S: solved with knowledge emptied?
allT={}
G=json.load(open(D+"judgment.json"))
for k,v in G["against C-4"].items(): print(k,{x:len(y) if isinstance(y,(list,dict)) else y for x,y in v.items()})
