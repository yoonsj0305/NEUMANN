"""Ways of rebuilding, learned and not given. The only act there is: give one part another number (nothing at all is a number too). Chains of such acts may pass through states that break what is asked;
what counts is where the chain ends. On small wholes blind chains are played, the ones that ended well are cut down to what they needed, and a network learns which act to try next in which state.
What it learned is written in quantities every whole has, so it can be used on a whole of another kind."""
import sys,os,json,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H]
from whole import *; from mind import Mind; from kinds import *
FEATS=["price of the act","breach now","breach after","gain in hand","breach mended per price","size ratio","takes out","puts in","the rest can do without it","work it does per price","felt by the last act","closest limit after","step"]
class Draft:
    """a design in the mind: sizes of every part, what each scenario (as it is, or with something failed) feels, price, breach"""
    def __init__(s,W,z,scen=((),),solve=True):
        s.W,s.w,s.z,s.scen=W,W.w,np.array(z,int),scen; s.S=np.r_[0.,W.sizes]; s.n=len(s.S); E=np.arange(s.w.E); s.P=np.stack([np.where(q>0,W.price(np.full(s.w.E,max(q,1e-9)),E),0.) for q in s.S],1); s.Rz=np.stack([s.w.resist(np.full(s.w.E,q),E) for q in s.S],1); s.start=s.price=s.cost(); s.last=None; s.step=0
        if solve: s.look()
    def cost(s): return float(s.P[np.arange(s.w.E),s.z].sum())
    def look(s):
        """solve in full, every scenario"""
        s.m=[]; s.ok=True; r=s.Rz[np.arange(s.w.E),s.z]
        for f in s.scen:
            q=r.copy(); q[list(f)]=np.inf; S=s.w.solve(q)
            if S is None: s.ok=False; s.breach=1e9; return s
            s.m.append(Mind(S,s.W.M)); 
        s.breach=s.now()+(0. if s.w.kind not in("frame","grid") or s.breach_free(r) else 1.); return s
    def breach_free(s,r): # nothing may be left as a mechanism, nobody left without supply
        if s.w.kind=="frame": return all(m.S.stands() for m in s.m)
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; i=np.isfinite(r); return cc(coo_matrix((np.ones(i.sum()),(s.w.a[i],s.w.b[i])),shape=(s.w.J,)*2),directed=False)[0]==1
    def use(s,v): # how much of each limit is used: 1 is the limit
        W=s.W
        if hasattr(W,"usage"): return W.usage(v)
        return np.where(np.isfinite(v),np.maximum(v/W.hi if np.isscalar(W.hi) else (v-W.mid)/(W.hi-W.mid),v/W.lo if np.isscalar(W.lo) else (v-W.mid)/(W.lo-W.mid)),1e6)
    def over(s,v,on=None,soft=1.):
        u=s.use(v)/soft; own=s.W.own
        if own is not None: on=(s.z>0) if on is None else on; g=on[...,own]|(own<0); u=np.where(g if g.ndim==1 else g[:,None,:],u,0.) # a part that is not there has no limits of its own
        return np.minimum(np.maximum(u-1-1e-9,0),20.).sum((-1,-2)),u.max((-1,-2))
    def loops(s,on): # how many loops too many, where a tree is asked for
        return max(0,int(on.sum())-(s.w.J-1-s.W.extra)) if s.W.tree else 0
    def goal(s,v): return 0. if s.W.goal is None else s.W.goal(v)
    def now(s): q=[s.over(m.v,None if s.W.own is None or not f else (s.z>0)&~np.isin(np.arange(s.w.E),f),s.W.relax if f else 1.) for m,f in zip(s.m,s.scen)]; t=sum(a for a,_ in q); s.near=max(b for _,b in q); s.price=s.cost()+s.goal(s.m[0].v); return float(t)+s.loops(s.z>0)
    def cp(s): o=object.__new__(Draft); o.__dict__.update(s.__dict__); o.z=s.z.copy(); o.m=[m.cp() for m in s.m]; return o
    def options(s):
        """every single act: which part, which size, breach and price afterwards as the law foresees them"""
        n=s.n; e=np.repeat(np.arange(s.w.E),n); j=np.tile(np.arange(n),s.w.E); keep=j!=s.z[e]
        if not s.W.zero: keep&=j>0
        if s.W.must is not None: keep&=s.W.must[e,j]
        e,j=e[keep],j[keep]; on=None
        if s.W.own is not None: on=np.repeat((s.z>0)[None],len(e),0); on[np.arange(len(e)),e]=j>0
        b=np.zeros(len(e)); near=np.zeros(len(e)); g=np.zeros(len(e))
        for i,m in enumerate(s.m):
            f=s.scen[i]; r=np.where(np.isin(e,f),np.inf,s.Rz[e,j]) if len(f) else s.Rz[e,j]; v=m.one(e,r); o,u=s.over(v,on if on is None or not len(f) else on&~np.isin(np.arange(s.w.E),f)[None],s.W.relax if len(f) else 1.); b+=o; near=np.maximum(near,u)
            if i==0 and s.W.goal is not None: g=s.W.goal(v)
        if s.W.tree: c=(s.z>0).sum()-(s.z[e]>0)+(j>0); b=b+np.maximum(0,c-(s.w.J-1-s.W.extra))
        return e,j,b,near,s.cost()-s.P[e,s.z[e]]+s.P[e,j]+g
    def feats(s,e,j,b,near,p):
        m=s.m[0]; unit=max(s.price,1e-12)/max((s.z>0).sum(),1); d=(p-s.price)/unit; k=np.abs(m.k).max(0)[e]; R=np.abs(m.C).max(0)[e,e]; kR=np.clip(k*R,0,1); work=np.abs(m.f*m.s).max(0); pw=work/np.maximum(s.P[np.arange(s.w.E),s.z],unit*.02); old,new=s.S[s.z[e]],s.S[j]; sg=lambda x:np.sign(x)*np.log1p(np.abs(x))
        if s.last is None: c=np.zeros(len(e))
        else: C=np.abs(m.C).max(0); c=C[e,s.last]/np.sqrt(np.maximum(C[e,e]*C[s.last,s.last],1e-300))
        big=max(s.S.max(),1e-12); ratio=np.where((old>0)&(new>0),np.log(np.maximum(new,1e-12)/np.maximum(old,1e-12)),np.where(new>0,2.,-2.)); mend=(s.breach-b)/np.maximum(np.abs(d),.05)
        return np.stack([sg(3*d),np.full(len(e),sg(3*s.breach)),sg(3*b),np.full(len(e),sg(3*(s.start-s.price)/unit)),sg(mend),ratio,(new==0)*1.,(old==0)*1.,-np.log10(np.maximum(1-kR,1e-4)),np.log10(np.maximum(pw[e]/(np.median(pw[s.z>0])+1e-300),1e-3)),c,np.clip(near,0,3),np.full(len(e),s.step/4)],1)
    def do(s,e,j):
        for i,m in enumerate(s.m): m.change(e,np.inf if e in s.scen[i] else s.Rz[e,j])
        s.z[e]=j; s.last=e; s.step+=1; s.breach=s.now(); return s
class Taste:
    """a small network: how promising is this act in this state"""
    def __init__(s,P=None): s.P=P
    def __call__(s,X):
        if s.P is None: return np.zeros(len(X))
        h=(X-s.P[0])/s.P[1]
        for A,b in s.P[2:-1]: h=np.tanh(h@A+b)
        A,b=s.P[-1]; return (h@A+b)[:,0]
    def learn(s,data,seed=0,steps=1500,W=24):
        """data: (features of all acts open in a state, the one that turned out to be needed, weight)"""
        import jax,jax.numpy as jnp,optax; rng=np.random.default_rng(seed); K=48; X=[];w=[]
        for F,i,q in data: o=rng.choice(len(F),min(K-1,len(F)),replace=False); x=np.r_[F[i][None],F[o]]; X.append(np.r_[x,np.repeat(x[:1]*0-1e3,K-len(x),0)] if len(x)<K else x); w.append(q)
        X=np.array(X); w=np.array(w); pad=X[:,:,0]<-900; f=X[~pad]; mu,sd=f.mean(0),f.std(0)+1e-3; Z=np.where(pad[...,None],0,(X-mu)/sd); sizes=[X.shape[2],W,W,1]; P=[(jnp.array(rng.normal(size=(a,b))/np.sqrt(a)),jnp.zeros(b)) for a,b in zip(sizes[:-1],sizes[1:])] if s.P is None else [(jnp.array(a),jnp.array(b)) for a,b in s.P[2:]]
        if s.P is not None: mu,sd=s.P[0],s.P[1]; Z=np.where(pad[...,None],0,(X-mu)/sd)
        n=len(Z); hold=rng.random(n)<.15; tr=np.flatnonzero(~hold); opt=optax.adam(3e-3); st=opt.init(P)
        def score(P,z):
            for A,b in P[:-1]: z=jnp.tanh(z@A+b)
            return (z@P[-1][0]+P[-1][1])[...,0]
        def loss(P,z,m,q): l=jnp.where(m,-1e9,score(P,z)); return -jnp.mean(q*jax.nn.log_softmax(l,-1)[:,0])+1e-4*sum(jnp.sum(a**2) for a,_ in P)
        up=jax.jit(lambda P,st,z,m,q:(lambda g:(lambda u:(optax.apply_updates(P,u[0]),u[1]))(opt.update(g,st)))(jax.grad(loss)(P,z,m,q))); vl=jax.jit(loss); best=(np.inf,P)
        for t in range(steps):
            i=rng.choice(tr,min(256,len(tr))); P,st=up(P,st,Z[i],pad[i],w[i])
            if t%100==99: v=float(vl(P,Z[hold],pad[hold],w[hold])) if hold.sum()>5 else 0; best=min(best,(v,P),key=lambda q:q[0])
        l=np.where(pad[hold],-1e9,np.array(score(best[1],Z[hold]))); s.right=float(np.mean(l[:,0]>=l.max(1))) if hold.sum()>5 else np.nan; s.P=[mu,sd]+[(np.array(a),np.array(b)) for a,b in best[1]]; return s
    def save(s,f): np.savez(f,mu=s.P[0],sd=s.P[1],**{f"A{i}":a for i,(a,b) in enumerate(s.P[2:])},**{f"b{i}":b for i,(a,b) in enumerate(s.P[2:])})
    @staticmethod
    def load(f): q=np.load(f); return Taste([q["mu"],q["sd"]]+[(q[f"A{i}"],q[f"b{i}"]) for i in range(3)])
def may(D,z): # sizes that are not on offer for a part go back to what they were
    return z if D.W.must is None else np.where(D.W.must[np.arange(len(z)),z],z,D.z)
def chain(D,taste,rng,depth=4,heat=1.,tol=1e-6,free=.15,ahead=True):
    """one chain from a draft that keeps what is asked -> (acts, better draft or None)"""
    d=D.cp(); d.start=D.price; d.last=None; d.step=0; acts=[]; best=None
    for _ in range(depth):
        e,j,b,near,p=d.options(); 
        if len(acts): q=~np.isin(e,[a[0] for a in acts]); e,j,b,near,p=e[q],j[q],b[q],near[q],p[q]
        end=np.flatnonzero((b<=tol)&(p<D.price*(1-1e-9))) if ahead else [] # the law shows every act at once: one that ends the chain well is seen, not guessed
        if len(end) and rng.random()<.9: i=int(end[np.argmin(p[end])])
        elif taste is None or rng.random()<free: i=rng.integers(len(e))
        else: s=taste(d.feats(e,j,b,near,p))/heat; i=int(np.argmax(s+rng.gumbel(size=len(s))))
        acts.append((int(e[i]),int(j[i]),int(d.z[e[i]]))); d.do(e[i],j[i])
        if d.breach<=tol and d.price<D.price*(1-1e-9): best=d; break
        if d.breach>500: break
    return acts,best
def needed(D,acts,tol=1e-6):
    """cut a chain that ended well down to what it needed: acts whose undoing leaves it as good or better are dropped"""
    acts=list(acts); z=D.z.copy()
    def end(A): d=D.cp(); [d.do(e,j) for e,j,_ in A]; return (d.breach<=tol,d.price)
    ok,p=end(acts); again=True
    while again and len(acts)>1:
        again=False
        for i in range(len(acts)):
            A=acts[:i]+acts[i+1:]; o,q=end(A)
            if o and q<=p+1e-12: acts,p,again=A,q,True; break
    return acts,p
def lessons(D,acts,gain):
    """the states along a chain that ended well, every act that was open there, and which one was needed"""
    d=D.cp(); d.start=D.price; d.last=None; d.step=0; o=[]
    for n,(e,j,_) in enumerate(acts):
        E,J,b,near,p=d.options(); i=np.flatnonzero((E==e)&(J==j)); 
        if len(i)==0: return []
        o.append((d.feats(E,J,b,near,p),int(i[0]),gain)); d.do(e,j)
    return o
def begin(W,scen=((),)):
    """everything there and as large as it takes"""
    for i in range(1,len(W.sizes)+1):
        D=Draft(W,np.full(W.w.E,i),scen)
        if D.ok and D.breach<=1e-6: return D
    return None
def rebuild(D,taste,rng,sec=5.,depth=4,learn=None,shake=0.,relax=None):
    """go on with chains while the time lasts; every better draft is solved in full before it is believed. taste: one habit, several, or none;
    between them, and going without any, the program chooses by what has paid in this very problem, per second of its own work"""
    t=time.process_time(); best=D; cur=D; tries=0; hist=[(0.,D.price)]; false=0; dry=0; arms=[(h,T) for T in ([] if taste is None else taste if isinstance(taste,(list,tuple)) else [taste]) for h in(.6,1.6)]+[(1.,None)]; won=np.ones(len(arms))*.5; lost=np.ones(len(arms))*2.; spent=np.full(len(arms),1e-3)
    while time.process_time()-t<sec:
        k=int(np.argmax(rng.beta(won,lost)/(spent/(won+lost)))); t0=time.process_time(); acts,d=chain(cur,arms[k][1],rng,depth,arms[k][0]); tries+=1; dry+=1; T=None if d is None else Draft(D.W,d.z,D.scen); good=T is not None and T.ok and T.breach<=1e-6 and T.price<cur.price-1e-12; false+=T is not None and not good; won[k]+=good; lost[k]+=not good; spent[k]+=time.process_time()-t0
        if good and relax: # must it also hold when any one part fails? all failures are foreseen at once; the one that breaks it is kept in mind from now on
            e,b=weakest(T,relax)
            if b>1e-6: good=False; false+=1; cur=Draft(D.W,cur.z,mindful(cur.scen,e)); D=Draft(D.W,D.z,cur.scen)
        if tries%50==0: won=.5+(won-.5)*.7; lost=.5+(lost-.5)*.7; spent*=.7 # what paid long ago counts less
        if not good:
            if shake and dry>shake: # nothing for long: a step back from the best, and another way
                z=best.z.copy(); up=rng.choice(len(z),min(3,len(z)),replace=False); z[up]=np.minimum(z[up]+rng.integers(1,4,len(up)),D.n-1); c=Draft(D.W,may(best,z),D.scen); dry=0
                if c.ok and c.breach<=1e-6 and (not relax or weakest(c,relax)[1]<=1e-6): cur=c
            continue
        if learn is not None: q,p=needed(cur,acts); learn+=lessons(cur,q,min((cur.price-p)/cur.price*20,1.))
        cur=T; dry=0
        if T.price<best.price-1e-9: best=T; hist.append((time.process_time()-t,T.price))
    best.tries,best.false,best.hist=tries,false,hist; best.arms=[round(float(w/(w+l)),3) for w,l in zip(won,lost)]; return best
def mindful(scen,e,most=9): # the failures kept in mind: the newest few
    s=[f for f in scen if f and f!=(e,)][-(most-1):]; return ((),)+tuple(s)+((e,),)
def steep(D,rng,sec,shake=True,relax=None):
    """a strong rival written by hand, using the same law: the best single act; when none is left, the best pair of acts among all pairs; when none is left, a step back and again"""
    t=time.process_time(); best=cur=D; false=0; hist=[(0.,D.price)]; bad=[]
    def try_(d,acts): 
        for e,j in acts: d.do(e,j)
        T=Draft(D.W,d.z,cur.scen)
        if relax and T.ok and T.breach<=1e-6:
            w,b=weakest(T,relax)
            if b>1e-6: T.ok=False; bad.append(w)
        return T
    while time.process_time()-t<sec:
        e,j,b,near,p=cur.options(); ok=np.flatnonzero((b<=1e-6)&(p<cur.price*(1-1e-9))); done=False
        for i in ok[np.argsort(p[ok])][:3]:
            T=try_(cur.cp(),[(e[i],j[i])])
            if T.ok and T.breach<=1e-6 and T.price<cur.price: cur=T; done=True; break
        if not done:
            top=(cur.price*(1-1e-9),None)
            for i in rng.permutation(np.flatnonzero(p<cur.price)): # one act that saves, any other that mends
                if time.process_time()-t>sec: break
                d=cur.cp().do(e[i],j[i]); E,J,B,_,Q=d.options(); q=np.where((B<=1e-6)&(E!=e[i]),Q,np.inf); k=int(np.argmin(q))
                if q[k]<top[0]: top=(q[k],((e[i],j[i]),(E[k],J[k])))
            if top[1]:
                T=try_(cur.cp(),top[1])
                if T.ok and T.breach<=1e-6 and T.price<cur.price: cur=T; done=True
        if cur.price<best.price-1e-9: best=cur; hist.append((time.process_time()-t,cur.price))
        if bad: cur=Draft(D.W,cur.z,mindful(cur.scen,bad[-1])); again=not done; bad.clear(); 
        else: again=False
        if not done and not again:
            for _ in range(20): 
                z=best.z.copy(); u=rng.choice(len(z),min(3,len(z)),replace=False); z[u]=np.minimum(z[u]+rng.integers(1,4,len(u)),best.n-1); z=may(best,z); c=Draft(D.W,z,cur.scen)
                if c.ok and c.breach<=1e-6 and (not relax or weakest(c,relax)[1]<=1e-6): cur=c; break
    best.hist=hist; return best
def genes(D,rng,sec,pop=40):
    """a genetic algorithm with the same solver and the usual penalty"""
    t=time.process_time(); W=D.W; n=D.n; lo=0 if W.zero else 1; must=W.must; P=rng.integers(lo,n,(pop,W.w.E)); P[0]=D.z; pick=lambda: rng.integers(lo,n,W.w.E)
    if must is not None: P=np.array([[rng.choice(np.flatnonzero(must[e])) for e in range(W.w.E)] for _ in range(pop)]); P[0]=D.z
    def cost(z): d=Draft(W,z,D.scen); return (d.price*(1+min(d.breach,50)) if d.ok else 1e30,d.price if d.ok and d.breach<=1e-6 else np.inf,d) 
    best=D; F=[]
    for z in P: c=cost(z); F.append(c[0]); best=c[2] if c[1]<best.price else best
    F=np.array(F)
    while time.process_time()-t<sec:
        a,b=[min(rng.integers(pop,size=3),key=lambda i:F[i]) for _ in range(2)]; z=np.where(rng.random(W.w.E)<.5,P[a],P[b]); m=rng.random(W.w.E)<1.5/W.w.E; step=np.clip(z+rng.integers(-3,4,W.w.E),lo,n-1); new=np.where(rng.random(W.w.E)<.6,step,pick()); z=np.where(m,new,z)
        if must is not None: z=np.where(must[np.arange(W.w.E),z],z,P[a])
        c=cost(z); i=int(np.argmax(F)); 
        if c[0]<F[i]: P[i],F[i]=z,c[0]
        if c[1]<best.price-1e-9: best=c[2]
    return best
def anneal(D,rng,sec,depth=3,relax=None):
    """simulated annealing without the law of changes: every try is solved in full; one to three parts at a time, the usual penalty and cooling, started again from the best"""
    t=time.process_time(); W=D.W; n=D.n; lo=0 if W.zero else 1; best=cur=D; c0=D.price; T0,T1=.05*D.price,1e-4*D.price; hist=[(0.,D.price)]; cost=lambda d:(d.price+c0*.5*min(d.breach,20)) if d.ok else 1e30; F=cost(D); R=3
    for lap in range(R):
        cur=best; F=cost(cur)
        while True:
            x=((time.process_time()-t)-lap*sec/R)/(sec/R)
            if x>=1: break
            z=cur.z.copy(); e=rng.choice(W.w.E,rng.integers(1,depth+1),replace=False); u=rng.random(len(e)); z[e]=np.where(u<.7,np.clip(z[e]+rng.integers(-2,3,len(e)),lo,n-1),rng.integers(lo,n,len(e))); z=may(cur,z); d=Draft(W,z,D.scen)
            if relax and d.ok and d.breach<=1e-6: d.breach+=weakest(d,relax)[1]
            G=cost(d); T=T0*(T1/T0)**x
            if G<F or rng.random()<np.exp(-(G-F)/T): cur,F=d,G
            if d.ok and d.breach<=1e-6 and d.price<best.price-1e-9: best=d; hist.append((time.process_time()-t,d.price))
    best.hist=hist; return best
def weakest(D,relax):
    """which part, if it failed, would break what is asked (loosened by relax) the most? all of them foreseen at once with the law, nothing solved -> (part, breach)"""
    m=D.m[0]; e=np.flatnonzero(D.z>0); V=m.one(e,np.full(len(e),np.inf)); on=np.repeat((D.z>0)[None],len(e),0); on[np.arange(len(e)),e]=False; u=D.use(V); own=D.W.own
    if own is not None: g=on[:,own]|(own<0); u=np.where(g[:,None,:],u,0.)
    b=np.minimum(np.maximum(u/relax-1-1e-9,0),20.).sum((1,2)); b=np.where(np.min(1-m.k[:,e]*m.C[:,e,e],0)<1e-6,20.,b) # a part that alone carries its stretch: without it something hangs loose, though no limit may tell
    i=int(np.argmax(b)); return int(e[i]),float(b[i])
def trusty(D,way,rng,sec,relax=2.,T=None):
    """rebuild so that what is asked still holds, loosened, when any one part fails"""
    D.W.relax=relax
    if weakest(D,relax)[1]>1e-6: return None
    b=steep(D,rng,sec,relax=relax) if way=="hand" else anneal(D,rng,sec,relax=relax) if way=="anneal" else rebuild(D,T,rng,sec,shake=60,relax=relax); b.minded=len(b.scen)-1; return b
def rethink(W,T,rng,sec=10.,top=5):
    """the question itself looked at again: which of the things asked decide the design at all, what does each of them cost, and does the design stay right when only those are kept in mind?"""
    import copy
    def loosened(keep,soft): # keep: which demands stay; soft: factor on the room of each
        V=copy.copy(W); V.M=W.M[keep]; s=soft[keep]
        if np.isscalar(W.hi): V.M=V.M/s[:,None]; V.own=None if W.own is None else W.own[keep]
        else: V.lo=(W.mid-(W.mid-W.lo[keep])*s); V.hi=W.hi[keep]
        return V
    best=lambda D,t:min(steep(D,np.random.default_rng(2),t).price,rebuild(D,T,np.random.default_rng(2),t,shake=60).price)
    b=steep(rebuild(begin(W),T,rng,3*sec,shake=60),rng,sec); u=b.use(b.m[0].v); on=np.ones(u.shape[1],bool) if W.own is None else (W.own<0)|(b.z>0)[np.maximum(W.own,0)]; u=np.where(on,u,0).max(0); order=np.argsort(-u); tight=int((u>.97).sum()); base=best(Draft(W,b.z),sec); every=np.arange(len(u)); R=dict(price=b.price,asked=len(u),tight=tight,each=[])
    for i in order[:top]: s=np.ones(len(u)); s[i]=1.1; R["each"].append((f"joint {W.w.joints[W.w.free[i]//W.w.d]+1}" if W.own is None or W.own[i]<0 else f"strength of part {W.own[i]+1}",float(u[i]),1-best(Draft(loosened(every,s),b.z),sec)/base))
    keep=order[:max(tight,3)]; d=rebuild(begin(loosened(keep,np.ones(len(u)))),T,rng,2*sec,shake=60); f=Draft(W,d.z); return dict(R,kept=len(keep),price_of_few=d.price,breach_of_all=f.breach,design=b)
