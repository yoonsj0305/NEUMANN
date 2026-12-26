"""Counting only, from a.json, b.json."""
import json,collections,os; H=os.path.dirname(os.path.abspath(__file__)); O=json.load(open(H+"/a.json"))+json.load(open(H+"/b.json")); A=("own","K","wrong","all","ops")
G={k:{(o["world"],int(n)):z for o in O if k in o for n,z in o[k]["got"].items()} for k in A}; Q={k:{(o["world"],n) for o in O if k in o for n in o[k]["asked"]} for k in A}; wrong_=sum(not z["right"] for g in G.values() for z in g.values()); print("wrong answers in all arms",wrong_)
import re; S={}
for k in A:
    for q,z in G[k].items(): S[q]=(z["need"],z["unknown"])
T=json.load(open(H+"/who.json")); T={tuple(k.split()):v for k,v in T.items()}; T={(w,int(n)):v for (w,n),v in T.items()}
ok=lambda k,q:q in G[k] and G[k][q]["right"]
N=[q for q in T if T[q]["need"]]; print("of the 112:",{k:sum(ok(k,q) for q in N) for k in A})
P=[q for q in T if T[q]["unknown"]==0]; print("2. all known",len(P),{k:sum(ok(k,q) for q in P) for k in("own","K","wrong")},"| inside the 112",len([q for q in P if T[q]["need"]]),{k:sum(ok(k,q) for q in P if T[q]["need"]) for k in("own","K","wrong")})
D=[q for q in T if T[q]["unknown"]==1 and T[q]["callsK"]]; print("3. one unknown call, through a known middle law",len(D),{k:[q for q in D if ok(k,q)] for k in("own","K","wrong")},"new hidden operations",{k:[G[k][q]["new"] for q in D if q in G[k] and G[k][q]["new"]] for k in("own","K","wrong")})
print("4. own, needing a hidden operation",[(q,z["how"],z["uses"]) for q,z in G["own"].items() if z["right"] and z["need"]],"others",[(q,z["how"]) for q,z in G["own"].items() if not z["need"]])
for q,z in G["own"].items(): print("   ",q,z["prog"],z["words"])
C=collections.Counter((("known only" if T[q]["unknown"]==0 else "outside the boxes nothing" if T[q]["out"]==0 else "one left" if T[q]["out"]==1 else "more left")) for q in N); print("all laws, by what is left unknown outside the laws",{c:(sum(ok("all",q) for q in N if (("known only" if T[q]["unknown"]==0 else "outside the boxes nothing" if T[q]["out"]==0 else "one left" if T[q]["out"]==1 else "more left"))==c),n) for c,n in C.items()},"new hidden operations",[(q,z["new"]) for q,z in G["all"].items() if z["new"]],"made",sum(z["how"]=="made" for z in G["all"].values()))
X={k:{q for q in N if ok(k,q)} for k in A}; print("only K",len(X["K"]-X["ops"]-X["own"]),"only ops",len(X["ops"]-X["K"]-X["own"]),"K or ops or own",len(X["K"]|X["ops"]|X["own"]),"all laws but none of these",len(X["all"]-X["K"]-X["ops"]-X["own"]))
print("cpu by arm",{k:round(sum(o["cpu"].get(k,0) for o in O)) for k in("replay",)+A+("machines only",)})
