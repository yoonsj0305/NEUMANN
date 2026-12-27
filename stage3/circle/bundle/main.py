"""python3 main.py <out> <world> ...   arms as in CONTRACT.md"""
from plan import *; ex=Exact(); OUT=[]; T0=time.process_time(); REC={r["world"]:r for r in R}; ORDER=[r["world"] for r in R]
pool={}
def strip(p,F): return p if p=="x" else (F.get(p[0],p[0]),)+tuple(strip(c,F) for c in p[1:])
def pure_laws(w):
    if w not in pool: q=plan(REC[w]); pool[w]=[flat_(q["hid"][i],q["hid"]) for i in q["pure"]]
    return pool[w]
for w in ORDER: pure_laws(w)                                                                     # worked out while the language is still bare
for w in sys.argv[2:]:
    forget()
    p=plan(REC[w]); W_,M,Z=open_world(w); X=questions(W_.seed); need=set(REC[w]["need"]); out=dict(world=w,cpu={}); OUT.append(out); forget(); t=time.process_time(); B=Bench2(X); A={}
    for n in p["sol"]:                                                                          # the first pass again, only where it had succeeded: its answers were not stored
        f=solve(B,W_,n,ex); assert f and right(W_,M,Z[n],f)==REC[w]["first"][str(n)]["right"],(w,n); A[n]=f
    out["cpu"]["replay"]=round(time.process_time()-t,1); P0=[name(A[n]) for n in p["sol"]]; mach=[r for r in MADE.values()]; F={h:n for h in M for n,r in MADE.items() if same_far(r,M[h])}; out["machines"]=len(mach); out["found"]=sorted(F)
    def lang(own=True,laws=(),given=(),hide=False):
        """machines made, own answers, laws, hidden operations -> bench"""
        forget(); [made(m) for m in mach]; FF=dict(F); hid_=[]
        for h in given: n=made(M[h]); FF[h]=n; hid_+=[n] if hide else []
        for q in (P0 if own else []): made(Word(q)) if len(names(q))>1 else None
        for q in laws: made(Word(strip(q,FF)))
        return Bench2(X,set(hid_))
    def arm(k,Q,form=True,**kw):
        t=time.process_time(); B=lang(**kw); r={}
        for n in Q:
            f=solve(B,W_,n,ex,form=form)
            if f: r[n]=dict(how=f["how"],right=right(W_,M,Z[n],f),new=f["m"] is not None and next((h for h in M if h not in F and same_far(f["m"],M[h])),None),need=n in need,unknown=p["T"][n]["unknown"],prog=repr(f["p"]),uses=[a for a in names(f["p"]) if a[0]=="R"],words={a:repr(MADE[a].p) for a in names(f["p"]) if a in MADE and isinstance(MADE[a],Word)})
        out[k]=dict(asked=list(Q),got=r); out["cpu"][k]=round(time.process_time()-t,1); print(w,k,"asked",len(Q),"opened",len(r),"right",sum(z["right"] for z in r.values()),"| of the 112",sum(z["right"] and z["need"] for z in r.values()),"| new hidden operations",[z["new"] for z in r.values() if z["new"]],{a:v["how"] for a,v in r.items()},"cpu",out["cpu"][k],flush=True); json.dump(OUT,open(sys.argv[1],"w"),default=int)
    T=p["T"]; L_=lambda i:flat_(p["hid"][i],p["hid"]); KQ=[n for n in T if T[n]["callsK"] and T[n]["unknown"]<=1]
    if w in("c1","c6"): out["own"]=[z for z in json.load(open(HB+("/first_a.json" if w=="c1" else "/first_b.json"))) if z["world"]==w][0]["own"]; assert not out["own"]["got"]     # these two had run before the fault: nothing opened
    else: arm("own",list(T))
    arm("K",KQ,laws=[L_(i) for i in p["K"]]) if KQ else None
    if KQ:
        o=ORDER.index(w); wrong=[q for k in range(1,10) for q in pure_laws(ORDER[(o+k)%10])][:len(p["K"])]; arm("wrong",KQ,laws=wrong)
    arm("all",[n for n in T if T[n]["need"]],laws=[L_(i) for i in p["un"]],given=sorted(p["U"]),hide=True)
    arm("ops",[n for n in T if T[n]["unknown"]>0 and T[n]["own"]<=8],form=False,given=sorted(p["U"]))
    q=[n for n in out["own"]["got"]]
    if q: arm("machines only",q,own=False)
