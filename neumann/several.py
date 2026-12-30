"""One phenomenon seen under several conditions, with errors in what was measured. A condition is one more quantity that is held still, only that nobody said how large it is: so the table is read as in relation.py.
First a smooth look at all conditions together (one curve for all, one more for each); then the curves that are known are laid over it, with as few numbers changing from condition to condition as the rows ask for.
Rows that were hidden decide how much is said by the law and how much by the look, between what was seen and beyond it."""
from relation import *
from scipy.optimize import minimize,nnls
mat=lambda r:(1+5**.5*r+5/3*r*r)*np.exp(-5**.5*r)
class Shared:
    """the smooth look: a curve that all conditions share and a smaller one for each"""
    def __init__(s,x,y,c,seed=0,like=None,size=None):
        s.x,s.c=x,c; s.size=like.size if like is not None else bool(size); y=np.log(y) if s.size else y; s.m,s.s=(y.mean(),y.std()+1e-300) if like is None else (like.m,like.s); s.t=(y-s.m)/s.s; r=np.random.default_rng(seed); i=np.sort(r.choice(len(y),min(len(y),200),replace=False)); best=None
        if like is None:
            for lg in [False]+([True] if x.min()>=0 and x.max()>0 else []):
                s.lg,s.off=lg,.02*np.abs(x).max(); z=s.z(x); s.mu,s.sd=z.mean(),z.std()+1e-12; d,q,xx=s.parts(x[i],c[i],x[i],c[i])
                def nll(p):
                    e=np.exp(p); f5=5**.5; m1,m2=np.exp(-f5*d/e[1]),np.exp(-f5*d/e[3]); r1,r2=d/e[1],d/e[3]; P=[e[0]*(1+f5*r1+5/3*r1*r1)*m1,e[0]*5/3*r1*r1*(1+f5*r1)*m1,q*e[2]*(1+f5*r2+5/3*r2*r2)*m2,q*e[2]*5/3*r2*r2*(1+f5*r2)*m2,q*e[4],q*e[5]*xx]; K=P[0]+P[2]+P[4]+P[5]; K[np.diag_indices(len(i))]+=e[6]+1e-8
                    try: L=np.linalg.cholesky(K)
                    except np.linalg.LinAlgError: return 1e9,np.zeros(7)
                    Ki=np.linalg.inv(L); Ki=Ki.T@Ki; al=Ki@s.t[i]; W=np.outer(al,al)-Ki; return .5*s.t[i]@al+np.log(np.diag(L)).sum()+.02*np.sum(p**2),np.r_[[-.5*np.sum(W*Q) for Q in P],-.5*np.trace(W)*e[6]]+.04*p
                for p0 in(np.log([1,1,.1,1,.1,.05,.02]),np.log([1,.5,.5,2,.3,.3,.1])):
                    o=minimize(nll,p0,jac=True,method="L-BFGS-B",bounds=[(-9,4)]*7,options=dict(maxiter=60))
                    if best is None or o.fun<best[0]: best=(o.fun,o.x,lg,s.mu,s.sd)
            s.nll,s.p,s.lg,s.mu,s.sd=best; s.nll=s.nll*len(y)/len(i)+len(y)*math.log(s.s)+(y.sum() if s.size else 0.) # comparable whichever way the answer is drawn
        else: s.p,s.lg,s.off,s.mu,s.sd=like.p,like.lg,like.off,like.mu,like.sd
        K=s.k(s.p,*s.parts(x,c,x,c)); K[np.diag_indices(len(x))]+=np.exp(s.p[6])+1e-8; s.L=cho_factor(K,lower=True); s.a=cho_solve(s.L,s.t); s.noise=float(np.exp(s.p[6]/2)*s.s)
    def z(s,x): return np.log(np.maximum(x,0)+s.off) if s.lg else x
    def parts(s,x,c,x2,c2): a,b=(s.z(x)-s.mu)/s.sd,(s.z(x2)-s.mu)/s.sd; return np.abs(a[:,None]-b[None]),(c[:,None]==c2[None]).astype(float),a[:,None]*b[None]
    def k(s,p,d,q,xx): e=np.exp(p); return e[0]*mat(d/e[1])+q*(e[2]*mat(d/e[3])+e[4]+e[5]*xx)
    def __call__(s,x,c,var=False):
        d,q,xx=s.parts(x,c,s.x,s.c); K=s.k(s.p,d,q,xx); m=K@s.a*s.s+s.m; m=np.exp(np.clip(m,-700,700)) if s.size else m
        if not var: return m
        e=np.exp(s.p); v=e[0]+e[2]+e[4]+e[5]*((s.z(x)-s.mu)/s.sd)**2-np.einsum("ij,ji->i",K,cho_solve(s.L,K.T)); return m,np.maximum(v,0)*s.s**2*(m**2 if s.size else 1.)
    def without(s): # what it would have said of every row, had that row been hidden
        Ki=cho_solve(s.L,np.eye(len(s.x))); m=(s.t-s.a/np.diag(Ki))*s.s+s.m; return np.exp(m) if s.size else m
class Law:
    """one formula in which some numbers belong to the condition. A condition with few rows borrows from the others: its numbers are drawn towards what they usually are, as strongly as the conditions are alike"""
    def __init__(s,e,vary,x,y,c,G,T=None,rounds=3,w=None): s.t=e.split(); s.vary,s.G=list(vary),G; s.w=np.ones(len(y)) if w is None else w; s.T=None if T is None else T.copy(); s.fit(x,y,c,rounds)
    form=property(lambda s:" ".join(f"x{1+s.vary.index(k)}" if k in s.vary else t for k,t in enumerate(s.t)))
    def at(s,x,c,T): return value(np.c_[x,T[c]] if s.vary else x[:,None],s.form)
    def __call__(s,x,c): return s.at(x,c,s.T)
    def fit(s,x,y,c,rounds):
        n=len(y); G,V=s.G,len(s.vary); w=s.w; s.crit=np.inf; vy=np.var(y)+1e-300
        if V and s.T is None:
            ids=[c==g for g in range(G)]; T,_=numbers(" ".join(s.t),s.vary,[x[i][:,None] for i in ids],[y[i] for i in ids],ws=[w[i] for i in ids]); ok=np.isfinite(T).all(1); m=np.median(T[ok],0) if ok.sum()>=2 else np.array([float(s.t[k]) for k in s.vary]); q=np.median(np.abs(T[ok]-m),0)*1.5+1e-3*np.abs(m)+1e-12 if ok.sum()>=2 else .3*np.abs(m)+1e-9; s.T=np.where(np.isfinite(T),np.clip(T,m-4*q,m+4*q),m)
        for r in range(rounds if V else 1):
            f,g=fit(np.c_[x,s.T[c]] if V else x[:,None],y,s.form,60,w); g=g.split() # what all share
            if len(g)==len(s.t): s.t=[a if k not in s.vary else b for k,(a,b) in enumerate(zip(g,s.t))]
            p=s(x,c)
            if not np.all(np.isfinite(p)): return
            s2=np.sum(w*(y-p)**2)/n+1e-12*vy
            if not V: s.crit=n*math.log(s2)+n+math.log(n)*(len(where(s.t))+1); s.s2=s2; return
            mu=np.median(s.T,0); t2=np.mean((s.T-mu)**2,0)+1e-10*mu**2+1e-300; best=None
            for it in range(12): # what belongs to each
                p=s(x,c); J=[]
                for j in range(V): h=1e-5*(np.abs(s.T[:,j])+np.sqrt(t2[j])+1e-12); Q=s.T.copy(); Q[:,j]+=h; J.append((s.at(x,c,Q)-p)/h[c])
                J=np.nan_to_num(np.stack(J,1),posinf=0,neginf=0); A=np.zeros((G,V,V)); B=np.zeros((G,V)); np.add.at(A,c,J[:,:,None]*J[:,None,:]*(w/s2)[:,None,None]); np.add.at(B,c,J*((y-p)*w/s2)[:,None]); A+=np.diag(1/t2)[None]; B+=(mu-s.T)/t2; Ai=np.linalg.pinv(A,hermitian=True); d=np.einsum("gij,gj->gi",Ai,B); cost=lambda T:np.sum(w*(y-s.at(x,c,T))**2)/s2+np.sum((T-mu)**2/t2); c0=cost(s.T); k=1.
                while k>.05 and not cost(s.T+k*d)<=c0+1e-9: k/=2
                if k>.05: s.T=s.T+k*d
                r2=np.sum(w*(y-s(x,c))**2); s2=max(r2/max(n-np.sum(1-np.einsum("gii->gi",Ai)/t2)-len(where(s.t))+V,.3*n),1e-12*vy); mu=s.T.mean(0); t2=np.mean((s.T-mu)**2+np.einsum("gii->gi",Ai),0)+1e-12*mu**2+1e-300
                if k<=.05 or np.max(np.abs(k*d)/(np.sqrt(t2)+1e-300))<1e-2: break
        s.mu,s.s2=mu,s2; ld=np.linalg.slogdet(A)[1]; q=n*math.log(s2)+r2/s2+np.sum((s.T-mu)**2/t2)+np.sum(ld)+G*np.sum(np.log(t2))+math.log(n)*(len(where(s.t))-V+2*V+1); s.crit=q if np.isfinite(q) else np.inf
# ---------------------------------------------------------------- a sense for what lies beyond: learned from tables whose ends were hidden, kept with the knowledge
W0=np.array([0,.5,1,1,0,.5,2,0,0,.3,0.])
def marks(P,x,y,c,G,inn,k,v,b,look):
    """what marks an explanation when it is carried on beyond what was seen: how it did on hidden ends, how much it says will still happen, whether it turns, hurries, changes sign, and how much was spent on it"""
    g=np.array([g for g in range(G) if (c==g).sum()>1 and np.ptp(x[c==g])>0]); e=np.array([x[c==q].max() for q in g]); w=np.array([np.ptp(x[c==q]) for q in g]); sd=np.std(y); at=lambda k:P(e+k*w,g); up=np.sign(np.median(y))
    with np.errstate(all="ignore"): e0,e1,e2,b1=at(0),at(.25),at(.5),at(-.12); s0,s1,s2=(e0-b1)/.12,(e1-e0)/.25,(e2-e1)/.25; m=lambda a:float(np.nan_to_num(np.mean(a),nan=9.,posinf=9.,neginf=-9.)); h=np.log((np.abs(s1)+.02*sd)/(np.abs(s0)+.02*sd)); f=[1.,math.log(inn/np.var(y)+1e-6) if np.isfinite(inn) else 9.,m(np.log1p(np.minimum(np.abs(e1-e0)/sd,1e6))),m((s1*s0<0)|(s2*s0<0)),m(np.clip(h,-3,3)),m(np.clip(h,0,3)),m(e1*up<min(0,(y*up).min())),k/6,v/3,min(b,60)/30,float(look)]
    return np.clip(f,-14,14)
def sense(store): b=store.facts.get("beyond"); return W0 if not b else W0+np.linalg.solve(np.array(b["M"])+100*np.diag(np.maximum(np.diag(np.array(b["M"]))/max(b["n"],1),1e-6)),np.array(b["v"])-np.array(b["M"])@W0)
def practise(x,y,c,G,store,seed=0):
    """hide the ends of a table that is known in full, see which explanations foretold them, and remember what marked those"""
    h=np.zeros(len(y),bool)
    for g in range(G): i=np.flatnonzero(c==g); h[i[np.argsort(x[i])[-max(1,int(round(.2*len(i)))):]]]=len(i)>3
    if h.sum()<4 or (~h).sum()<12: return
    r=several(x[~h],y[~h],c[~h],G,store,seed=seed); Q=r["beyond"]; big=1e6*np.abs(y).max(); l=np.array([math.log(np.mean((np.clip(np.nan_to_num(P(x[h],c[h]),nan=big),-big,big)-y[h])**2)/(np.var(y[h])+1e-300)+1e-6) for P,_ in Q]); l=np.clip(l-l.min(),0,5); F=np.stack([f for _,f in Q]); F=F-F.mean(0); l=l-l.mean(); b=store.facts.setdefault("beyond",dict(M=np.zeros((11,11)).tolist(),v=[0.]*11,n=0)); b["M"]=(np.array(b["M"])+F.T@F).tolist(); b["v"]=(np.array(b["v"])+F.T@l).tolist(); b["n"]+=len(l); return r["cpu"]
def several(x,y,c,G,store,sec=8.,seed=0,log=None,names=("x","condition")):
    """-> dict(predict(x,c), text, differ, laws, trust: how much is said by laws and by the look inside and beyond, look, cpu)"""
    t0=time.process_time(); log=log or (lambda s:None); n=len(y); x,y=np.asarray(x,float),np.asarray(y,float); S=Shared(x,y,c,seed); Z=Shared(x,y,c,seed,size=True) if y.min()>0 and y.max()/y.min()>5 else None; S=Z if Z is not None and Z.nll<S.nll-3 else S; wt=1/S.without()**2 if S.size else None; wt=None if wt is None else wt/wt.mean(); cut=lambda w,a:None if w is None else w[a]; log(f"  looked: scatter {S.noise/(1 if S.size else np.std(y)):.2f} of the {'value' if S.size else 'spread'}   ({time.process_time()-t0:.1f} s)"); ids=[np.flatnonzero(c==g) for g in range(G)]; big=sorted((g for g in range(G) if len(ids[g])>1),key=lambda g:-len(ids[g])*np.ptp(x[ids[g]])); F={}
    for g in big[:3]+[-1]: # which known curves lie on what was seen?
        z=x[ids[g]] if g>=0 else x; lo,hi=(z[z>0].min() if z.min()>=0 and (z>0).sum()>2 else z.min()),z.max(); q=np.linspace(lo,hi,60) if lo<=0 or hi<4*lo else np.geomspace(lo,hi,60); m,v=S(q,np.full(60,g),True); sp=np.var(m)+1e-300; tol=float(np.clip(6*np.mean(v)/sp+.3*(S.noise*(np.median(np.abs(m)) if S.size else 1.))**2/sp/60**.5,1e-4,.03))
        for v_,e,k in store.recognise(q,m,tol,top=14): F.setdefault(" ".join("#" if num.match(t) else t for t in e.split()),(v_,e,k))
    laws=[]; bx=np.sort(x)[np.linspace(0,n-1,min(n,80)).astype(int)][:,None]
    for sk,(v_,e,k) in sorted(F.items(),key=lambda z:len(z[0]))[:16]:
        if time.process_time()-t0>.6*sec: break
        fr=apart(e,bx); L=Law(e,[],x,y,c,G,w=wt)
        while len(L.vary)<min(3,len(fr)): # let one more number belong to the condition, while the rows ask for it
            M=min((Law(" ".join(L.t) if np.isfinite(L.crit) else e,sorted(L.vary+[j]),x,y,c,G,rounds=1,w=wt) for j in fr if j not in L.vary),key=lambda z:z.crit)
            if not M.crit<L.crit-2: break
            L=M
        if np.isfinite(L.crit):
            if L.vary: L=Law(" ".join(L.t),L.vary,x,y,c,G,T=L.T,w=wt)
            if np.isfinite(L.crit): L.b,L.k=L.crit,k; laws.append(L)
    laws.sort(key=lambda L:L.b); end=np.zeros(n,bool)
    for i in ids: end[i[np.argsort(x[i])[-max(1,int(round(.2*len(i)))):]]]=len(i)>3
    a=~end
    for L in laws: q=Law(" ".join(L.t),L.vary,x[a],y[a],c[a],G,T=L.T,rounds=2,w=cut(wt,a)); L.E=q(x[end],c[end]); m=float(np.mean((L.E-y[end])**2)) if end.any() else 0.; L.out=m if np.isfinite(m) else np.inf
    every=laws; near=[L for L in laws if L.b<laws[0].b+12]; laws=laws[:4]+[L for L in sorted(near,key=lambda L:L.out)[:4] if L not in laws[:4]]
    if laws: log(f"  {len(F)} known curves tried; plainest that fits: {say(laws[0].form,[names[0]]+[chr(97+j)+'_i' for j in range(3)])[:90]}")
    # hidden rows: each law without a quarter of the rows; each condition without its end
    r=np.random.default_rng(seed); fold=np.empty(n,int)
    for i in ids: fold[r.permutation(i)]=np.arange(len(i))%4
    P=[np.empty(n) for _ in laws]
    for f in range(4):
        a=fold!=f
        for L,p in zip(laws,P): q=Law(" ".join(L.t),L.vary,x[a],y[a],c[a],G,T=L.T,rounds=1,w=cut(wt,a)); p[~a]=q(x[~a],c[~a])
    a=~end
    def share(cols,t): # how much to give to each: what would have foretold the hidden rows best, with a pull towards equal shares
        A=np.stack(cols,1); ok=np.isfinite(A).all(0)&((A-t[:,None])**2).mean(0).__lt__(4*np.var(t)+1e-300); w=np.zeros(A.shape[1])
        if not ok.any(): w[0]=1; return w
        A=A[:,ok]; m=((A-t[:,None])**2).mean(0); u=1/(m+1e-300); u/=u.sum(); k=math.sqrt(len(t)*.05*m.min()); z,_=nnls(np.r_[A-t[:,None],k*np.eye(A.shape[1]),1e3*np.sqrt(m.mean()+1e-300)*np.ones((1,A.shape[1]))],np.r_[np.zeros(len(t)),k*u,1e3*np.sqrt(m.mean()+1e-300)]); w[ok]=z/z.sum() if z.sum()>0 else u; return w
    loo=S.without(); win=share([loo]+P,y); T=Shared(x[a],y[a],c[a],like=S); g_=float(np.mean((T(x[end],c[end])-y[end])**2)) if end.any() else 1.
    B=[(S,marks(S,x,y,c,G,g_,0,0,0,True))]+[(L,marks(L,x,y,c,G,L.out,len(where(L.t)),len(L.vary),L.b-every[0].b,False)) for L in every]; z=np.stack([f for _,f in B])@sense(store); wout=np.exp(-2*(z-z.min())); wout[wout<.02*wout.max()]=0; wout/=wout.sum(); ends=np.array([[x[i].min(),x[i].max()] if len(i) else [np.inf,-np.inf] for i in ids]); every_=[P_ for P_,_ in B]
    def predict(xt,ct):
        xt,ct=np.asarray(xt,float),np.asarray(ct); o=np.zeros(len(xt)); wd=ends[ct,1]-ends[ct,0]; wd=np.where(np.isfinite(wd)&(wd>0),wd,1e-300); far=np.clip(np.maximum(xt-ends[ct,1],ends[ct,0]-xt)/(.15*wd),0,1); q=far>0; safe=lambda v,i:(lambda g:np.where(np.isfinite(v)&(np.abs(v-np.median(y))<4*np.ptp(y)),v,g))(S(xt[i],ct[i])); mix=lambda Ps,w,i:sum(v*(safe(P_(xt[i],ct[i]),i)) for P_,v in zip(Ps,w) if v>0) # what is far from anything ever seen is not believed
        if (far<1).any(): o[far<1]=((1-far)*1.)[far<1]*mix([S]+laws,win,far<1)
        if q.any(): o[q]+=far[q]*mix(every_,wout,q) # a little beyond is still almost inside
        return o
    e_in=loo*win[0]+sum(w*p for w,p in zip(win[1:],P)) if laws else loo
    return dict(predict=predict,laws=laws,beyond=B,trust=dict(inside=win.round(2).tolist(),beyond=wout.round(2).tolist()),look=S,text=say(laws[0].form,[names[0]]+[f"{'abc'[j]}ᵢ" for j in range(3)]) if laws else None,differ=len(laws[0].vary) if laws else None,hidden=nmse(e_in,y),cpu=time.process_time()-t0)
