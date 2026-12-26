"""After the verdict (not in PLAN.md).  a) where the two counts differ   b) what the unaided answers of layer 5 were built from   python3 look.py run"""
import sys,json,ast,random,collections
from world import *
P=lambda s:s if s=="x" or s=="'x'" else ast.literal_eval(s); D=sys.argv[1]; G.set_domain("int"); r=random.Random(5); X=[r.randrange(1024,10**6) for _ in range(4000)]; t=collections.Counter(); tot=collections.Counter()
for k in(1,2,3,4):
    d=json.load(open(f"{D}/w{k}.json")); C=[P(s) for s in d["concepts"]]; C=["x" if c=="'x'" else c for c in C]; G.HIDDEN=C; I=[P(s) for s in d["inv"]]; lv=d["levels"]; law={}
    for i,s in d["solved"].items():
        for j,q in enumerate(I):
            if repr(q)==s["prog"] and j not in law: law[j]=lv[int(i)]
    for n,q in d["passes"].items():
        if not isinstance(q,dict): continue
        J=I+[tuple(e) for e in q["extra"]]
        for i,s in q["solved"].items():
            p=P(s["prog"]); bad=sum(G.safe(p,x,J)!=G.safe(C[int(i)],x,C) for x in X)
            if bad: print(f"world {k}, pass '{n}', task {i} (layer {lv[int(i)]}), {s['via']}: wrong on {bad} of 4000 large inputs")
            if n=="plain l5+e5" and lv[int(i)]==5 and int(i) in d["eval"]:
                u=refs(p); L={law.get(j) for j in u}; key="calls a learned law of layer 5" if 5 in L else "of layer 3" if 3 in L else "of layer 1 only" if L else "no learned law"; t[k,key]+=1; tot[key]+=1
    e=[i for i in d["eval"] if lv[i]==5]; print(f"world {k}: learned layer 1/3/5:",[sum(lv[int(i)]==l for i in d["solved"]) for l in(1,3,5)],"of 5/16/16 | plain layer-5 evaluation by way:",collections.Counter(d["passes"]["plain l5+e5"]["solved"][str(i)]["via"] for i in e if str(i) in d["passes"]["plain l5+e5"]["solved"]))
print(dict(t)); print("all",dict(tot))
