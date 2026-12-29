"""One phenomenon, many conditions.
network   learns all conditions at once, each told apart by a few learned numbers -> how many numbers differ, how good any law could be (codes.py)
exact     grows laws in which every number is common or differs per condition (many.cpp), from several different parts of the rows
settle    what a number is in one condition is held up by what it is in the others, as strongly as the data themselves say
survive   every form is fitted again without parts of the rows; only what keeps predicting them stays, and the plainest of those is said
vary      each number is tried the other way round (common <-> differing), each part is tried away
explain   what differs is said by what is known about the conditions, if that predicts conditions left out"""
from shared import *
class Law:
    """e over x/sx -> y/sy; mu, pr: what a new condition is expected to be; s2: squared error of a row"""
    def __init__(self,**k): self.__dict__.update(k)
def frame(X,y): sx=np.sqrt((X**2).mean(0))+1e-300; sy=float(np.sqrt((y**2).mean())+1e-300); return sx,sy
def settle(x,y,c,G,e,its=40,w=None,rounds=2,cov=False):
    """fit; then the spread of each differing number between conditions says how much a single condition is trusted"""
    f,e=fit(x,y,c,G,e,its,w); V=varying(e); k=len(V); n=len(y)
    if not k or f>1e29: s2=f*n/max(1,n-len([t for t in e.split() if isn(t)])); return e,None,None,s2
    mu=pr=None
    for r in range(rounds):
        P=len([t for t in e.split() if isn(t)])-k+(k*G if r==0 else k*min(G,.6*G)); s2=f*n/max(1.,n-P,.25*n); mu=np.median(V,1); d=np.abs(V-mu[:,None]); tau=np.minimum(V.std(1),1.4826*np.median(d,1)*(1 if G>5 else 2)+1e-9)+1e-6*np.abs(mu)+1e-9
        V=np.clip(V,(mu-6*tau)[:,None],(mu+6*tau)[:,None]); mu=V.mean(1); tau=np.maximum(np.sqrt((V-mu[:,None])**2).mean(1),V.std(1)); tau=np.maximum(tau,1e-6*np.abs(mu)+1e-9); pr=np.clip(s2/tau**2,1e-12,1e12); g,e2=fit(x,y,c,G,with_(e,V),its,w,mu,pr)
        if g>1e29: break
        e=e2; V=varying(e); f=float(np.mean(((value(x,c,G,e)-y)*(1 if w is None else w))**2))
    return e,mu,pr,s2
def newcond(e,mu,pr,s2,x,y,c,G,its=60):
    """the law in conditions never met: only what differs is settled anew, from a few rows"""
    if mu is None: return e
    M=[];Q=[];o=[];k=0
    for t in e.split():
        if t[0]=="{": M.append(mu[k]); Q.append(pr[k]); o.append(f"?{mu[k]:.9g}"); k+=1
        elif isn(t): M.append(float(t)); Q.append(1e9); o.append(f"?{float(t):.12g}")
        else: o.append(t)
    return fit(x,y,c,G," ".join(o),its,None,np.array(M),np.array(Q))[1]
def folds(X,c,G,rng,k=5):
    """rows hidden inside every condition; then the last ones of each, a few and many: what is essential shows before the end is seen"""
    n=len(c); q=np.zeros(n,int); e=np.zeros(n,bool); e2=np.zeros(n,bool)
    for g in range(G):
        i=np.flatnonzero(c==g); q[rng.permutation(i)]=(np.arange(len(i))+rng.integers(k))%k; m=max(1,int(round(.12*len(i))))
        if len(i)>3: z=np.argsort(X[i,0]); e[i[z[-m:]]]=True; e2[i[z[-int(round(.35*len(i))):]]]=len(i)>5
    return [h for h in [q==a for a in range(k)]+[e]+([e2] if e2.any() else []) if h.any() and not h.all()]
def levels(X,c,rng):
    """if all conditions were looked at in the same few places, a row that is hidden is still seen next door in another condition. so places are hidden too, in all conditions at once"""
    x=X[:,0]; r=np.round((x-x.min())/(np.ptp(x)+1e-300)*200) if not(x.min()>=0 and np.ptp(x)>0 and np.median(x)<.15*x.max()) else np.round(np.log(x+1e-3*x.max())*40); u=np.unique(r)
    if len(u)>.5*len(x) or len(u)<5: return []
    q=np.searchsorted(u,r); o=[]
    for k in range(3 if len(u)>=6 else 2):
        h=np.isin(q,np.arange(1+k,len(u)-1,3)); 
        if h.any() and all(np.sum((c==g)&~h)>=2 for g in np.unique(c)): o.append(h)
    return o
class Judge:
    def __init__(s,x,y,c,G,rng,k=5,w=None):
        s.x,s.y,s.c,s.G,s.w=x,y,c,G,w; F=folds(x,c,G,rng,k); L=levels(x,c,rng); s.F=F[:k]+L+F[k:]; s.k5=min(k,len(F)); s.nin=s.k5+len(L); s.nr=sum(int(h.sum()) for h in s.F[:s.nin]); s.memo={}; s.fits={}; s.miss={}; s.n=0; s.best=1e9; s.cap=float(np.var(y)) if w is None else float(np.mean((w*(y-np.average(y,weights=w**2)))**2))
    def __call__(s,e,its=30):
        """-> squared error of every hidden row (each row hidden once, the last rows of each condition once more)"""
        k=shape(e)
        if k in s.memo: return s.memo[k]
        o=[]; s.fits[k]=[]; s.miss[k]=[]
        for j,h in enumerate(s.F):
            a=~h; g=settle(s.x[a],s.y[a],s.c[a],s.G,e,its,None if s.w is None else s.w[a])[0]; r=(value(s.x[h],s.c[h],s.G,g)-s.y[h])*(1 if s.w is None else s.w[h]); r=np.where(np.isfinite(r),r,1e2); s.fits[k].append(g); s.miss[k].append(r); o.append(np.minimum(r*r,s.cap*4))
            if j==1 and s.memo and np.concatenate(o).mean()>20*s.best+1e-9: o+=[np.full(int(h.sum()),s.cap*4) for h in s.F[2:]]; break # hopeless
        s.n+=1; s.memo[k]=o=np.concatenate(o); s.best=min(s.best,o.mean()); return o
def invents(e,x,c,G,R):
    """does the law say something happens where nobody looked? more ups and downs between neighbouring observations than the observations themselves show, or a run-away just past them"""
    gs=np.unique(c); gs=gs[np.linspace(0,len(gs)-1,min(6,len(gs))).astype(int)]; n=0; U=np.unique(x[:,0]); t=np.linspace(0,1,7)[:-1]
    for g in gs: # each condition within its own range
        z=x[c==g,0]; u=U[(U>=z.min())&(U<=z.max())]; u=u[np.unique(np.linspace(0,len(u)-1,min(40,len(u))).astype(int))]
        if len(u)<2: continue
        X=np.zeros((6*(len(u)-1)+2,x.shape[1])); X[:,0]=np.r_[(u[:-1,None]+np.diff(u)[:,None]*t).ravel(),u[-1],u[-1]+.3*(u[-1]-u[0])]; X[:,1:]=np.median(x[c==g,1:],0); y=value(X,np.full(len(X),g),G,e)
        if not np.all(np.isfinite(y)): n+=1; continue
        a=np.abs(np.diff(y[:-1])).sum(); b=np.abs(np.diff(y[:-1][::6])).sum(); n+=a-b>.25*R[g] or abs(y[-1]-y[-2])>6*R[g]
    return n>.4*len(gs)
def bare_(e,G): return " ".join("?%.9g"%np.mean([float(z) for z in t[1:-1].split(",")]) if t[0]=="{" else t for t in e.split())
def plain(e): V=e.split(); return sum(2 if t in UN else 3 if t in("min","max") else 1 for t in V)+3*sum(t[0] in "{?" for t in V)
def near(e):
    """the same law said a little differently: a number common or not, a part away"""
    T=e.split(); C=[]
    for i,t in enumerate(T):
        if isn(t): C.append(" ".join(T[:i]+([f"{float(t):.9g}"] if False else [])+["?"+f"{float(t):.9g}" if t[0] not in "{?" else f"{np.mean([float(z) for z in t.strip('{}?').split(',')]):.9g}"]+T[i+1:]))
    def walk(t,put):
        if isinstance(t,str): return
        C.extend(post(put(c)) for c in t[1:])
        for i in range(1,len(t)): walk(t[i],lambda z,i=i:put(t[:i]+(z,)+t[i+1:]))
    walk(tree(e),lambda z:z); return [c for c in dict.fromkeys(C) if any(t[0]=="x" for t in c.split())]
def discover(d,sec=60.,seed=0,log=print,seeds=(),parts=(),use_net=True,ops=OPS,region=True,rounds=3,kmax=None,explain=True,known=None):
    """d: X, y, c, G (rows sorted by condition) -> Law"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); X,y,c,G=f_(d["X"]),f_(d["y"]),np.asarray(d["c"]),d["G"]; rng=np.random.default_rng(seed); sx,sy=frame(X,y); Z,T=X/sx,y/sy; vv=float(np.var(T)); all_=(Z,T,c)
    if len(T)>900: i=np.sort(rng.choice(len(T),900,replace=False)); Z,T,c=Z[i],T[i],c[i]
    J=Judge(Z,T,c,G,rng); k=None; floor=None; N=None
    if use_net and len(T)>=20:
        from codes import Codes,seen
        N=Codes(seen(Z),T,c,G,seed=seed,steps=2500,raw=Z); k=N.k; floor=N.floor; log(f"  network over all {G} conditions: hidden part {floor/vv:.4f} of the spread; conditions differ in {k} number(s)   ({sec-left():.0f} s)")
    km=kmax if kmax is not None else min(4,max(1,k+1) if k is not None else 3); km=km if G>1 else 0; pool={}; tried=0; S=list(seeds)
    def take(F):
        for z in sorted(F,key=lambda z:z["s"])[:14]+sorted(F,key=lambda z:z["v"])[:8]: pool.setdefault(shape(z["e"]),z["e"])
    val={}; enough=False; kshape={}
    if known is not None and known.F: # what other phenomena have taught comes first
        from knowledge import recall
        K_,n_=recall(known,Z,T,c,G,J,rng,sec*.2); kshape=known.said(); val={shape(e):e for e in K_}; tried+=n_; nr=sum(int(q.sum()) for q in J.F[:5]); rf=lambda e:float(J.memo[shape(e)][:nr].mean())
        if K_: b=min(K_,key=rf); enough=floor is not None and rf(b)<=1.1*floor+1e-14*vv; log(f"  known from elsewhere: {n_} forms tried, best hidden part {rf(b)/vv:.4f}"+(" - as much as can be said, no search" if enough else "")+f"   ({sec-left():.0f} s)"); S+=[bare_(e,G) for e in sorted(K_,key=rf)[:5]]
    if enough: rounds=0
    for r in range(rounds): # each time from other rows, so that what belongs to the rows and not to the thing does not come back
        h=J.F[r%min(5,len(J.F))]; a=~h; F,m=search(Z[a],T[a],c[a],Z[h],T[h],c[h],G,left()*.5/(rounds-r) if r else left()*.2,ops=ops,seeds=S,parts=parts,kmax=km,region=region,noise=floor or 0.,seed=seed*31+r); tried+=m; take(F)
        g=sorted(F,key=lambda z:z["v"])[:3]; S=list(seeds)+[regroup(z["e"],G) for z in g]
    es=list(pool.values())
    for e in es:
        if left()<.12*sec: break
        J(e)
    if not J.memo: J(es[0])
    for e in es:
        if shape(e) in J.memo: val[shape(e)]=e
    said_=lambda k,e:min(plain(e),kshape.get(k,1e9)+3*len([1 for t in k.split() if t=='?'])) # a form already known is quick to say
    nr=sum(int(q.sum()) for q in J.F[:5])
    def even(D):
        """inside and beyond the range weigh the same, each in units of the best that any form reached there"""
        u=1e-14*vv+.02*(floor or 0); p,q=[min(J.memo[s][z].mean() for s in D)+u for z in (slice(0,nr),slice(nr,None))]; w=len(J.memo[next(iter(D))]); return {s:np.r_[J.memo[s][:nr]/p*(.5*w/nr),J.memo[s][nr:]/q*(.5*w/max(1,w-nr))] for s in D}
    def pick(D):
        """the plainest that is not clearly worse, row by row"""
        R=even(D); m={s:R[s].mean() for s in D}; b=min(m,key=m.get); o=[]; tol=1.15+2.5/math.sqrt(len(T)) # few rows: the best of very many is best partly by luck
        for s in D:
            z=R[s]-R[b]; se=z.std()/math.sqrt(len(z)); s_=max(0.,z.mean())
            if s_<=1e-3*m[b] or (s_<=se and m[s]<=tol*m[b]): o.append(s)
        return min(o,key=lambda s:1.5*said_(s,D[s])+.5*len(T)*math.log(m[s])),b
    s,b=pick(val); log(f"  exact side: {tried} laws tried, {len(J.memo)} forms put to the test; best hidden part {J.memo[b][:nr].mean()/vv:.4f}, beyond the range {J.memo[b][nr:].mean()/vv:.3f}   ({sec-left():.0f} s)")
    for it in range(6):
        if left()<.12*sec: break
        n0=len(val)
        for t in {s,b}:
            for e in near(val[t]):
                if left()<.1*sec: break
                if shape(e) not in val and sum(q[0] in "{?" for q in e.split())<=max(km,1) : J(e); val[shape(e)]=e
        s2,b=pick(val)
        if s2==s and len(val)==n0: break
        if s2==s and it>1: break
        s=s2
    e=val[s]; x_,t_,c_=all_ if len(all_[1])<4000 else (Z,T,c); e,mu,pr,s2=settle(x_,t_,c_,G,e,120); m0=J.memo[s]
    # what else would do: forms that predict the hidden parts as well. where they part ways, the law is not known
    alt=[]
    R=even(val); r0=R[s]
    for t in sorted(val,key=lambda t:R[t].mean()):
        z=R[t]-r0
        if t!=s and (z.mean()<=1.5*z.std()/math.sqrt(len(z)) and R[t].mean()<=1.5*r0.mean()+1e-9) and len(alt)<8: alt.append((settle(Z,T,c,G,val[t],40),float(z.mean())))
    cut=np.cumsum([h.sum() for h in J.F])[:-1]; per=lambda t:np.array([z.mean() for z in np.split(J.memo[t],cut)]); wins=np.array([per(t) for t in val]); mine=per(s);  law=Law(e=e,mu=mu,pr=pr,s2=s2,sx=sx,sy=sy,G=G,names=list(d["x"]),yn=d["yn"],hidden=float(m0[:nr].mean()/vv),beyond=float(m0[nr:].mean()/vv) if len(m0)>nr else None,parts=(mine/vv).tolist(),floor=None if floor is None else floor/vv,codes=k,alt=alt,holds=float(np.mean(mine<=1.5*wins.min(0)+1e-12)),range=[(float(a),float(b)) for a,b in zip(X.min(0),X.max(0))],cpu=0.,net=N,forms=len(val),pool=val,tried=tried,searched=not enough,known=kshape.get(s) is not None,top=[(t,val[t],float(J.memo[t].mean()/vv)) for t in sorted(val,key=lambda t:R[t].mean())[:12]])
    law.text=say(e,law.names,sx); law.k=len(varying(e)); law.explained=None
    if explain and d.get("U") is not None and law.k: explain_(law,d,all_,log,max(4.,left()*.9),seed)
    law.cpu=time.process_time()-t0; return law
def mixed(law,X,c):
    """not one law but the middle of all that did as well: steadier where the data do not decide"""
    Z=f_(X)/law.sx; return np.nanmedian(np.array([value(Z,c,law.G,e)*law.sy for e in [law.e]+[a[0][0] for a in law.alt]]),0)
def predict(law,X,c,band=False):
    """band: how far forms that did equally well part from each other, and the size of the noise"""
    Z=f_(X)/law.sx; y=value(Z,c,law.G,law.e)*law.sy
    if not band: return y
    A=np.array([y]+[value(Z,c,law.G,a[0][0])*law.sy for a in law.alt]); return y,np.sqrt(np.nanvar(np.clip(A,-1e6,1e6),0)+law.s2*law.sy**2)
def meet(law,X,y,c,G): # conditions never met, a few rows of each
    return newcond(law.e,law.mu,law.pr,law.s2,f_(X)/law.sx,f_(y)/law.sy,np.asarray(c),G)
def explain_(law,d,A,log,sec,seed):
    """each differing number as a law of what is known about the conditions; judged by conditions left out, then all numbers are fitted again together on the rows"""
    U=f_(d["U"]); G=law.G; V=varying(law.e); su=np.sqrt((U**2).mean(0))+1e-300; u=U/su; z0=np.zeros(G,int); out=[]; one=np.zeros(G,int)
    forms=["x0 1 * 0 +"]; m=u.shape[1]; lin=" ".join(f"x{j} 1 * {'+' if j else ''}" for j in range(m))+" 0 +"; pw=" ".join(f"x{j} 1 ^ {'*' if j else ''}" for j in range(m))+" 1 *"; F0=["1",lin,pw,pw+" 0 +",lin+" exp",lin+" exp 1 * 0 +",lin+" 0 max"]+[f"x{j} 1 * 0 +" for j in range(m)]+[f"x{j} 1 ^ 1 *" for j in range(m)]+[f"x{j} 1 * 1 + tanh 1 * 0 +" for j in range(m)]+[f"x{j} sq 1 * x{j} 1 * + 0 +" for j in range(m)]
    for v in V:
        sv=np.sqrt((v**2).mean())+1e-300; t=v/sv; R=[]; T=[(z,1.) for z in F0]
        if G>=12: F,_=search(u,t,one,u,t,one,1,max(1.,sec*.15),seed=seed,maxl=14); T+=[(z["e"],1.) for z in F]
        for f0,_ in T:
            P=sum(isn(q) for q in f0.split())
            if P>=G-1: continue
            r=[]
            for g in range(G): a=np.arange(G)!=g; h=fit(u[a],t[a],one[a],1,f0,60)[1]; r.append(float(value(u[~a],one[~a],1,h)[0]-t[g]))
            r=np.minimum(np.nan_to_num(np.abs(r),nan=9.),9.); R.append((float(np.mean(r**2)),plain(f0),f0))
        b=min(R)[0]; ok=[r for r in R if r[0]<=1.25*b+1e-6]; w=min(ok,key=lambda r:r[1]) if not getattr(law,'closest',False) else min(R); out.append((fit(u,t,one,1,w[2],200)[1],sv,w[0]/(np.var(t)+1e-300)))
    n=A[0].shape[1]; k=iter(out); T=[]
    for t in law.e.split():
        if t[0]=="{": h,sv,_=next(k); T+=[f"x{int(a[1:])+n}" if a[0]=="x" else a for a in h.split()]+[f"{sv:.9g}","*"]
        else: T.append(t)
    Z=np.concatenate([A[0],u[A[2]]],1); e=" ".join(T); f,e=fit(Z,A[1],np.zeros(len(Z),int),1,e,200,A[3] if len(A)>3 else None); law.explained=dict(e=e,su=su,err=[o[2] for o in out],fit=f/float(np.var(A[1])),text=say(e,law.names+d["desc"],np.concatenate([law.sx,su])))
def foretell(law,X,U): # conditions never met at all, only described
    Z=np.concatenate([f_(X)/law.sx,f_(U)/law.explained["su"]],1); return value(Z,np.zeros(len(Z),int),1,law.explained["e"])*law.sy
