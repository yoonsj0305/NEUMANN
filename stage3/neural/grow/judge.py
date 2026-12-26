"""After all runs. Right = the hidden problem's own answers on its last inputs and on lists of length 10-20 (200), 30-60 (60), 100-200 (60): strictly all.  python3 judge.py <folder> <out.json>
For every formed operation: found again (one human operation) | a chain (a human program of cost <= 6 in the 500,000 shelf says the same) | outside (no such program), its generation, and for those outside the four tests of invention"""
import sys,glob,collections; from engine import *; from cell import undump; D=sys.argv[1]; r=random.Random("judge grow"); LG=[tuple(r.randrange(4) for _ in range(r.randint(*a))) for a,n in(((10,20),200),((30,60),60),((100,200),60)) for _ in range(n)]
WO={}
for w in range(1,6): b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); C,hid=G.make_world(b["seed"],"latent"); WO[w]=(b["seed"],b["posed"],C,hid,[G.make_task(C[i][2],hid,f"{b['seed']}:{i}")["final"] for i in b["posed"]])
give(UN); L.clearlaws(); L.clearrules(); L.shelf(500000,6); PL0=[val(int(k)) for k in Sp.PL_]; 
SH=[tuple(r.randrange(4) for _ in range(r.randint(4,9))) for _ in range(24)]; CH={}
for k in(1,2,3):
    for z in itertools.product(UN,repeat=k):
        p="x"
        for a in z: p=(a,p)
        CH.setdefault(tuple(G.safe(p,x,[]) for x in SH),p)
def human(q):
    c=CH.get(tuple(q(x) for x in SH))                                                                # every chain of up to three, looked at on longer lists
    if c and all(G.run(c,x,[])==q(x) for x in LG[:200]): return c
    row=I32([vid(v) if (v:=q(x)) is not None else -1 for x in PL0]); o=np.empty(64,np.int32)
    for h in o[:L.onshelf(P(row),P(o),64)]:
        p=shelf_prog(h)
        if all(G.run(p,x,[])==q(x) for x in LG[:200]): return p
    return None
def close(q,k=8):
    """human programs that agree with it most often on the short lists, but not everywhere"""
    row=[q(x) for x in PL0]; Z=[]
    for p in CLOSE: a=CLOSE[p]; e=sum(u==v for u,v in zip(a,row)); e<len(row) and Z.append((e,p))
    return [p for _,p in sorted(Z,key=lambda z:-z[0])[:k]]
CLOSE={p:[G.safe(p,x,[]) for x in PL0] for p in [(a,"x") for a in UN]+[(a,(b,"x")) for a in UN for b in UN]}
def right(p,w,i,inv):
    s,po,C,hid,F=WO[w]
    try: return all(G.safe(p,q,inv)==y for q,y in F[i]) and all(G.run(p,q,inv)==G.run(C[po[i]][2],q,hid) for q in LG)
    except Exception: return False
R={}; BASE={}
files=sorted(glob.glob(D+"/*_w*.json")); data=[json.load(open(f)) for f in files]
for f,x in zip(files,data):
    w=x["world"]; [G.UNARY.pop(k,None) for k in list(G.UNARY) if k[0] in "RQT"]; rules={n:undump(d) for n,d in x["rules"].items()}; G.UNARY.update(rules); inv=[TREE(p) for p in x["inv"]]; sol={int(i):TREE(p) for i,p in x["solved"].items()}
    def deep(p,acc):
        if p=="x": return acc
        if p[0]=="I": deep(inv[p[1]],acc); return deep(p[2],acc)
        acc.add(p[0]); [deep(c,acc) for c in p[1:]]; return acc
    good=[i for i,p in sol.items() if right(p,w,i,inv)]; U={i:deep(p,set()) for i,p in sol.items()}; gen={}; M=[]
    for m in x["made"]:
        n=m["name"]; q=rules[n]; h=human(q); gen[n]=1+max([gen.get(v,0) for v in m["via"] if v!=n],default=0); us=[i for i in good if n in U[i]]
        M.append(dict(name=n,kind=m["kind"],by=m["by"],size=m["size"],at=m["at"],birth=m["problem"],via=m["via"],gen=gen[n],human=repr(h) if h else None,what="found again" if h and len(h)==2 and h[1]=="x" else "chain" if h else "outside",used=us,elsewhere=[i for i in us if i!=m["problem"]],beh=[q(z) for z in LG[:60]]))
        if not h and us:
            t=[]
            for c in close(q):
                G.UNARY[n]=(lambda z,c=c:G.run(c,z,[])); t.append(any(right(sol[i],w,i,inv) for i in us))
            G.UNARY[n]=q; M[-1]["a close human program would do"]=any(t)
    R[os.path.basename(f)[:-5]]=dict(arm=x["arm"],world=w,start=x["start"],right=sorted(good),wrong=sorted(set(sol)-set(good)),made=M,taken=x["taken"],stat=x["stat"],how=collections.Counter(z["how"] for z in x["found"] if z["problem"] in good),by=collections.Counter(m["by"] for m in x["made"]))
json.dump(R,open(sys.argv[2],"w"),default=int)
arms=sorted({k.rsplit("_w",1)[0] for k in R}); print("arm        "+" ".join(f"w{w:<4d}" for w in range(1,6))+"  right wrong | ops again chain outside | generations | uncalled")
for a in arms:
    z=[R.get(f"{a}_w{w}") for w in range(1,6)]; c=collections.Counter(m["what"] for q in z if q for m in q["made"]); print(f"{a:10s} "+" ".join(f"{'-' if q is None else len(q['right']):<5}" for q in z),f" {sum(len(q['right']) for q in z if q):5d} {sum(len(q['wrong']) for q in z if q):5d} | {sum(c.values()):3d} {c['found again']:5d} {c['chain']:5d} {c['outside']:7d} |",dict(collections.Counter(m['gen'] for q in z if q for m in q['made'])),"by",dict(sum((collections.Counter(q['by']) for q in z if q),collections.Counter())))
for k,q in R.items():
    for m in q["made"]:
        if m["what"]=="outside": print("  outside",k,m["name"],m["kind"],"size",m["size"],"by",m["by"],"gen",m["gen"],"used right",m["used"],"elsewhere",m["elsewhere"],"close human program would do",m.get("a close human program would do"))
