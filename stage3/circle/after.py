"""What follows: a world met blind. First pass over every problem; the machines that held on all answers of their problem enter the language as known operations; second pass over what is left.
Control: the second pass without them, with a beam twice as wide. The judge is `exact, partial`: nothing learned, nothing told.  python3 after.py <out> <world> ..."""
from form import *; ex=Exact(); R=[]
def pas(W_,Q,X,beam):
    B=Bench(X); F={}; t0=time.process_time()
    for n in Q:
        B.start([vid(W_.ask(n,x)) for x in B.X]); E=evidence(W_,n); o=np.empty(64,np.int32); p=next((q for h in o[:L.onshelf(P(B.row0),P(o),64)].tolist() for q in [shelf_prog(h)] if all(y is None or G.safe(q,x,[])==y for x,y in E)),None); m=None; how="known"
        if p is None: q,_=search(B,Follow(),beam=beam); p=known(B,E,q)
        if p is None:
            s,_,_=settle(B,E,q,ex)
            if s: m=s[1]; p=s[2](("T0","x")); how="made"
        if p is not None: F[n]=dict(p=p,m=m,how=how)
        if L.nvals()>B.mark+3000000: L.reset(); L.trimv(B.mark); [Sp._c.pop(k) for k in [k for k,v in Sp._c.items() if v>=B.mark]]
    return F,time.process_time()-t0
def right(W_,M,z,f):
    if f["m"] is not None: G.UNARY["T0"]=f["m"]
    r=strict_p(W_,M,z,f["p"]); G.UNARY.pop("T0",None); return r
uses=lambda p:{q for q in names(p) if q in MADE}
for w in sys.argv[2:]:
    forget(); install(); W_,M,Z=open_world(w); X=questions(W_.seed); need=[z["n"] for z in Z if z["calls"]]; A,ta=pas(W_,[z["n"] for z in Z],X,20); left=[z["n"] for z in Z if z["n"] not in A]; r=dict(world=w,posed=len(Z),need=need,first={n:dict(how=f["how"],right=right(W_,M,Z[n],f)) for n,f in A.items()},cpu=[round(ta)])
    C,tc=pas(W_,left,X,40); r["wider"]={n:dict(how=f["how"],right=right(W_,M,Z[n],f)) for n,f in C.items()}; r["cpu"].append(round(tc))
    ops=[]; beh=set()
    for n in sorted((n for n in A if A[n]["m"] is not None),key=lambda n:A[n]["m"].size()):
        b=tuple(A[n]["m"](x) for x in LG[:200])
        if b not in beh and None not in b and len(ops)<12: beh.add(b); ops.append((n,made(A[n]["m"])))
    install(); r["ops"]=[dict(birth=n,name=k,hidden=next((h for h,q in M.items() if same_far(q,MADE[k])),None)) for n,k in ops]; D,td=pas(W_,left,X,20); r["again"]={n:dict(how=f["how"],right=right(W_,M,Z[n],f),uses=sorted(uses(f["p"])),calls=Z[n]["calls"],prog=repr(f["p"])) for n,f in D.items()}; r["cpu"].append(round(td)); R.append(r)
    c=lambda F:sum(v["right"] for n,v in F.items() if n in need); print(w,"need",len(need),"| first pass right",c(r["first"]),"| then with what it made",c(r["again"]),"| instead, wider",c(r["wider"]),"| wrong",sum(not v["right"] for F in(r["first"],r["again"],r["wider"]) for v in F.values()),"| ops",[(o["name"],o["hidden"]) for o in r["ops"]],"cpu",r["cpu"],flush=True)
    json.dump(R,open(sys.argv[1],"w"),default=int)
