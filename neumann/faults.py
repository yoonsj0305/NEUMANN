"""python3 faults.py water|gas|frame n seed : the law of the parts is known by now. Something in the system is not as the map says, at any level (everything, a make of parts, one part, one joint, a part missing from the map).
Few instruments, few states. Is the right thing named? How many more instruments does it take, placed by itself, or anywhere?"""
import sys; from doubt import *; from cases import *
kind,n,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); mk={"water":water,"gas":gas,"frame":frame}[kind]; rng=np.random.default_rng(seed); K,m={"water":(5,12),"gas":(4,9),"frame":(3,9)}[kind]
K0=json.load(open(f"{H}/run/whole_{kind}_{dict(water=1,gas=1,frame=4)[kind]}.json")); d=len(K0["names"])
base=mk(1,K=2); W=base.world.what; s0=base.s; E0=int(np.isfinite(s0.res0).sum()); P=np.asarray(W["xy"] if kind!="water" else [W["xy"][x] for x in base.nodes],float); Jn=s0.w.J
law=Form(lambda x,t:t[0]+x@t[1:1+d],K0["law"][:1+d],"power") if K0["form"]=="power" else Form(lambda x,t:np.logaddexp(t[0]+x@t[1:1+d],np.clip(t[1+d]+x@t[2+d:],-50,50)),K0["law"],"sum of two"); th=np.array(K0["law"]); L1=[t for t in K0["told"]]
def ready(c):
    """what was learned before is put in: law, coordinate, and what was found wrong with the map"""
    s=c.s; K_=mk(dict(water=1,gas=1,frame=4)[kind]) if kind not in READY else None
    if K_ is not None: READY[kind]=(K_.s.LX.copy(),K_.s,float(np.abs(K_.s.w.load).sum(-1).sum(-1).max()/np.sqrt(K_.s.w.E)))
    s.LX,s.f1=READY[kind][0],READY[kind][2]
    if kind=="gas": k=READY[kind][1].coord; s.coord=Shifted(k.lo,k.hi) if K0["coord"]=="Shifted" else Power(k.lo,k.hi); s.held=np.where(s.w.fix.ravel(),s.held,16.)
    if kind=="water":
        for t in L1:
            if t[1]=="part": s.res[int(t[2])]=np.inf; s.res0[int(t[2])]=np.inf; shut.add(int(t[2]))
        s.extra=[]; s.w.load=s.w.load+(K0["whole"][0]*c.asked).reshape(s.w.load.shape); c.off=[("all consumption",c.asked*(1+K0["whole"][0]))]
    return np.array(K0["whole"]) if kind=="gas" else np.zeros(0)
READY={}; shut=set(); ready(base); tc0=ready(base); S=s0.whole(law,th,tc0); M=Mind(S,np.eye(len(s0.w.free))); kR=(M.k*np.einsum("lee->le",M.C)).mean(0); flow=np.abs(S.f).mean(0); strong=[e for e in range(E0) if flow[e]>.05*flow.max() and np.isfinite(s0.res[e])]; cut=[e for e in strong if kR[e]<.99]
def fault(r):
    """what is wrong: (level, place, how the true system is told)"""
    lv=r.choice(["whole","make","part","closed","joint","missing"] if kind=="water" else ["whole","make","part","closed","joint"] if kind=="gas" else ["whole","make","part","closed"])
    nm=(lambda e:base.pipes[e]["name"]) if kind=="water" else str
    if lv=="whole": x=float(r.choice([.8,1.2,1.35])); return lv,None,dict(factor=x)
    if lv=="make":
        G=[g for g in makes(s0) if len(g[1])>3 and flow[g[1]].max()>.2*flow.max() and g[0].startswith("parts with "+s0.names[0])]; g=G[r.integers(len(G))]; x={"water":.7,"gas":.85,"frame":.7}[kind]; g_=[int(e) for e in g[1] if e<E0]
        return lv,set(g_),dict(rough={nm(e):W_["rough"]*.6 for e in g_ for W_ in[base.pipes[e]]}) if kind=="water" else dict(diameter={str(e):W["diameter"][e]*x for e in g_}) if kind=="gas" else dict(area={str(e):W["area"][e]*x for e in g_})
    if lv=="part": e=int(r.choice(strong)); return lv,{e},dict(diameter={nm(e):base.pipes[e]["diameter"]*.6}) if kind=="water" else dict(diameter={str(e):W["diameter"][e]*.6}) if kind=="gas" else dict(area={str(e):W["area"][e]*.35})
    if lv=="closed": e=int(r.choice(cut)); return lv,{e},dict(closed=[nm(e)]) if kind=="water" else dict(closed=[e]) if kind=="gas" else dict(gone=[e])
    if lv=="joint":
        b=base.base if kind=="water" else np.array(W["load"]); j=int(r.choice([j for j in np.flatnonzero(b>np.quantile(b[b>0],.3)) if j in s0.w.free])); x=float(b[b>0].sum()*.06/b[j]); return lv,{j},(dict(leak={base.nodes[j]:1+x}) if kind=="water" else dict(leakage={str(j):1+x}))
    e=int(r.choice([e for e in s0.maybe])); X=s0.X[e]; return lv,{e},dict(new=[["n1",base.nodes[s0.w.a[e]],base.nodes[s0.w.b[e]],float(X[1]),float(X[0]),float(X[2])]])
if kind=="gas": # a leak is a load that nobody knows of
    ask0=base.world.ask
    def ask(leakage={},load={},**k): return ask0(load={j:v*leakage.get(j,1.) for j,v in load.items()},**k)
    base.world.ask=ask
R=[]; t0=time.process_time()
for i in ([int(sys.argv[sys.argv.index('-i')+1])] if '-i' in sys.argv else range(n)):
    r=np.random.default_rng([seed,i]); lv,where,how=fault(r)
    try: c=mk(1000*seed+i,K=K,m=m,**(dict(noise=.01) if kind=='gas' else {}),**(dict(fault=how) if kind=="water" else how))
    except Exception as e: print("skip",repr(e)[:80]); continue
    s=c.s; tc=ready(c); told=[]; right=lambda T:False
    def right(T,s=s): # the thing itself, not a neighbour
        if not T: return False
        _,k,w,x,_=T[0]; w=w[0] if isinstance(w,tuple) else w; return (lv=="whole" and k=="load") or (lv=="make" and k=="parts" and set(np.atleast_1d(w).tolist())==where) or (lv in("part","closed") and k=="part" and w in where) or (lv=="joint" and k=="joint" and w in where) or (lv=="missing" and k=="new" and w in where)
    if '-v' in sys.argv:
        C=suspects(s,law,th,tc,c.off,[j for j in s.w.free]); print('   truth',lv,where,how if len(str(how))<90 else '','| rank of truth',[i for i,q_ in enumerate(C) if right([(0,q_[2][0],q_[2][1] if len(q_[2])>1 and q_[2][0]!='load' else None,0,0)])][:1],'best',[(round(q_[0],1),q_[1]) for q_ in C[:4]],'n',s.y.size)
    if '-w' in sys.argv:
        w_=dict(whole=("load",c.off[0][1],how.get("factor",1)-1),make=("parts",np.array(sorted(where or [0])),-5.2*np.log(.85) if kind=="gas" else 0.),joint=("joint",next(iter(where or [0])),0.),missing=("new",next(iter(where or [0])),1.),part=("part",next(iter(where or [0])),14.),closed=("part",next(iter(where or [0])),np.inf))[lv]; r_=suppose(s,law,th,tc,w_,False,20); print('    from the truth: chi',r_ and r_['chi'],'numbers',r_ and r_['tc'])
    o=explain(s,law,th,tc,c.off,log=lambda t:None,free=False,most=1,enough=1.25,top=24); a=right(o["told"]); q=dict(level=str(lv),noticed=bool(o["told"]) or o["miss"]>1.25,miss=o["miss"],first=a,told=str(o["told"])[:120])
    if o["told"]:
        keep=(s.at.copy(),s.y.copy(),list(s.rivals),s.at_step,(s.extra,s.loose,s.res)); q["sure"]=o["told"][0][-1]
        for way,g in(("own",None),("anywhere",np.random.default_rng(i))):
            s.at,s.y=keep[0].copy(),keep[1].copy(); s.rivals,s.at_step=list(keep[2]),keep[3]; s.extra,s.loose,s.res=keep[4]; _,_,T,asked=settle(c,law,o["th"],o["tc"],o["told"],log=lambda t:None,most=5,rng=g); q[way]=dict(right=right(T),among=any(p>.05 and right([(0,w_[0],w_[1] if w_[0]!='load' else None,0,0)]) for p,_,w_,_ in s.rivals),asked=len(asked),sure=s.rivals[0][0])
    if lv in("part","closed","whole"): # the usual calibration with the same law and the same solver: every part and all loads free, held near none
        s.at,s.y=(keep[0].copy(),keep[1].copy()) if o["told"] else (s.at,s.y); s.extra,s.loose,s.res=[c.off[0][1]],[np.array([e]) for e in np.flatnonzero(np.isfinite(s.res0))],s.res0.copy(); best=None
        for sd in(.1,.5,2.):
            s.pl=1/sd**2; z=s.fit(law,th,np.r_[tc,0.,np.zeros(len(s.loose))],25,free=np.zeros(len(th),bool))
            if z is not None and (best is None or z[2]<.9*best[0]): best=(z[2],z[1][len(tc):])
        s.pl=1e-3
        if best is not None: x=best[1]; top=int(s.loose[int(np.argmax(np.abs(x[1:])))][0]); q["ridge"]=bool((top in where) if where else (abs(x[0])>.05 and np.abs(x[1:]).max()<abs(x[0])))
    R.append(q); print(kind,i,lv,"right" if a else "wrong: "+q["told"][:70]+" missed %.2f"%o["miss"],"sure %.2f"%q.get("sure",0),{w:(q[w]["right"],q[w]["among"],q[w]["asked"],round(q[w]["sure"],2)) for w in("own","anywhere") if w in q},flush=True)
json.dump(R,open(f"{H}/run/faults_{kind}_{seed}.json","w"),default=float); f=lambda w,k:np.mean([r[w][k] for r in R if w in r]); R=[r for r in R if r["noticed"]]; Q=[r for r in R if "ridge" in r]; print("  one part or all loads:",len(Q),"| named right at once",sum(r["first"] for r in Q),"| by the usual calibration",sum(r["ridge"] for r in Q)); print(kind,"noticed",len(R),"of",n)
for w in("own","anywhere"):
    Q=[r[w] for r in R if w in r]; ok=lambda q:q["sure"]>=.95; print("  more instruments",w,": certain and right",sum(ok(q) and q["right"] for q in Q),"| not certain, the truth among those left",sum((not ok(q)) and q["among"] for q in Q),"| certain and wrong",sum(ok(q) and not q["right"] for q in Q),"| neither",sum((not ok(q)) and not q["among"] for q in Q)+len(R)-len(Q),"| instruments",round(np.mean([q["asked"] for q in Q]),2))
