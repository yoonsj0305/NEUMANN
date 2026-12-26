"""Counting only. Eight of the ten worlds were judged before the cap ended the runs (c15 and c20 are missing)."""
import json,itertools; R=json.load(open("run/box1_a.json"))+json.load(open("run/box1_b.json")); un=sum(len(r["unspoken"]) for r in R); print("worlds",[r["world"] for r in R],"unspoken laws",un,"with two unsolved callers or more",sum(len(v)>=2 for r in R for v in r["callers"].values()))
F={k:[(r["world"],l) for r in R for l in sorted({x for q in r["judged"][k] for x in q if x in r["unspoken"]})] for k in R[0]["judged"]}; [print("STORE",k,len(v),v) for k,v in F.items()]
print("if the two missing worlds had given every law:",len(F["concept"])+8,"of 40, needed 13.3")
t=b=n=0; ps=0
for r in R:
    C=[set(v) for v in r["callers"].values()]; left=sorted({x for c in C for x in c}|{q[3] for q in r["margins"]}|{q[4] for q in r["margins"]}); m=r["margins"][0]; s=any({m[3],m[4]}<=c for c in C); L=r["left"]; k=sum(any({x,y}<=c for c in C) for x,y in itertools.combinations(left,2)); base=k/(L*(L-1)/2); t+=s; n+=1; b+=base; print(r["world"],"first relation",m[3:5],"margin",m[0],"shares an unspoken law",s,"| pairs that do",round(base,2),"| all ten:",sum(any({q[3],q[4]}<=c for c in C) for q in r["margins"]),"of",len(r["margins"]),"| chance",r["chance"])
print("first relation real",t,"of",n,"| expected by drawing pairs",round(b,1))
U=[dict(q,w=r["world"]) for r in R for q in r["reuse"]]; pc=lambda k:sum(q[k]/q["of"] for q in U)/len(U)*100; print("problems",len(U),"right on questions nobody asked, mean %",{k:round(pc(k),1) for k in("the problem itself","alone","one side","both sides")})
def cmp(a,b): return sum(q[a]>q[b] for q in U),sum(q[a]<q[b] for q in U)
print("REUSE both against one side",cmp("both sides","one side"),round(pc("both sides")-pc("one side"),1)); 
for q in U: q["best"]=max(q["the problem itself"],q["alone"])
print("USE both against the better of memory and alone",cmp("both sides","best"),round(pc("both sides")-pc("best"),1)); print("(after the fact) alone against memory",cmp("alone","the problem itself"),round(pc("alone")-pc("the problem itself"),1),"| at least half right: memory",sum(q["the problem itself"]>=q["of"]/2 for q in U),"alone",sum(q["alone"]>=q["of"]/2 for q in U),"both",sum(q["both sides"]>=q["of"]/2 for q in U))
print("INSIDE tried",sum(len(r["inside"]) for r in R),"found",sum(e["found"] for r in R for e in r["inside"]),"| CHAIN",sum(len(r.get("then") or {}) for r in R)); print("first pass solved and right",sum(v is True or v==1 for r in R for v in r["solved"].values()),"wrong",sum(not v for r in R for v in r["solved"].values()))
