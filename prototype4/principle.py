"""One phenomenon under many conditions -> what is common, what differs, what holds in every explanation, and what the observations do not decide.
 network    lays all conditions over each other as one curve and finds what has to be done to it for each condition (collapse.py)
 exact      reads that one curve, with the rows of all conditions together; and grows laws for all conditions at once from there (many.cpp)
 back       a law read exactly says which of the network's ways of overlaying it needs, and is judged against the network on rows neither has seen
 known      curves from other phenomena are laid on that one curve first (library.py)
 essence    many explanations are kept, weighed, and asked what they agree on (essence.py)"""
from conditions import *; from collapse import Collapse,compose,ACTS; from essence import *; import library as LB
from codes import Codes,seen
class View:
    """the network's own reading: fitted without each hidden part, and on everything"""
    def __init__(s,Z,T,c,G,F,mask,seed,steps=2000,rw=None):
        import jax; s.C=C=Collapse.__new__(Collapse); Collapse.__init__(C,Z,T,c,G,F,seed,steps,most=4,only=mask,rw=rw); s.miss=[((C.pred(j)-T)*C.rw)[h] for j,h in enumerate(F)]; s.k5=5
    def __call__(s,X,c): return np.mean([s.C.pred(j,X[:,0],X[:,1:],c) for j in range(min(5,len(s.miss)))],0)
def understand(d,sec=60.,seed=0,log=print,known=None,ops=OPS,rounds=3,explain=True,use_net=True,search_=True):
    """d: X, y, c, G (rows sorted by condition) -> Law with .readings, .held, .open, .foresee"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); X,y,c,G=f_(d["X"]),f_(d["y"]),np.asarray(d["c"]),d["G"]; rng=np.random.default_rng(seed); sx,sy=frame(X,y); Z,T=X/sx,y/sy; all_=(Z,T,c); vv=float(np.var(T))
    if len(T)>900: i=np.sort(rng.choice(len(T),900,replace=False)); Z,T,c=Z[i],T[i],c[i]
    st=2000 if len(T)<350 else 1200; rw=None; ratio=0.; wall=None
    if len(T)>=60: # first a look at how large the errors of the instrument are where the values are large or small
        F0=folds(Z,c,G,np.random.default_rng(seed+5))[:3]; C0=Collapse(Z,T,c,G,F0,seed+5,st,most=4,only=15 if G>1 else 0); r0=np.concatenate(C0.raw); t0_=np.concatenate([T[h] for h in F0]); i0=np.concatenate([np.flatnonzero(h) for h in F0]); w_,ratio=errors_of(r0,np.abs(t0_+r0))
        if w_ is not None: rw=np.ones(len(T)); rw[i0]=w_; A_=np.mean((t0_+r0)**2); wf=lambda y:1/np.sqrt(1+ratio**2*y**2/A_); rw=wf(T); rw=np.maximum(rw,.003*rw.max()); nw=np.sqrt(np.mean(rw**2)); rw=rw/nw; wall=np.maximum(wf(all_[1]),.003*rw.max()*nw)/nw; log(f"  the instrument's error grows with what it shows; rows are weighed accordingly ({rw.max()/rw.min():.0f} to 1)")
    J=Judge(Z,T,c,G,rng,w=rw); vv=J.cap; W_=np.ones(len(T)) if rw is None else rw; nr=J.nr; val={}; tried=0; kshape={}; Rg_=np.array([np.ptp(T[c==g]) if np.any(c==g) else 1. for g in range(G)])+1e-12; made_up=0; rows=np.concatenate([np.flatnonzero(h) for h in J.F]); LB_=[places(Z[rows,0])]+([c[rows]] if G>=5 else []); eff=[float(len(T))]
    C=Collapse(Z,T,c,G,J.F[:3],seed,st,rw=rw); N=Codes(seen(Z),T,c,G,seed=seed,steps=st*3//4,raw=Z,rw=rw) if G>1 else None; floor=min(C.floor,N.floor if N else 9e9); k=bin(C.M[C.best[0]]).count("1"); km=min(4,max(k,N.k if N else 0)+1) if G>1 else 0
    log(f"  network: all {G} conditions are one curve changed by {' or by '.join(C.names(i) for i in C.best[:4])}: hidden part {C.err[C.best[0]]/vv:.4f} of the spread (without any change {C.err[0]/vv:.4f}, with free numbers {N.floor/vv if N else 0:.4f})   ({sec-left():.0f} s)")
    net_=View(Z,T,c,G,J.F,C.M[C.best[0]],seed,st,rw); nmiss=np.concatenate(net_.miss); ne=np.minimum(nmiss**2,J.cap*4); lay=list(dict.fromkeys(C.best[:2]+[min(C.ok,key=lambda i:C.err[i])])); R_={i:(lambda u,v,a,g:(u,v,a*W_,g))(*C.rows(i)) for i in lay}; masks=list(dict.fromkeys([C.M[i] for i in C.best[:4]]+[C.M[i] for i in lay])); inn=lambda e:float(J.memo[shape(e)][:nr].mean()); out=lambda e:float(J.memo[shape(e)][nr:].mean()) if len(J.memo[shape(e)])>nr else 0.
    def test(e):
        nonlocal made_up
        J(e)
        if invents(J.fits[shape(e)][0],Z,c,G,Rg_): made_up+=1; J.memo[shape(e)]=np.full(len(J.memo[shape(e)]),J.cap*4); return False
        val[shape(e)]=e; return True
    def put(f,ms,g):
        for m in ms:
            e=compose(f,m,g,G)
            if sum(q[0] in "{?" for q in e.split())>min(max(km,3),max(1,np.bincount(c,minlength=G).min()-1)): continue
            if shape(e) not in J.memo: test(e)
    enough=False; S=[]; first=["x0 1 *","x0 1.5 ^ 1 *","x0 .5 ^ 1 *","x0 -1 * exp 1 *","x0 1 * 1 + log 1 *","x0 x0 .5 + / 1 *","x0 -1 * exp -1 * 1 + 1 *","1 x0 -3 * 1 + exp 1 + / 1 *"] # the plain curves everybody would try
    for i in lay[:2]:
        u,v,a,g=R_[i]; x=np.concatenate([u[:,None],Z[:,1:]],1); z0=np.zeros(len(v),int); r=sorted([min((fit(x,v,z0,1,e,40,a) for e in LB.starts(f,rng,3)),key=lambda r:r[0]) for f in first],key=lambda r:r[0])
        for f,e in r[:4]: put(e,[C.M[i]]+([1] if G>1 and C.M[i]!=1 else []),g)
    if known is not None and known.curves:
        kshape=known.said()
        for i in lay[:2]:
            u,v,a,g=R_[i]; x=np.concatenate([u[:,None],Z[:,1:]],1); R=LB.recall(known,x,v,a,rng,sec*.05); tried+=len(R)
            for r,f,_ in R[:7]: put(f,[C.M[i]]+[m for m in masks if m!=C.M[i]][:1],g)
        if val: b=min(val.values(),key=inn); bo=min(out(e) for e in val.values()); no=float(ne[nr:].mean()) if len(ne)>nr else 9e9; good=[e for e in val.values() if inn(e)<=1.1*floor+1e-14*vv and out(e)<=1.15*min(bo,no)+1e-14*vv]; enough=len(good)>=1; log(f"  known curves laid on it: {tried} tried, best hidden part {inn(b)/vv:.4f}, beyond the range {bo/vv:.3f}"+(f" - {len(good)} say(s) as much as can be said, inside and beyond: no search" if enough else "")+f"   ({sec-left():.0f} s)")
    if not enough and search_:
        for i in lay: # the one curve, read by itself
            u,v,a,g=R_[i]; x=np.concatenate([u[:,None],Z[:,1:]],1); h=np.zeros(len(v),bool); h[rng.permutation(len(v))[:len(v)//4]]=True; z=np.zeros(len(v),int); F,m=search(x[~h],v[~h],z[~h],x[h],v[h],z[h],1,left()*.09,ops=ops,w=a[~h],wv=a[h],kmax=0,noise=C.err[i],seed=seed*7+i,maxl=22); tried+=m; t1=time.process_time()
            for r in sorted(F,key=lambda r:r["s"])[:7]+sorted(F,key=lambda r:r["v"])[:3]:
                if time.process_time()-t1>.07*sec: break
                put(r["e"],[C.M[i]]+[m for m in masks if m!=C.M[i]][:1],g)
        if val: b=min(val.values(),key=inn); log(f"  the one curve read exactly: {len(val)} laws put to the test, best hidden part {inn(b)/vv:.4f}   ({sec-left():.0f} s)")
        S=[bare_(e,G) for e in sorted(val.values(),key=lambda e:J.memo[shape(e)].mean())[:6]]; S0=S; pool={}
        for r in range(rounds): # and all conditions at once, from other rows each time
            h=J.F[r%min(5,len(J.F))]; a=~h; F,m=search(Z[a],T[a],c[a],Z[h],T[h],c[h],G,left()*.42/(rounds-r) if r else left()*.15,ops=ops,seeds=S,kmax=km,noise=floor,seed=seed*31+r,w=None if rw is None else rw[a],wv=None if rw is None else rw[h]); tried+=m
            for z in sorted(F,key=lambda z:z["s"])[:12]+sorted(F,key=lambda z:z["v"])[:7]: pool.setdefault(shape(z["e"]),z["e"])
            S=S0+[bare_(z["e"],G) for z in sorted(F,key=lambda z:z["v"])[:3]]
        for q,e in pool.items():
            if left()<.2*sec and val: break
            if q not in J.memo: test(e)
    said_=lambda q,e:plain(e) # what is known is tried first, but it is not believed more for being known
    def even(D):
        """inside and beyond the range, each in units of what the better laws reached there; beyond counts as much as inside only if enough was seen there"""
        L_=len(J.memo[next(iter(D))]); no_=L_-nr; be=.5*min(1.,no_/25); u=1e-14*vv+.02*floor; low=lambda z:float(np.sort([J.memo[s][z].mean() for s in D])[:5].mean())+u; a=low(slice(0,nr)); b=low(slice(nr,None)) if no_ else 1.
        return {s:np.r_[J.memo[s][:nr]/a*((1-be)*L_/nr),J.memo[s][nr:]/b*(be*L_/max(1,no_))] for s in D}
    def pick(D):
        R=even(D); m={s:R[s].mean() for s in D}; b=min(m,key=m.get); o=[]; top=sorted(m,key=m.get)[1:16]; de=[(shaky(R[q]-R[b],LB_)/((R[q]-R[b]).std()/math.sqrt(len(R[b]))+1e-300))**2 for q in top if m[q]>m[b]*1.001]; eff[0]=len(T)/max(1.,float(np.median(de)) if de else 1.); eff[0]=max(eff[0],4.); tol=luck(eff[0],len(D)); wide=1.5*math.sqrt(eff[0]/max(1.5,eff[0]-2))
        for s in D:
            z=R[s]-R[b]; se=shaky(z,LB_); s_=max(0.,z.mean())
            if s_<=1e-3*m[b] or (s_<=wide*se and m[s]<=tol*m[b]): o.append(s)
        return min(o,key=lambda s:1.5*said_(s,D[s])+.5*eff[0]*math.log(m[s])),b
    s,b=pick(val); log(f"  exact side: {tried} laws tried, evidence of {eff[0]:.0f} independent rows of {len(T)}, {len(J.memo)} put to the test ({made_up} said things happen where nobody looked); best hidden part {J.memo[b][:nr].mean()/vv:.4f}, beyond the range {J.memo[b][nr:].mean()/vv if len(ne)>nr else 0:.3f}; the network's own curve {ne[:nr].mean()/vv:.4f}, {ne[nr:].mean()/vv if len(ne)>nr else 0:.3f}   ({sec-left():.0f} s)")
    t1=time.process_time()
    for it in range(6):
        n0=len(val); stop=left()<.1*sec or (enough and time.process_time()-t1>.08*sec)
        if stop: break
        for t in {s,b}:
            for e in near(val[t]):
                if left()<.08*sec or (enough and time.process_time()-t1>.08*sec): break
                if shape(e) not in J.memo and sum(q[0] in "{?" for q in e.split())<=max(km,1): test(e)
        s2,b=pick(val)
        if s2==s and (len(val)==n0 or it>1): break
        s=s2
    x_,t_,c_=all_ if len(all_[1])<4000 else (Z,T,c); ww=None if rw is None else (wall if len(all_[1])<4000 else rw); e,mu,pr,s2=settle(x_,t_,c_,G,val[s],120,ww); law_w=ww; m0=J.memo[s]; val[s]=e
    law=Law(e=e,mu=mu,pr=pr,s2=s2,sx=sx,sy=sy,G=G,names=list(d["x"]),yn=d["yn"],hidden=float(m0[:nr].mean()/vv),beyond=float(m0[nr:].mean()/vv) if len(m0)>nr else None,floor=floor/vv,codes=k,forms=len(val),tried=tried,searched=not enough,known=shape(LB.master(e)) in kshape,range=[(float(a),float(b)) for a,b in zip(X.min(0),X.max(0))],net=net_,ways=[C.names(i) for i in C.best[:4]])
    law.text=say(e,law.names,sx); law.k=len(varying(e)); law.explained=None; law.alt=[]
    law.evidence=eff[0]; essence_(law,J,val,s,net_,nmiss,x_,t_,c_,X,all_[2],said_,even,rng,vv,(Z,T,c),log,ww,W_)
    if explain and d.get("U") is not None and law.k: explain_many(law,d,all_ if wall is None else all_+(wall,),log,seed)
    law.cpu=time.process_time()-t0; law.top=[(q,val[q],float(J.memo[q].mean()/vv)) for q in sorted(val,key=lambda q:J.memo[q].mean())[:12]]; return law
def essence_(law,J,val,s,net_,nmiss,x_,t_,c_,X,cfull,said_,even,rng,vv,sub,log,ww,W_):
    """keep the explanations that do about as well, weigh them, and ask what they agree on"""
    Z,T,c=sub; G=law.G; R=even(val); m={q:R[q].mean() for q in val}; best=min(m.values()); K=[s]+[q for q in sorted(m,key=m.get) if q!=s and m[q]<=2.5*best+1e-9][:13]; fin=[law.e]+[settle(x_,t_,c_,G,val[q],40,ww)[0] for q in K[1:]]
    miss=np.array([np.concatenate(J.miss[q]) for q in K]+[nmiss]); rows=np.concatenate([np.flatnonzero(h) for h in J.F]); dist=np.concatenate([beyond(Z[h,0],c[h],G,Z[~h,0],c[~h]) for h in J.F]); Rg=np.array([np.ptp(T[c==g]) if np.any(c==g) else 1. for g in range(G)])+1e-12; Rg=np.maximum(Rg,.1*np.median(Rg)); E=np.minimum(miss**2,J.cap*4); inside=dist<=0; pen=np.array([.7*said_(q,val[q]) for q in K]+[.7*45.]); n=law.evidence; gr=c[rows]; L_=[places(Z[rows,0]),gr]; sh=n/len(T)
    wi=weigh(E[:,inside],pen,n,rng,groups=[l[inside] for l in L_]); wo=weigh(E[:,~inside],pen,max(3,(~inside).sum()*.5*sh),rng,groups=[l[~inside] for l in L_]) if (~inside).sum()>=4 else wi
    cap=(T.min()-2*np.ptp(T),T.max()+2*np.ptp(T)); miss=miss/W_[rows]; P=miss+T[rows]; mi,si=mix(P,wi,cap); mo,so=mix(P,wo,cap); mm,ss=np.where(inside,mi,mo),np.where(inside,si,so); first=np.zeros(len(rows),bool); first[:sum(int(h.sum()) for h in J.F[:J.k5])]=True; ms=mm-T[rows]; law.shared=Shared(Z[rows,0],ms,first); un=~first&inside; mc=mm.copy()
    if law.shared.u is not None: mc[first]-=law.shared.loo
    law.trust=Trust(mc-T[rows],mc,ss,dist,Rg[gr],un,law.evidence,G,len(np.unique(np.round(Z[rows,0][~inside],9)))); law.fin=fin; law.wi,law.wo,law.cap=wi,wo,cap; law.Rg=Rg; law.seen=(X[:,0]/law.sx[0],cfull); law.alt=[((f,None),0.) for f in fin[1:]]
    b=int(np.argmax((wi+wo)[:-1]))
    if b and (wi+wo)[b]>1.5*(wi+wo)[0]: # what is said is the most trusted reading
        K[0],K[b]=K[b],K[0]; fin[0],fin[b]=fin[b],fin[0]; miss[[0,b]]=miss[[b,0]]; wi[[0,b]]=wi[[b,0]]; wo[[0,b]]=wo[[b,0]]; law.e,law.mu,law.pr,law.s2=settle(x_,t_,c_,G,fin[0],80,ww); fin[0]=law.e; law.text=say(law.e,law.names,law.sx); law.k=len(varying(law.e)); law.alt=[((f,None),0.) for f in fin[1:]]; z=J.memo[K[0]]; law.hidden=float(z[:J.nr].mean()/vv); law.beyond=float(z[J.nr:].mean()/vv) if len(z)>J.nr else None; law.known=law.known
    law.readings=[(f,float(w)) for f,w in zip(fin,.5*wi+.5*wo)]+[(None,float(.5*wi[-1]+.5*wo[-1]))]
    # ---- what holds: asked of every reading and of its refits without parts of the rows
    lo=np.median([Z[c==g,0].min() for g in range(G) if np.any(c==g)]); hi=np.median([Z[c==g,0].max() for g in range(G) if np.any(c==g)]); x=grid(lo,hi); gs=np.arange(G) if G<=24 else rng.choice(G,24,replace=False); xg=np.concatenate([np.r_[x[:,None],] for _ in gs]); XG=np.concatenate([xg]+[np.repeat(np.array([np.median(Z[c==g,1:],0) for g in gs]),len(x),0)],1) if Z.shape[1]>1 else xg; cg=np.repeat(gs,len(x)); votes={}
    noise=math.sqrt(law.trust.c)
    def ask(e,w):
        y=(value(XG,cg,G,e) if e is not None else net_(XG,cg)).reshape(len(gs),-1)
        if not np.all(np.isfinite(y)): return
        t=traits(y,x)
        for q,v in t.items():
            if v is not None: votes.setdefault(q,{}); votes[q][v]=votes[q].get(v,0)+w
    for r,(q,w) in enumerate(zip(K+[None],wi)):
        if w<.004: continue
        F=[fin[r]]+J.fits[q][:J.nin] if q is not None else [None]
        for f in F: ask(f,w/len(F))
    law.held={}; law.open={}
    for q,v in votes.items():
        t=sum(v.values()); a=max(v,key=v.get); p_=v[a]/t; law.held[q]=(a,float(p_)); 
        if p_<.9: law.open[q]={k:round(float(z/t),2) for k,z in sorted(v.items(),key=lambda z:-z[1])[:3]}
    try: # a witness that knows no formulas: a smooth curve through the same rows. what it denies is not called certain
        from compare import gp
        w_=traits(np.asarray(gp(Z,T,c,G,XG,cg,0)[0]).reshape(len(gs),-1),x)
        for q,(a,p_) in list(law.held.items()):
            if p_>=.9 and w_.get(q) not in(None,a): law.held[q]=(a,.5); law.open[q]={a:round(.5*p_,2),w_[q]+" (says a smooth curve without formula)":.5}
    except Exception as e_: log(f"  (no witness: {e_!r})")
    if G>1: # what differs between conditions: asked of the exact readings, in the words the network brought
        W={}; rngs=[(Z[c==g,0].min(),Z[c==g,0].max()) if np.any(c==g) else (lo,hi) for g in range(G)]; xs=lambda g:grid(*rngs[g],m=25)
        for r in np.argsort(-wi[:-1])[:5]:
            if wi[r]<.03 or Z.shape[1]>1: continue
            q=ways_of(fin[r],G,xs,noise); W[q]=W.get(q,0)+float(wi[r])
        W=W or {w:1/len(law.ways) for w in law.ways}; t=sum(W.values())+(wi[-1] if set(law.ways)-set(" = ".join(W).split(" = ")) else 0); a=max(W,key=W.get); law.held["conditions differ by"]=(a,W[a]/t); law.netways=law.ways
        if W[a]/t<.9: law.open["conditions differ by"]={k:round(v/t,2) for k,v in sorted(W.items(),key=lambda z:-z[1])[:3]}
        law.ways=[a]+[k for k in W if k!=a]
    # ---- where one more observation would tell them apart
    x2=np.r_[x,hi+(hi-lo)*np.linspace(.03,.5,12)]; XN=np.zeros((len(gs)*len(x2),Z.shape[1])); XN[:,0]=np.tile(x2,len(gs)); XN[:,1:]=np.repeat(np.array([np.median(Z[c==g,1:],0) for g in gs]).reshape(len(gs),-1),len(x2),0); cn=np.repeat(gs,len(x2)); Y=np.array([value(XN,cn,G,f) for f in fin]+[net_(XN,cn)]); sp=np.where(np.tile(x2,len(gs))<=hi,mix(Y,wi,cap)[1],mix(Y,wo,cap)[1])/noise; i=int(np.argmax(np.where(np.tile(x2,len(gs))<=hi+.3*(hi-lo),sp,0))); law.next=dict(x=float(np.tile(x2,len(gs))[i]*law.sx[0]),condition=int(cn[i]),apart=float(sp[i]))
def foresee(law,X,c,level=.95):
    """-> what is expected, and the interval; readings weighed for inside and for beyond"""
    Z=f_(X)/law.sx; c=np.asarray(c); Y=np.array([value(Z,c,law.G,f) for f in law.fin]+[law.net(Z,c)]); d=beyond(Z[:,0],c,law.G,*law.seen); a,sa=mix(Y,law.wi,law.cap); b,sb=mix(Y,law.wo,law.cap); m=np.where(d>0,b,a); s=np.where(d>0,sb,sa); r,new=law.shared(Z[:,0]); m=m-np.where(d>0,0,r); h=law.trust.half(m,s,d,law.Rg[c],level,new); return m*law.sy,(m-h)*law.sy,(m+h)*law.sy
def explain_many(law,d,A,log,seed):
    """what differs, said by what is known of the conditions, for every trusted reading, once as plainly and once as closely as can be; no single one is chosen here"""
    o=[]; w=law.wi+law.wo; seen_=set()
    for r in np.argsort(-w[:-1])[:5]:
        e=law.fin[r]
        if not len(varying(e)): continue
        for closest in((False,True) if d["G"]>=12 else (False,)): # few conditions: only the plain way of saying what differs
            L=Law(**{**law.__dict__,"e":e,"closest":closest})
            try: explain_(L,d,A,log,2.,seed)
            except Exception: continue
            q=shape(L.explained["e"])
            if q in seen_: continue
            seen_.add(q); m=d["G"]; f=np.maximum(L.explained["err"],1e-6); o.append((L.explained,float(max(w[r],.02)/(.05+np.mean(np.minimum(f,2.))))))
    if o: law.explained=max(o,key=lambda z:z[1])[0]; law.explains=o
def foretell_many(law,X,U): 
    P=[]; 
    for ex,w in law.explains: Z=np.concatenate([f_(X)/law.sx,f_(U)/ex["su"]],1); P.append(value(Z,np.zeros(len(Z),int),1,ex["e"]))
    m,s=mix(np.array(P),np.array([w for _,w in law.explains]),law.cap); return m*law.sy,s*law.sy
def tell(law,log=print):
    log(f"  law: {law.yn} = {law.sy:.4g} * [ {law.text} ]"); log("  holds in every explanation: "+"; ".join(f"{q}: {v}" for q,(v,p_) in law.held.items() if p_>=.9 and v not in("-","mixed")))
    if law.open: log("  not decided by these observations: "+"; ".join(f"{q}: "+" or ".join(f"{a} ({p_:.0%})" for a,p_ in v.items()) for q,v in law.open.items())); log(f"    one more observation at {law.names[0]} = {law.next['x']:.4g} would tell most (explanations part by {law.next['apart']:.1f} times the noise)")
    log("  trusted: "+", ".join(f"{w:.2f} {'network' if e is None else say(e,law.names)[:60]}" for e,w in sorted(law.readings,key=lambda z:-z[1])[:4]))
if __name__=="__main__":
    import data,sys
    for nm in sys.argv[2].split(","): d=data.T[nm](); print("==",nm); l=understand(d,float(sys.argv[1]),seed=1); tell(l); print(f"  {l.cpu:.0f} s")
