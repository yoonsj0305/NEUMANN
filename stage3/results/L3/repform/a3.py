# does the factor condition separate the recorded successes from the failures?
import json,gzip,collections,os
B="/home/claude/neumann/stage3/results/L3/"; F=json.load(open("factors.json")); C=json.load(gzip.open(B+"extfail/fast3.json.gz"))
f=json.load(open(B+"sep/sep_fit.json")); t=json.load(open(B+"sep/sep_truth.json")); J={o["id"]:o["judged"] for s in t for o in t[s]}
S=json.load(gzip.open(B+"extfail/sep_laws.json.gz"))
E={}
for s in f:
    for k in ("1","4"):
        for r in json.load(open(B+f"knowval/runs/{s}_C2c_{k}.json"))["rows"]: E.setdefault(r["id"],{})[k]=(r["NONE"]["p"]==J[r["id"]],r["NONE"]["p"] is not None,r["NONE"]["a"])
def grp(a):
    if a not in F: return "no constant-coefficient law known"
    Q=F[a][1]; d=sum(x*m for x,m,_ in Q)
    if d<=3: return "order <=3 after (E-1)"
    return "order >=4, all parts <=3" if max(x for x,m,_ in Q)<=3 else "order >=4, a part of order >=4"
G=collections.defaultdict(list)
for a in J: G[grp(a)].append(a)
arms=["today | greedy","learned | greedy","unlearned <=1 | greedy","unlearned <=2 | greedy"]
print("group".ljust(36),"n   engine20 engine80 |",arms)
for g in sorted(G):
    A=G[g]; print(g.ljust(36),len(A),sum(E[a]["1"][0] for a in A),sum(E[a]["4"][0] for a in A),"|",[sum(1 for a in A if C[m][a][0] is True) for m in arms],"any unlearned/learned:",sum(1 for a in A if any(C[m][a][0] is True for m in C)))
A=G["order >=4, all parts <=3"]; print("split group by order",collections.Counter(sum(x*m for x,m,_ in F[a][1]) for a in A))
no=[a for a in A if not any(C[m][a][0] is True for m in C)]; print("split but never opened",len(no),collections.Counter((sum(x*m for x,m,_ in F[a][1])) for a in no)); 
for a in no[:12]: print(a,F[a],S[a]["cfin"][1])
B4=G["order >=4, a part of order >=4"]; yes=[a for a in B4 if any(C[m][a][0] is True for m in C)]; print("not split but opened",len(yes)); 
for a in yes[:12]: print(a,F[a][0],F[a][1],S[a]["cfin"][1],[C[m][a][2] for m in arms if C[m][a][0]])
