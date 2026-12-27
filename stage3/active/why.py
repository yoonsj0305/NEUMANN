"""Why is there no middle? For the problems without one: the first thing that stands in the way, from the definitions (nothing is searched)."""
from cuts import *; import collections; C=collections.Counter(); O={(r["world"],r["n"]):r for r in json.load(open("run/check0.json"))}; S=collections.Counter(); ex=[]
for k in range(1,11):
    w=f"s{k}"; M,U,found,P=world(HA+"/../self/worlds",w,HA+f"/../self/run/D_{w}.json"); closes={m:(lambda t:t.learn() and all(t.run(x)==G.run((m,"x"),x,[]) for x in LG))(Table(lambda X,m=m:[G.safe((m,"x"),x,[]) for x in X])) for m in M}
    for n,(f,ff,solved) in P.items():
        r=O[w,n]
        if solved or not r["hidden"]: continue
        U_=U if any(q in U for q in names(f)) else set(M); un=lambda q:any(z in U_ for z in names(q))
        if r["there"]: S["a middle is there"]+=1; S["and the problem shows it"]+=bool(r["seen"]); continue
        if not un(f): C["everything in it is known, only long (not tried)"]+=1; continue
        p=f; wa=0; why=None
        while why is None:
            if p[0] in U_ or (len(p)==3 and un(p[1]) and un(p[2])): break
            if len(p)==2: wa+=1; p=p[1]
            else: k_=1 if un(p[1]) else 2; wa+=1+len(names(p[3-k_])); p=p[k_]
        inner=[q for q in names(p)]; big=any(not closes[z] for z in names(f) if z in U_)
        why="a hidden operation itself has more than 32 situations" if big else "several middles are mixed by cat or il" if len(p)==3 else "more than five known words around it" if wa>5 or r["unknown calls"]==1 else "between two hidden calls stands something no finite table holds"
        C[why]+=1
    KP.clear(); [G.UNARY.pop(q) for q in [q for q in G.UNARY if q[0] in "MK"]]
print(dict(S)); print("no middle:",sum(C.values()),dict(C)); L=[r for r in O.values() if r["hidden"] and not r["solved"]]; print("skeleton of at most ten known words over closed tables",sum(r["pieces"][0]<=10 for r in L if "pieces" in r),"| questions asked by the table alone, solved ones: median",sorted(r["alone"]["asked"] for r in O.values() if r["alone"]["ok"])[13])
a=[r for r in O.values() if r["alone"]["ok"]]; print("alone right",len(a),"needing a hidden operation",sum(r["hidden"] for r in a),"| words of them",sorted(r["words"] for r in a))
