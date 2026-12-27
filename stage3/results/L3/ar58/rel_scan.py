import re, glob, os, collections, json, pickle
seen=set()
for f in ("results/L3/ar53/oeis_tasks.json","results/L3/ar54/oeis54_tasks.json","results/L3/ar55/f55r_tasks.json"):
    seen|={o["id"] for o in json.load(open(f))["tasks"]}
D={}
for blk in ["A000","A001","A002","A003","A004","A005","A006","A007","A008","A009"]:
    for p in glob.glob(f"/tmp/oeischk/oeisdata/seq/{blk}/A*.seq"):
        txt=open(p).read(); aid=os.path.basename(p)[:-4]
        kw=set((re.findall(r"^%K \S+ (.*)$", txt, re.M) or [""])[0].split(","))
        try:
            vals=[int(v) for v in "".join(re.findall(r"^%[STU] \S+ (.*)$", txt, re.M)).replace(" ","").strip(",").split(",") if v]
            off=int(re.findall(r"^%O \S+ (-?\d+)", txt, re.M)[0])
        except Exception: continue
        if "nonn" in kw and not kw & {"fini","dead","dumb","word","cons","tabl","tabf"} and len(vals)>=31 and off>=0 and max(vals[:31])<=10**15 and aid not in seen:
            D[aid]={"off":off,"vals":vals[:41],"blk":blk,"N":(re.findall(r"^%N \S+ (.*)$", txt, re.M) or [""])[0]}
idx=collections.defaultdict(list)
for a,d in D.items():
    v=d["vals"]
    for s in range(0,3):
        key=tuple(v[s:s+12])
        if len(set(key))>3: idx[key].append((a,s))
pairs=[]
for a,d in D.items():
    if d["blk"] not in ("A007","A008","A009"): continue
    v=d["vals"]; dv=[v[i]-v[i-1] for i in range(1,len(v))]
    if min(dv[:30])<0: continue
    for s in range(0,3):
        key=tuple(dv[s:s+12])
        for b,sb in idx.get(key,[]):
            if b!=a and dv[s:s+28]==D[b]["vals"][sb:sb+28]: pairs.append((a,b,s,sb))
print(len(D), "delta pairs", len(pairs), "dependents", len({p[0] for p in pairs}))
dep={}
for a,b,s,sb in pairs: dep.setdefault(a,[]).append(b)
chains=[(a,b,c) for a in dep for b in dep[a] for c in dep.get(b,[])]
print("chains len3", len(chains))
pickle.dump((D,pairs),open("/tmp/rel.pkl","wb"))
for a,b,s,sb in pairs[:12]: print(a, D[a]["N"][:50], "| Δ =", b, D[b]["N"][:40])
