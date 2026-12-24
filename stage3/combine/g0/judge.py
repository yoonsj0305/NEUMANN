"""python3 judge.py <folder>: the four conditions of PLAN.md from the stored records. Prints counts and yes/no."""
import sys,json,ast,random,collections
from world import *
sys.path.insert(0,os.path.join(S,"combine")); import material as M
D=sys.argv[1]; J=[]; miss=[]
for k in range(1,6):
    try: r=json.load(open(f"{D}/w{k}.json"))
    except OSError: miss.append(k); continue
    J.append((k,r)); miss+=[(k,n) for n in("layer2 given l5","plain l5+e5","both given e5","eight times e5") if not isinstance(r["passes"].get(n),dict)]
if miss: print("MISSING judged passes:",miss)
need=use=n5=lad=nh4=new=lost=mat=nh2=mat4=val=fp=nfp=plain=l2e=oth=0; wrong=collections.Counter(); rows=[]
for k,r in J:
    C=[(l,ast.literal_eval(p) if p!="'x'" else "x") for l,p in zip(r["levels"],r["concepts"])]; hid=[p for _,p in C]; G.set_domain("int"); G.HIDDEN=hid; rp=random.Random(f"{r['seed']}:probe"); P=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[ast.literal_eval(p) for p in r["inv"]]
    call={int(h):v for h,v in r["callers"].items()}; ok=lambda n:{int(i) for i,v in r["passes"][n]["solved"].items() if v["exact"]} if isinstance(r["passes"].get(n),dict) else set(); e5=[i for i in r["eval"] if C[i][0]==5]; n5+=len(e5); base={int(i) for i,v in r["solved"].items() if v["exact"]}
    a,b,p,g=ok("eight times e5"),ok("both given e5"),ok("plain l5+e5"),ok("layer2 given l5"); need+=len(a); use+=len(b); plain+=len(p&set(e5)); l2e+=len(ok("layer2 given e5")); oth+=len(ok("other world e5"))
    for n,v in list(r["passes"].items())+[("learning",r)]:
        if isinstance(v,dict): wrong[n]+=sum(not z["exact"] for z in v["solved"].values())
    l5=set(r["learn"])&{i for i,(l,_) in enumerate(C) if l==5}; new+=len(g-p); lost+=len((p&l5)-g)
    beh=lambda q:tuple(G.safe(q,x,[]) for x in P)
    def shapes(sol):
        L={}
        for i,q in sol.items():
            T=set(M.parts(q)); L[i]=({beh(c) for t in T for c in M.cut(t)}|{beh(t) for t in T},{beh(t) for t in T})
        return L
    sol={int(i):M.full(ast.literal_eval(v["prog"]) if v["prog"]!="'x'" else "x",inv) for i,v in r["solved"].items()}; L=shapes(sol)
    more=dict(sol)
    if isinstance(r["passes"].get("layer2 given l5"),dict):
        ex=inv+[tuple(e) for e in r["passes"]["layer2 given l5"]["extra"]]
        for i,v in r["passes"]["layer2 given l5"]["solved"].items(): more[int(i)]=M.full(ast.literal_eval(v["prog"]),ex)
    L4=shapes(more); out=[]
    for h,v in call.items():
        b_=beh(("H",h,"x")); lc=[i for i in v if i in r["learn"]]
        if C[h][0]==2:
            nh2+=1; s=sum(b_ in x[0] for x in L.values()); mat+=s>=2; app=lambda t:tuple(None if z is None else G.safe(("H",h,"x"),z,[]) for z in t); val+=sum(any((q:=app(t))!=t and q in x[1] and sum(z is not None for z in q)>=20 for t in x[1]) for x in L.values())>=2; out.append((2,"callers solved",sum(i in base for i in lc),"shown in",s))
        else:
            nh4+=1; c=sum(i in base or i in g for i in lc); lad+=c>=2; s=sum(b_ in x[0] for x in L4.values()); mat4+=s>=2; out.append((4,"callers solved with nothing",sum(i in base for i in lc),"layer 2 given",c,"shown in",s))
    _,(C2,hid2,_,_,call2)=world(r["seed"].rsplit(":",1)[0]+":other",k); keep=G.HIDDEN; G.HIDDEN=hid2
    for h in call2: nfp+=1; b_=beh(("H",h,"x")); fp+=sum(b_ in x[0] for x in L.values())>=2
    G.HIDDEN=keep; print(f"world {k}: learned {len(base)}/{len(r['learn'])} ({r['why']}), CPU {r.get('cpu')}, memory {r.get('maxrss_mb')} MB, e5 of {len(e5)}: eight times {len(a)}, plain {len(p&set(e5))}, both given {len(b)} |",out)
W=len(J); Y=lambda b:"미정" if miss else "예" if b else "아니오"
print(f"1 NEED        layer-5 evaluation solved by backward search with 8 times the work: {need}/{n5} (at most 20 of 40): {Y(need<=20)}")
print(f"2 USE         the same with the hidden principles given: {use}/{n5} (at least 28 of 40): {Y(use>=28)}")
print(f"3 HIERARCHY   layer-4 principles with >=2 learning callers solved once layer 2 is given: {lad}/{nh4} (at least 5 of 10); opened by layer 2 beyond the same work without it: {new} - lost {lost} = {new-lost} (at least 8): {Y(lad>=5 and new-lost>=8)}")
print(f"4 MATERIAL    layer-2 principles present as a one-hole part in >=2 answers of the learner: {mat}/{nh2} (at least 5 of 10): {Y(mat>=5)}")
print("G0:","미정" if miss else "넘음" if need<=20 and use>=28 and lad>=5 and new-lost>=8 and mat>=5 else "미달")
print(f"record only: e5 plain {plain}, layer 2 given {l2e}, principles of another world given {oth} | layer-2 visible by value {val}/{nh2} | layer-4 principles present in >=2 answers once layer 2 is given {mat4}/{nh4} | detector on principles of another world {fp}/{nfp} | wrong answers {dict(wrong)}")
