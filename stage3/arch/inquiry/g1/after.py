"""After the verdict, explanation only. A: hits counted again with separate code. B: distinct needed principles in ten random draws. C: was the principle among the middles that two of its problems could agree on? D: chosen middles two steps away."""
import sys,os,json,random,ast,itertools,collections,time
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../../.."; sys.path[:0]=[S_,H,H+"/../../discovery"]; import loop2 as G; from window import worlds,callers; from learner import *
t0=time.process_time(); OP=dict(G.LIST["U"]); BI=dict(G.LIST["B"])
def ev(p,u,C):                                              # own evaluator, own size limit
    if u is None: return None
    if p=="x": return u
    if p[0]=="I": r=ev(C[p[1]][2],ev(p[2],u,C),C)
    elif len(p)==2: a=ev(p[1],u,C); r=None if a is None else OP[p[0]](a)
    else: a,b=ev(p[1],u,C),ev(p[2],u,C); r=None if a is None or b is None else BI[p[0]](a,b)
    return None if r is None or len(r)>48 else r
one=lambda o,v:None if v is None else (lambda r:None if len(r)>48 else r)(OP[o](v))
def fam(h,C,two=False):
    p=lambda u:ev(("I",h,"x"),u,C); F=[p]+[lambda u,o=o:one(o,p(u)) for o in OP]+[lambda u,o=o:p(one(o,u)) for o in OP]
    if two: F+=[lambda u,o=o,q=q:one(q,one(o,p(u))) for o in OP for q in OP]+[lambda u,o=o,q=q:p(one(q,one(o,u))) for o in OP for q in OP]+[lambda u,o=o,q=q:one(q,p(one(o,u))) for o in OP for q in OP]
    return F
W=[(w,C,hs,posed,sb,so) for n,w,C,hid,seed,hs,posed,sb,so in worlds() if n=="LOOP-2 list"]; G.set_domain("list"); A=collections.Counter(); R=0.; reach=collections.Counter(); two=collections.Counter(); r1=random.Random(9)
for w,C,hs,posed,sb,so in W:
    nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; hit=lambda T,F:len(T)>=8 and any(all(f(u)==v for u,v in T) for f in F); FF={h:fam(h,C) for h in nd}
    for a in("D","S1","S2_20000","S2_60000","S2_200000"):
        Z=[[(tuple(u),tuple(v)) for u,v in z["table"]] for z in json.load(open(f"{H}/run/{a}_w{w}.json"))["chosen"]]; A[a]+=sum(any(hit(T,FF[h]) for T in Z) for h in nd)
    Z=[[(tuple(u),tuple(v)) for u,v in z["table"]] for z in json.load(open(f"{H}/run/R_w{w}.json"))["chosen"]]; m=[{h for h in nd if hit(T,FF[h])} for T in Z]; R+=sum(len(set().union(*r1.sample(m,10))) for _ in range(2000))/2000; A["random tables, places (median)"]=sorted(len(T) for T in Z)[len(Z)//2]
    for z in json.load(open(f"{H}/run/D_w{w}.json"))["chosen"]:
        T=[(tuple(u),tuple(v)) for u,v in z["table"]]; ps={posed[p] for p in z["problems"]}; sh=[h for h in hs if len(ps&set(callers(C,posed,h)))>=2]
        if sh: two["pairs that share a principle"]+=1; two["middle is it, <=1 step"]+=any(hit(T,fam(h,C)) for h in sh); two["middle is it, <=2 steps"]+=any(hit(T,fam(h,C,True)) for h in sh)
    L=Learner(G.UNARY,G.BINARY,None,0,len(posed),[],lambda i,x:G.safe(C[posed[i]][2],x,[c[2] for c in C])); tab={}
    for h in nd:
        c=callers(C,posed,h); per=[]
        for i in c:
            n=posed.index(i)
            if n not in tab: [L.ask(n,x) for x in range(FIRST)]; tab[n]=L.tables(n,list(range(FIRST)))[0]
            K=[]
            for f in FF[h]:
                r=np.array([(-9 if (v:=f(u)) is None else L.ids.get(v,-9)) for u in L.dom[:85]]); g=[frozenset(np.nonzero(t>=0)[0].tolist()) for t in tab[n] if (t[t>=0]==r[t>=0]).all()]; K.append(g)
            per.append((i,K))
        ok=lambda ks:any((i not in sb or j not in sb) and any(len(a&b)>=4 for k in ks for a in Ki[k] for b in Kj[k]) for (i,Ki),(j,Kj) in itertools.combinations(per,2))
        reach["needed"]+=1; reach["two of its problems could agree on it itself"]+=ok([0]); reach["... on it or one step away"]+=ok(range(len(FF[h])))
print("A distinct needed principles, separate code",dict(A)); print("B mean distinct needed principles in 10 random middles per world, five worlds together %.1f"%R); print("C",dict(reach)); print("D",dict(two)); print("CPU",round(time.process_time()-t0))
