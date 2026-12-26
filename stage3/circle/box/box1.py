"""Box-1 as frozen. A world met blind: first pass, concepts from relations, what they foretell on questions nobody asked, their insides, what follows. The truth is used only after each step, to judge.  python3 box1.py <out> <world> ..."""
from loop import *; from learn import own_machine; OUT=[]
def law_of(W_,w,M,hid,T,Fl):
    """laws of the world that say this table on 95% of up to 60 places, with at most one human word before or after"""
    U=list(T)[:60]; g=set()
    with WO.On(M):
        for k,f in Fl.items():
            Y=[G.safe(f,u,[]) for u in U]
            if sum(y==T[u] for y,u in zip(Y,U))>=.95*len(U): g.add(k); continue
            for q in UN:
                if sum(y is not None and G.UNARY[q](y)==T[u] for y,u in zip(Y,U))>=.95*len(U) or sum(G.safe(f,G.UNARY[q](u),[])==T[u] for u in U)>=.95*len(U): g.add(k); break
    return g
def side(St,z,s): R0=np.empty(WW,np.int32); L.shelfrow(z["B"+s],P(R0)); row=St[z[s]][z["s"+s]][2]; return {val(int(R0[x])):val(int(row[x])) for x in range(WW) if row[x]>=0 and R0[x]>=0}
def guess(T,Q,kind="deep"): U=[u for u in T if len(T[u])<=12]; FA=seeall(U); return read(kernel(seeall(Q),FA,kind)@(solve_(FA,kind,.003)@out_([T[u] for u in U]))) if Q else []
def same_answers(B,rows):
    """the older way: tables that agree wherever both are known, ranked by how much they agree on beyond the price of the surroundings"""
    o,s=relations(B,rows,mino=12,mind=6); Z=[]
    for a in o: i,j=hole(a[0]),hole(a[1]); Z.append((2*a[4]+a[2]-i[4]-j[4],i[0],j[0],a[0],a[1]))
    Z.sort(key=lambda z:-z[0]); c=collections.Counter(); out=[]
    for v,a,b,i,j in Z:
        k=frozenset((a,b)); c[k]+=1
        if c[k]<=2: out.append((a,b,table_(i),table_(j)))
        if len(out)==10: break
    return out
def top(out,n=10):
    c=collections.Counter(); Z=[]
    for r in out:
        k=frozenset((r["a"],r["b"])); c[k]+=1
        if c[k]<=2: Z.append(r)
        if len(Z)==n: break
    return Z
def alone(q,Im,X):
    """the same kind of concept chosen by one problem by itself: the steps taken off after which its own answers foretell each other best (each left out in turn)"""
    best=(-1,None); 
    for a in range(KA):
        img=Im.M[a]; uq=np.unique(img[img>=0])
        if len(uq)<30: continue
        FA=Im.F[uq]; pos={int(u):i for i,u in enumerate(uq)}; I=solve_(FA,"deep",.003); dg=np.diag(I)[:,None]
        for i,(c,steps,row) in enumerate(q[:NSA]):
            t={}; okk=True
            for x in range(WW):
                if img[x]<0 or row[x]<0: continue
                if t.setdefault(int(img[x]),int(row[x]))!=row[x]: okk=False; break
            if not okk or len(t)<30 or len(set(t.values()))<8: continue
            ks=list(t); V=[val(t[u]) for u in ks]; y=np.zeros((len(uq),NO*5),np.float32); y[[pos[u] for u in ks]]=out_(V); al=I@y; lo=read((y-al/dg)[[pos[u] for u in ks]]); g={u:p==v for u,p,v in zip(ks,lo,V)}; sc=sum(g.get(int(img[x]),False) for x in range(WW))
            if sc>best[0]: best=(sc,(steps,a,i))
    return best[1]
r9=random.Random("questions nobody asked"); NEW=[tuple(r9.randrange(4) for _ in range(r9.randint(3,7))) for _ in range(200)]
ws=sys.argv[2:]; allrows={}
for w in ws:
    forget(); W_,M,Zz=open_world(w); d,_,C_,hid=WO.build(w); X=questions(W_.seed); t=time.process_time(); B=Bench2(X); A={}
    for z in Zz:
        f=solve(B,W_,z["n"],ex)
        if f: A[z["n"]]=f
    t1=time.process_time(); m,P0=learn_(A) if False else ([],[]); P0=[name(f) for f in A.values()]; [made(Word(q)) for q in dict.fromkeys(P0) if len(names(q))>1 and len(MADE)<NR-6]; left=[z["n"] for z in Zz if z["n"] not in A]; raw={n:[W_.ask(n,x) for x in X] for n in left}; B=Bench2(X); Im=Images(KBB); ids=lambda v:[vid(tuple(y)) if y is not None else -1 for y in v]; rows={n:ids(v) for n,v in raw.items()}; t2=time.process_time(); St=prepare(B,rows); out=concepts(St,Im,St); t3=time.process_time(); lin=concepts(St,Im,St,"linear",ridge=.01); t4=time.process_time()
    prev=allrows.get("last"); nul=concepts(St,Im,prepare(B,{100+n:ids([y if k<85 else None for k,y in enumerate(v)]) for n,v in prev.items()})) if prev else None; allrows["last"]=raw; St=prepare(B,rows); t5=time.process_time(); old=same_answers(B,rows); t6=time.process_time(); L.reset(); St=prepare(B,rows)
    # ---- judged from here on
    keep_=dict(MADE); [G.UNARY.pop(k) for k in keep_]; Fl={k:flat_(h,hid) for k,h in enumerate(hid)}; posed=[i for i,c in enumerate(C_) if c[1]]; un=[i for i,c in enumerate(C_) if not c[1]]; inn={n:calls(C_[posed[n]][2],hid,set())|{posed[n]} for n in range(len(posed))}; G.UNARY.update(keep_)
    solved={n:right(W_,M,Zz[n],f) for n,f in A.items()}; share=lambda a,b:inn[a]&inn[b]
    def judge(L_):
        g=[]
        for a,b,Ta,Tb in L_: s=share(a,b); g.append(sorted((law_of(W_,w,M,hid,Ta,{k:Fl[k] for k in s})|law_of(W_,w,M,hid,Tb,{k:Fl[k] for k in s})) if s else []))
        return g
    pick=lambda o:[(r["a"],r["b"],side(St,r,"a"),side(St,r,"b")) for r in top(o)]
    cheap=[]                                                                                    # boxes from one problem alone: the cheapest things left, no relation asked
    for c,n,s in sorted((q[0],n,i) for n,v in St.items() for i,q in enumerate(v) if i>0)[:10]: cheap.append((n,n,{val(int(k)):val(int(y)) for k,y in zip(Sp.PL_,St[n][s][2]) if y>=0},{(0,):(9,)}))
    J=dict(concept=judge(pick(out)),linear=judge(pick(lin)),same_answers=judge(old),one_problem=[sorted(law_of(W_,w,M,hid,c[2],{k:Fl[k] for k in inn[c[0]]})) for c in cheap]); r=dict(world=w,left=len(left),need=[z["n"] for z in Zz if z["calls"]],solved={n:v for n,v in solved.items()},unspoken=un,callers={k:[n for n in left if k in inn[n]] for k in un},margins=[(round(q["score"]-q["price"]),q["hit"],q["new"],q["a"],q["b"],sorted(share(q["a"],q["b"]))) for q in top(out)],chance=[round(q["score"]-q["price"]) for q in nul[:3]] if nul else None,judged=J,cpu=dict(first=t1-t,relate=t3-t2,linear=t4-t3,chance=t5-t4,same=t6-t5))
    # ---- reuse: questions nobody asked
    Z=boxes(out,St,most=5,each=1); r["reuse"]=[]; r["inside"]=[]; asked=set(X)
    with WO.On(M): TR={n:[G.safe(Zz[n]["flat"],x,[]) for x in NEW] for n in left}
    AL={n:alone(St[n],Im,X) for n in {z[s] for z in Z for s in "ab"}}; best_={}
    def score(steps,Bk,T,n):
        Q=[G.safe(shelf_prog(Bk),x,[]) for x in NEW]; qs=[q if q is not None and len(q)<=11 else () for q in Q]; Y=guess(T,qs); h=0
        for x,q,y,tr in zip(NEW,qs,Y,TR[n]):
            if x in asked or tr is None: continue
            y=T.get(q,y); G.UNARY["BX"]=lambda _,y=y:y; h+=G.safe(through(list(steps),("BX","x")),x,[])==tr
        G.UNARY.pop("BX",None); return h
    for z in Z:
        for s in "ab":
            n=z[s]
            if n in best_: continue
            best_[n]=1; steps,Bk=z["w"+s]; e={"one side":score(steps,Bk,side(St,z,s),n),"both sides":score(steps,Bk,z["H"],n)}; al=AL[n]; e["alone"]=score(al[0],al[1],side({n:St[n]},{"a":n,"sa":al[2],"Ba":al[1]},"a"),n) if al else 0
            Y=guess({x:y for x,y in zip(X,raw[n]) if y is not None and len(y)<=12},NEW); e["the problem itself"]=sum(y==tr for x,y,tr in zip(NEW,Y,TR[n]) if x not in asked and tr is not None); r["reuse"].append(dict(problem=n,of=sum(x not in asked and tr is not None for x,tr in zip(NEW,TR[n])),margin=round(z["score"]-z["price"]),**e))
    # ---- the inside
    t7=time.process_time(); W0=[]
    for z in Z:
        q=inside(B,z["H"]); L.reset(); e=dict(pair=(z["a"],z["b"]),found=bool(q))
        if q:
            p,mm=q
            if mm is not None: p=sw(p,"T0",keep(mm)); e["hidden"]=next((h for h in M if same_far(mm,M[h])),None)
            e["prog"]=repr(p); W0.append(p)
            for s in "ab":
                f=wrapx(*z["w"+s])(("BX","x")); ins=lambda t_:"x" if t_=="x" else sub(p,ins(t_[1])) if t_[0]=="BX" else (t_[0],)+tuple(ins(c) for c in t_[1:]); g=ins(f); a=fits(g,evidence(W_,z[s])); e[s]=(a,a and strict_p(W_,M,Zz[z[s]],g))
        r["inside"].append(e)
    r["cpu"]["inside"]=time.process_time()-t7
    if W0:                                                                                       # what follows: the insides are words now
        t8=time.process_time(); [made(Word(p)) for p in W0 if len(names(p))>1 and len(MADE)<NR]; B=Bench2(X); r["then"]={n:(f["how"],right(W_,M,Zz[n],f)) for n in left for f in [solve(B,W_,n,ex)] if f}; r["cpu"]["then"]=time.process_time()-t8
    OUT.append(r); json.dump(OUT,open(sys.argv[1],"w"),default=int); c=lambda g:sorted({k for q in g for k in q if k in un}); print(w,"left",len(left),"| unspoken laws",un,"found",{k:c(v) for k,v in J.items()},"| margins",r["margins"][:3],"chance",r["chance"],"| reuse",[(q["problem"],q["the problem itself"],q["alone"],q["one side"],q["both sides"],q["of"]) for q in r["reuse"]],"| inside",[(e["found"],e.get("hidden"),e.get("a"),e.get("b")) for e in r["inside"]],r.get("then"),{k:round(v,1) for k,v in r["cpu"].items()},flush=True)
