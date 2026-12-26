"""What did stored answers of the one running system with memory + backward search + verification (loop2, arm B) actually rest on?  Nothing is solved here.  python3 count.py
Exploratory, on used development data."""
import sys,os,json,ast,random,collections
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/.."; sys.path[:0]=[S,S+"/combine"]; import loop2 as G, material as M
P=lambda s:"x" if s in("x","'x'") else ast.literal_eval(s); refs=lambda p:(lambda a:(G.refs(p,a),a)[1])(set())
size=lambda p:0 if p=="x" else 1+size(p[2]) if p[0] in "IH" else 1+sum(map(size,p[1:]))
def show(name,W):
    """W: list of (answers [(program, how)], learned laws)"""
    t=collections.Counter(); w=e=ax=0
    for A,inv in W:
        for p,via in A:
            f=M.full(p,inv); k=bool(refs(p)); t["memory+backward" if k and via=="bidir" else "backward only" if via=="bidir" else "memory only" if k else "neither"]+=1; w+=size(p); e+=size(f)
            t["written out it is longer than 7"]+=size(f)>7; t["both used and longer than 7"]+=k and via=="bidir" and size(f)>7
        ax+=sum(not refs(p) for p in inv)
    n=sum(len(A) for A,_ in W); L=sum(len(i) for _,i in W); print(f"{name}: answers {n} |",{k:t[k] for k in("neither","memory only","backward only","memory+backward")},f"| written out longer than 7 operations: {t['written out it is longer than 7']}, of these using both: {t['both used and longer than 7']} | operations written {w}, written out {e} ({e/max(1,w):.1f}x) | laws kept {L}, of these calling no other law {ax}")
for dom in("list","int"):
    for arm in("L","B"):
        W=[]
        for w in range(1,6):
            r=json.load(open(f"{S}/results/LOOP2/{arm}_{dom}_latent_w{w}.json")); G.set_domain(dom); C,hid=G.make_world(r["seed"],"latent"); G.HIDDEN=hid; rp=random.Random(f"{r['seed']}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; inv=[]; f=lambda p:tuple(G.safe(p,x,inv) for x in Q); B={f("x")}|{f((o,"x")) for o in G.UNARY}; pr={int(k):P(v["prog"]) for k,v in r["solved"].items()}
            for h in r["hist"]:
                for i in h["solved_now"]:
                    b=f(pr[i])
                    if b not in B and not all(v is None for v in b): B.add(b); inv.append(pr[i])
            assert len(inv)==r["n_ops"]; W.append(([(pr[int(k)],v["via"]) for k,v in r["solved"].items()],inv))
        show(f"LOOP-2 {dom} arm {arm}",W)
W=[]; seen=collections.Counter(); G.set_domain("int")
for k in(1,2,3,4):
    d=json.load(open(f"{S}/combine/g0/run/w{k}.json")); inv=[P(s) for s in d["inv"]]; pr=[(P(v["prog"]),v["via"]) for v in d["solved"].values()]; W.append((pr,inv)); C=[P(s) for s in d["concepts"]]; G.HIDDEN=C; rp=random.Random(f"{d['seed']}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]; beh=lambda p:tuple(G.safe(p,x,[]) for x in Q); lv=d["levels"]
    for i,s in d["passes"]["plain l5+e5"]["solved"].items():
        if int(i) not in d["eval"]: continue
        p=P(s["prog"]); f=M.full(p,inv); L={beh(q) for t in set(M.parts(f)) for q in M.cut(t)}|{beh(t) for t in M.parts(f)}; h=[int(q) for q,v in d["callers"].items() if int(i) in v][0]; two=[q for q in map(int,d["callers"]) if lv[q]==2]
        law={repr(q):lv[int(j)] for j,v in d["solved"].items() for q in[P(v["prog"])]}; sib=any(law.get(repr(inv[r]))==5 for r in refs(p)); seen["unaided layer-5 evaluation answers"]+=1; seen["calls a law of its own layer"]+=sib; seen["holds its layer-4 principle, never named"]+=beh(("H",h,"x")) in L; seen["holds a layer-2 principle, never named"]+=any(beh(("H",q,"x")) in L for q in two); seen["calls a sibling and holds the layer-4 principle"]+=sib and beh(("H",h,"x")) in L
show("G0 worlds 1-4, learning",W); print(dict(seen))
F=[json.load(open(f"{S}/results/LOOP0/L_w{i}.json")) for i in range(1,6)]; a=[v for d in F for v in d["solved"].values()]; print("LOOP-0 (memory, forward only): answers",len(a),"operations written",sum(v["size"] for v in a),"written out",sum(v["expanded"] for v in a),f"({sum(v['expanded'] for v in a)/sum(v['size'] for v in a):.1f}x)")
