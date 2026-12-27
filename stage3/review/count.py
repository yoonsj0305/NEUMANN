"""Counting only (PLAN.txt). Stored definitions, stored records; nothing is solved."""
import sys,os,json,collections; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../circle/bundle",H+"/../circle",H+"/../neural/deep"]
from count0 import R,words,WO,names
def level(C): return [c[0] for c in C if c[1]]
def rows(fam):
    if fam=="c":
        for r in R:
            d,M,C,hid=WO.build(r["world"]); posed=[i for i,c in enumerate(C) if c[1]]; got={o["hidden"] for o in r["ops"] if o["hidden"]}
            yield r["world"],M,C,hid,posed,{int(n) for n,v in r["first"].items() if v["right"]},set(M)-got,set(r["need"])
    else:
        pass
        for k in range(1,11):
            w=f"s{k}"; f0=WO.F; WO.F=lambda q:H+f"/../self/worlds/{q}.json"; d,M,C,hid=WO.build(w); WO.F=f0; posed=[i for i,c in enumerate(C) if c[1]]
            O=[r for r in json.load(open(H+"/../active/run/check0.json")) if r["world"]==w]; yield w,M,C,hid,posed,{r["n"] for r in O if r["solved"]},None,{r["n"] for r in O if r["hidden"]}
for fam in("s","c"):
    T=collections.Counter(); L=collections.defaultdict(list); lv=collections.Counter(); n0=0; rel=collections.Counter(); prim=[0,0]
    for w,M,C,hid,posed,sol,U,need in rows(fam):
        U=set(M) if U is None else U; un=[i for i in range(len(C)) if not C[i][1]]; roots=set()
        for n in sorted(need-sol):
            n0+=1; me=posed[n]; own={posed[q] for q in sol}; ob={i for i in posed if i!=me}; res={}
            for a,G in(("own",own),("posed",ob),("laws",ob|set(un))):
                ws=names(words(hid[me],hid,G)); out=sum(q in U for q in ws); res[a]=out==0 and len(ws)<=8; T[a,"reach"]+=res[a]; T[a,"short"]+=out==0 and len(ws)<=5; T[a,"unknown left",min(out,3)]+=1; L[a].append(len(ws))
                if a=="posed":
                    un_called={q for q in ws if q[0]=="L" and int(q[1:]) not in own}; rel["calls an unsolved problem"]+=bool(un_called); rel["calls any other problem"]+=any(q[0]=="L" for q in ws)
                    if not un_called: rel["calls no unsolved problem: level",C[me][0]]+=1
            T["posed, not own"]+=res["posed"] and not res["own"]; lv[C[me][0],"reach" if res["posed"] else "no"]+=1
            if not res["posed"]: roots.add(n)
        prim[0]+=len(need-sol); prim[1]+=len(roots)
    print(fam,"problems",n0); [print("  ",k,v) for k,v in sorted(T.items(),key=str)]; print("   median words",{a:sorted(v)[len(v)//2] for a,v in L.items()}); print("   by level",dict(sorted(lv.items()))); print("  ",dict(rel)); print("   left without a relation",prim[1],"of",prim[0])
