import json,sys,collections,statistics as st
sys.path.insert(0,"."); import a6; X=a6.X; M=X.load("ABS"); B="/home/claude/neumann/stage3/results/L3/abs/"
T=json.load(open(B+"truth.json")); base={}
for g in ("E1","E2","E3","E4","E5"):
    for e in json.load(open(B+f"runs/eval_{g}.json")):
        if e["arm"]=="RESET" and e["n"]==0:
            for r in e["rows"]: base[r["id"]]=(r["p"][0]==T[g]["problems"][r["id"]]["judged"], r["p"][0] is not None, r)
    for r in json.load(open(B+f"runs/learn_{g}.json"))["RESET"]["tasks"]: base[r["id"]]=(r["p"]==T[g]["problems"][r["id"]]["judged"], r["p"] is not None, r)
S={a:(n,r) for a,n,r in json.load(open("sim.json"))}; cl=collections.defaultdict(list)
for a in S: cl[M[a]["class"]].append(a)
print("problems",len(S),"base solved at 20 s",sum(v[0] for v in base.values()),"wrong",sum(v[1] and not v[0] for v in base.values()))
def use(a,name,K):
    L=S[a][1][name][:K]; w=sum(x[0] for x in L); h=next((x for x in L if x[1] is not None),None); return w,None if h is None else h[1]
for name in ("signal","random"):
    for K in (3,10,30):
        U={a:use(a,name,K) for a in S}; un=[a for a in S if not base[a][1]]
        right=[a for a in un if U[a][1]]; wrong=[a for a in un if U[a][1] is False]
        print(name.ljust(7),"first",K,"tables: work per problem median %.2g mean %.2g"%(st.median(u[0] for u in U.values()),st.mean(u[0] for u in U.values())),"| among the",len(un),"the engine left open: right",len(right),"wrong",len(wrong),dict(collections.Counter(M[a]["class"] for a in right)),"wrong by class",dict(collections.Counter(M[a]["class"] for a in wrong)),"| work until the right answer, mean %.2g"%(st.mean(U[a][0] for a in right) if right else 0))
q=collections.Counter()
for a in S:
    L=S[a][1]["signal"][:10]; h=next((x for x in L if x[1]),None)
    if h and not base[a][1]: q[(h[3],"farther value" if isinstance(h[4],int) else "term")]+=1
print("inverse used",q)
