import sys,json,collections,statistics as st,math
sys.path.insert(0,"."); import a6; X=a6.X; B="/home/claude/neumann/stage3/results/L3/"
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
def grp(a):
    if a not in F: return "no finite recurrence known"
    Q=F[a][1]; d=sum(x*m for x,m,_ in Q); return "order<=3" if d<=3 else "order>=4"
for NAME in ("ABS","SEP"):
    C={a:r for a,r in json.load(open(f"cmp_{NAME}.json"))}; b=base(NAME); un=[a for a in C if not b[a]["20"][1]]; N=len(C)
    print("==",NAME,N,"engine at 20 s: right",sum(v["20"][0] for v in b.values()),"wrong",sum(v["20"][1] and not v["20"][0] for v in b.values()),"open",len(un),*(["| 80 s right",sum(v["80"][0] for v in b.values()),"wrong",sum(v["80"][1] and not v["80"][0] for v in b.values())] if NAME=="SEP" else []))
    def res(name,K=10):
        o={}
        for a in C:
            r=C[a][name]
            if name.startswith("flat"): o[a]=(r[0],r[1])
            else: L=r[:K]; h=next((x for x in L if x[1] is not None),None); o[a]=(sum(x[0] for x in L),None if h is None else h[1])
        return o
    A={"signal 3":res("signal",3),"signal 5":res("signal",5),"signal 10":res("signal"),"random 10":res("random"),"flat 6":res("flat6"),"flat 8":res("flat8")}
    for n,o in A.items():
        R={a for a in un if o[a][1]}; W=[a for a in un if o[a][1] is False]
        print(n.ljust(10),"new right",len(R),f"({100*len(R)/N:.1f}%p)","new wrong",len(W),"mean work %.2g"%st.mean(v[0] for v in o.values()),dict(collections.Counter(grp(a) for a in R)),*(["| not solved at 80 s either",sum(1 for a in R if not b[a]["80"][0])] if NAME=="SEP" else []))
    S={a for a in un if A["signal 10"][a][1]}
    for n in ("flat 6","flat 8","random 10"):
        G={a for a in un if A[n][a][1]}; x,y=len(S-G),len(G-S); m=x+y; p=min(1,2*sum(math.comb(m,i) for i in range(0,min(x,y)+1))/2**m) if m else 1; print("  signal only",x,n,"only",y,"both",len(S&G),"sign test p=%.2g"%p)
    if NAME=="SEP":
        import gzip; D=json.load(gzip.open(B+"extfail/fast3.json.gz"))
        for n in ("learned | greedy","unlearned <=2 | greedy"):
            print("  design chat's",n,"at 10 tables: new right",sum(1 for a in un if D[n][a][0] is True and D[n][a][1]<=10),"wrong",sum(1 for a in un if D[n][a][0] is False and D[n][a][1]<=10))
        G={a for a in un if any(D[n][a][0] is True and D[n][a][1]<=10 for n in ("learned | greedy","unlearned <=2 | greedy"))}; print("  signal only",len(S-G),"theirs only",len(G-S),"both",len(S&G))
