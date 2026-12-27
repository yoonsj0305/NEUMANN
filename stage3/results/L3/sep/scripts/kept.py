import json, glob, collections
D="/home/claude/neumann/stage3/results/L3/sep/"
truth={}
for st,v in json.load(open(D+"sep_truth.json")).items():
    for o in v: truth[st,o["id"]]=o["judged"]
R=collections.defaultdict(collections.Counter); trans=collections.defaultdict(collections.Counter); hist=collections.Counter()
act=collections.defaultdict(lambda:[0,0,0,0]); wrongk=collections.defaultdict(collections.Counter)
for f in sorted(glob.glob(D+"runs/*.json")):
    d=json.load(open(f)); st=d["stream"]
    for r in d["runs"]:
        if r["arm"].startswith("RESET"): continue
        k=(r["arm"],r["factor"]); ok={t["id"]:(None if t["p"] is None else t["p"]==truth[st,t["id"]]) for t in r["tasks"]}
        for x in r["items"]:
            R[k][x["kind"]]+=1; R[k][x["kind"]+" used"]+=bool(x["used_by"]); R[k][x["kind"]+" work"]+=x["apps"]
            R[k][x["kind"]+" used by a right answer"]+=any(ok[u] for u in x["used_by"])
        for t in r["tasks"]:
            if t["p"] is None: continue
            kind="none" if not t["u"] else "from right" if all(ok["A"+u.split("A")[1].split("_")[0]] for u in t["u"]) else "from wrong"
            wrongk[k][(kind,"right" if ok[t["id"]] else "wrong")]+=1
for k in R:
    if k[0] in("C-4","C-5","C-5S") and k[1] in (0.05,1,4): print(k,dict(R[k])); print("     answers by knowledge source",{f"{a}/{b}":v for (a,b),v in sorted(wrongk[k].items())})
