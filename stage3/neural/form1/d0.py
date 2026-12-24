"""gate D0: with the true hidden law the later problems are solved (>= 60%), without any formed state they are not (<= 20%)"""
import sys,json; from later import *
P=[p for p in json.load(open(sys.argv[1])) if p["later"]]; B=float(sys.argv[2]) if len(sys.argv)>2 else 2.; T={"ceil":0,"E":0}; n=0
for p in P:
    L=p["law"]; true=Principle(range(L["k"]),L["tab"],L["m"]); live=L["live"]; m={s:i for i,s in enumerate(live)}; true=Principle(live,[[m[x] for x in L["tab"][s]] for s in live],L["m"])
    a,w=score(p["later"],[true],B); e,we=score(p["later"],[],B); T["ceil"]+=a["right"]; T["E"]+=e["right"]; n+=len(p["later"]); print(p["id"],"states",len(live),"with the true law",a,"| without",e,flush=True)
    print("    lost by the ceiling:",[(q["g"]) for q,x in zip(p["later"],w) if x[0]!="right"][:3]); print("    solved without:",[(q["g"],x[1]) for q,x in zip(p["later"],we) if x[0]=="right"][:2])
print("D0: ceiling %.1f%% (needs >= 60), no formation %.1f%% (needs <= 20)"%(100*T["ceil"]/n,100*T["E"]/n))
