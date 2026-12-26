"""Used worlds: is the right way written down, and what does each judge without learning keep?"""
from look import *; from gate0 import one as g0
J=[Order(),Short(),Size(),Zip(),Follow()]; ex=Exact(); tot={}
for w in sys.argv[1:]:
    W_,M,Z=open_world(w); B=Bench(questions(W_.seed))
    for z in Z:
        if len(z["calls"])!=1: continue
        B.start([vid(W_.ask(z["n"],x)) for x in B.X]); t,why=truth(B,z["flat"],M); line=f"{w} {z['n']} {why}"
        if t:
            way,hole,(st,i)=t; T=B.pairs(B.holes(st)[0],i); E=evidence(W_,z["n"]); out,below,h=true_path(z["flat"],M); ok,c=form(T,lambda m:rebuild_(out,below,m),E,ex); line+=f" depth {len(way)-1} places {len(T)} machines {c} hold {len(ok)} |"
            for j in J: o,cpu=search(B,j,depth=len(way)-1); d,a=survive(B,o,way,hole); line+=f" {j.name}: {'KEPT' if a else d} {cpu:.2f}s |"; tot[j.name]=tot.get(j.name,0)+a
        print(line,flush=True)
print(tot)
