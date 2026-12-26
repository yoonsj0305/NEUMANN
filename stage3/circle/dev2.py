"""Used worlds, whole search to depth three with every judge: kept? made? price?"""
from form import *; import pickle,collections
W=pickle.load(open("run/dev_w.pkl","rb")); J=[Order(),Short(),Size(),Follow(),Whole()]+[Learned(k,W[k]) for k in W]+([Zip()] if "zip" in sys.argv else []); ex=Exact(); K=collections.defaultdict(list)
for w in [a for a in sys.argv[1:] if a!="zip"]:
    W_,M,Z=open_world(w); B=Bench(questions(W_.seed))
    for z in Z:
        if len(z["calls"])!=1: continue
        B.start([vid(W_.ask(z["n"],x)) for x in B.X]); E=evidence(W_,z["n"]); t,why=truth(B,z["flat"],M); outs=[]; line=f"{w} {z['n']} {why}"
        for j in J:
            o,cpu=search(B,j); kept=bool(t) and survive(B,o,t[0],t[1])[1]; b,n,c2=settle(B,E,o,ex); r="-" if b is None else "right" if strict(B,W_,M,z,b[2],b[1]) else "WRONG"; K[j.name].append((kept,r,cpu,c2)); line+=f" | {j.name}: {'KEPT' if kept else '.'} {r} {cpu:.1f}+{c2:.1f}"
        print(line,flush=True)
for k,v in K.items(): print(f"{k:24s} kept {sum(a for a,*_ in v)} right {sum(r=='right' for _,r,*_ in v)} wrong {sum(r=='WRONG' for _,r,*_ in v)} of {len(v)} | search {sum(c for *_,c,_ in v):.0f} s, making {sum(c for *_,c in v):.0f} s")
