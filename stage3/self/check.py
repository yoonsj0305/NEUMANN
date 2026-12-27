"""Is the judge right, and is the clock? (used worlds)"""
import sys,os,json; import selfd as SD; from selfd import *; import worlds as WO; fold=HS+"/../circle/worlds"; WO.F=lambda n:f"{fold}/{n}.json"; good=bad=caught=n_=same=0
for w in("c1","c2","c3","c4","c5"):
    d,M,C,hid=WO.build(w); W_=WO.world(w); po=[i for i,c in enumerate(C) if c[1]]; J=json.load(open(f"{HS}/truth/{w}.json"))
    def ok(p,ask): return all((z:=G.run(p,tuple(x),hid)) is not None and list(z)==y for x,y in ask)
    for n,i in enumerate(po):
        same+=all(W_.ask(n,tuple(x))==(tuple(y)) for x,y in J[n]["ask"][:24] if len(x)<=8)
        with WO.On(M): n_+=1; good+=ok(C[i][2],J[n]["ask"]); caught+=not ok(("rotl",C[i][2]),J[n]["ask"]); bad+=not ok(("rev",("rev",C[i][2])),J[n]["ask"])
print("problems",n_,"| the true program is called right",good,"| the same program with one step too many is called wrong",caught,"| a different writing of the true program wrongly refused",bad,"| the world the search asks and the judge's world agree",same)
for a in "DS": r=json.load(open(f"run/dev_{a}_c4.json")); print(a,"needing",r["need"],"solved",{k:(v["right"],v["hidden"],v["at"]) for k,v in r["solved"].items()},"clock",r["cpu"])
