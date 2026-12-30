"""From the whole to its parts. Only the whole is seen: some potentials, in some states, with noise. Nobody measured a single part.
A network stands in for the unknown law of the parts, and for the unknown coordinate in which the whole is conservative (the potential may be a square, a fourth power ...); it is taught through the whole.
The exact side reads what the network came to, puts it back into the whole as a formula, and the network goes on with what is left over."""
import sys,os,time,json,itertools,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H]
from whole import *; from relation import understand,remember,where,value,say,Store,matches,num
class Net:
    """log resistance law: a weighted sum of logs (first guess of anybody) and a few bends"""
    def __init__(s,d,h=6): s.d,s.h=d,h; s.n=1+d+h*(d+2)
    def start(s,rng): return np.r_[0.,1.,np.zeros(s.d-1),rng.normal(size=s.h*(s.d+1))*.5,np.zeros(s.h)]
    def __call__(s,X,th,jac=False):
        d,h=s.d,s.h; W=th[1+d:1+d+h*(d+1)].reshape(h,d+1); a=th[1+d+h*(d+1):]; z=X@W[:,:d].T+W[:,d]; t=np.tanh(z); y=th[0]+X@th[1:1+d]+t@a; dt=(1-t**2)*a; g=th[1]+dt@W[:,0]
        if not jac: return y,g
        return y,g,np.concatenate([np.ones(X.shape[:-1]+(1,)),X,(dt[...,:,None]*np.concatenate([X,np.ones(X.shape[:-1]+(1,))],-1)[...,None,:]).reshape(X.shape[:-1]+(-1,)),t],-1)
    def prior(s): return np.r_[1e-6,np.full(s.d,1e-6),np.full(s.h*(s.d+1),1e-3),np.full(s.h,.03)]
class Tied:
    """the same network, told what a part is in itself: a whole. row: twice as much of it is two parts in a row (the stretch adds up). side: twice as much is two parts side by side (each carries half)"""
    def __init__(s,d,row=(),side=(),h=6): s.d,s.row,s.side=d,list(row),list(side); s.keep=[0]+[j for j in range(1,d) if j not in s.row+s.side]; s.net=Net(len(s.keep),h); s.n=s.net.n
    def less(s,X): Z=X[...,s.keep].copy(); Z[...,0]-=X[...,s.side].sum(-1); return Z,X[...,s.row].sum(-1)
    def __call__(s,X,th,jac=False): Z,y=s.less(X); o=s.net(Z,th,jac); return (o[0]+y,)+tuple(o[1:])
    def prior(s): return s.net.prior()
    def start(s,law,th): # from what the freer network has learned
        k=[0]+[j for j in range(1,s.d) if j in s.keep]; at=[law.keep.index(j) for j in k] if isinstance(law,Tied) else k; m,h=(law.net.d if isinstance(law,Tied) else law.d),s.net.h; W=th[1+m:1+m+h*(m+1)].reshape(h,m+1); return np.r_[th[0],th[1+np.array(at)],W[:,at+[m]].ravel(),th[1+m+h*(m+1):]]
class Form:
    """a formula in the logs or in the plain quantities, with free constants. open: which of them may move now"""
    open=None
    def __init__(s,f,th0,text): s.f,s.th0,s.text,s.n=f,np.array(th0,float),text,len(th0)
    def __call__(s,X,th,jac=False):
        y=s.f(X,th); g=(s.f(X+np.eye(X.shape[-1])[0]*1e-5,th)-s.f(X-np.eye(X.shape[-1])[0]*1e-5,th))/2e-5
        if not jac: return y,g
        J=np.zeros(y.shape+(s.n,)); h=np.maximum(np.abs(th)*1e-5,1e-7)
        for i in range(s.n) if s.open is None else np.flatnonzero(s.open): e=np.eye(s.n)[i]*h[i]; J[...,i]=(s.f(X,th+e)-s.f(X,th-e))/(2*h[i])
        return y,g,J
    def prior(s): return np.full(s.n,1e-9)
def straight(p): f=Form(lambda x,t:t[0]+x@t[1:],np.r_[0.,p],"power"); f.scales=np.arange(1+len(p))<1; return f
class Said(Form):
    """a law of parts said as a formula, wherever it was learned: from a table, or inside another whole. Free: how large the answer is, the units of what does not serve as a unit itself, and by what factor each number of the formula is off (in this order)"""
    def __init__(s,e,free,size,order=None,fixed=()):
        t=e.split(); s.K=[k for k in where(t) if k not in fixed and float(t[k])!=0]; s.fixed=tuple(fixed); s.v=np.array([float(t[k]) for k in s.K]); u=t[:]; m=1+len(free); size=np.asarray(size,float); order=list(range(len(size))) if order is None else list(order); s.e,s.free,s.size,s.order=e,free,size,order; d=len(size)
        for i,k in enumerate(s.K): u[k]=f"x{d+i}"
        u=" ".join(u); s.scales=np.arange(m+len(s.K))<m
        def f(X,th):
            q=X[...,order].reshape(-1,d).copy()
            for j,v in zip(free,th[1:m]): q[:,j]+=v
            y=value(np.c_[np.exp(np.clip(q,-60,60))*size,np.tile(s.numbers(th),(len(q),1))],u); return (th[0]+np.log(np.abs(np.nan_to_num(y,nan=1e30,posinf=1e30,neginf=1e30))+1e-300)).reshape(X.shape[:-1])
        super().__init__(f,np.zeros(m+len(s.K)),"said")
    def numbers(s,th): return s.v*np.exp(np.clip(th[1+len(s.free):],-5,5))
    def tokens(s,th): t=s.e.split(); [t.__setitem__(k,repr(float(v))) for k,v in zip(s.K,s.numbers(th))]; return t
    def formula(s,th,ref):
        """in the plain quantities of a whole whose typical sizes are ref"""
        g=np.zeros(len(s.size)); g[list(s.free)]=th[1:1+len(s.free)]; o=[]
        for z in s.tokens(th): o+=[f"x{s.order[int(z[1:])]}",repr(float(s.size[int(z[1:])]*np.exp(g[int(z[1:])])/ref[s.order[int(z[1:])]])),"*"] if z[0]=="x" and z[1:].isdigit() else [z]
        o+=[repr(float(np.exp(th[0]))),"*"]; i=0
        while i+3<len(o): # numbers that follow each other are one number
            if num.match(o[i]) and num.match(o[i+2]) and o[i+1]==o[i+3]=="*": o[i:i+4]=[repr(float(o[i])*float(o[i+2])),"*"]
            else: i+=1
        return " ".join(o)
class Rise:
    """a coordinate that only rises: psi(p) between the lowest and the highest potential seen; what is not told apart by the whole (its zero and its unit) is fixed"""
    def __init__(s,lo,hi,knots=7): s.x=np.linspace(lo,hi,knots); s.n=knots-1; s.lo,s.hi=lo,hi
    def start(s): return np.zeros(s.n)
    def table(s,th): w=np.exp(th-th.mean()); return np.r_[0,np.cumsum(w)/w.sum()]*(s.hi-s.lo)+s.lo
    def __call__(s,p,th): 
        from scipy.interpolate import PchipInterpolator as I; return I(s.x,s.table(th),extrapolate=True)(p)
class Power:
    """psi = p^a, scaled to the same range"""
    def __init__(s,lo,hi): s.lo,s.hi,s.n=lo,hi,1
    def start(s): return np.array([1.])
    def __call__(s,p,th): a=th[0]; g=lambda q:np.sign(q)*np.abs(q)**a if abs(a)>1e-6 else np.log(q); return (g(p)-g(s.lo))/(g(s.hi)-g(s.lo))*(s.hi-s.lo)+s.lo
class Shifted:
    """psi = (p + c)^a: the scale of the instrument may start somewhere else"""
    def __init__(s,lo,hi): s.lo,s.hi,s.n=lo,hi,2
    def start(s): return np.array([1.,0.])
    def __call__(s,p,th): a,c=th[0],th[1]*(s.hi-s.lo); g=lambda q:np.maximum(q+c,1e-6)**a; return (g(p)-g(s.lo))/(g(s.hi)-g(s.lo))*(s.hi-s.lo)+s.lo
class Same:
    n=0
    def start(s): return np.zeros(0)
    def __call__(s,p,th): return p
class Seen:
    """what is known: the map (who is joined to whom, length and make of the parts), loads in every state, potentials held, and noisy potentials at some places"""
    far=None
    def __init__(s,w,X,held,at,y,noise,names,extra=None,coord=None): s.w,s.X,s.held,s.at,s.y,s.noise,s.names=w,np.asarray(X,float),held,np.asarray(at),y,noise,names; s.LX=np.log(s.X/np.exp(np.log(s.X).mean(0))); s.extra=[] if extra is None else list(extra); s.loose=[]; s.res=np.where(np.isfinite(w.r),1.,np.inf); s.res0=s.res.copy(); s.coord=coord or Same(); s.held=np.broadcast_to(np.asarray(held,float).reshape(-1,w.J*w.d),(len(y),w.J*w.d)) if np.size(held)!=len(y)*w.J*w.d else np.asarray(held,float).reshape(len(y),-1)
    def begin(s): return np.r_[s.coord.start(),np.zeros(len(s.extra)+len(s.loose))]
    def whole(s,law,th,tc,cases=None,f0=None,res=None,its=40):
        w=s.w; c=np.arange(len(w.load)) if cases is None else cases; held=s.held[c]; load=w.load[c]; LX=s.LX; nc=s.coord.n
        for q,P in zip(tc[nc:],s.extra): load=load+q*P[c].reshape(load.shape)
        def table(f,on=slice(None)):
            a=np.abs(f)+1e-9*s.f1; x=np.concatenate([np.log(a/s.f1)[...,None],np.broadcast_to(LX[on],f.shape+(LX.shape[1],))],-1); y,g=law(x,th); e=np.exp(np.clip(y,-60,40)); g=np.maximum(g,.05); return np.sign(f)*e*np.minimum(1,np.abs(f)/a),e*g/a
        w.curve=Curve(table=table); r=(s.res if res is None else res).copy()
        for q,g in zip(tc[nc+len(s.extra):],s.loose): r[g]=r[g]*np.exp(np.clip(q,-12,12))
        w.r=r; w.hold(s.coord(held,tc[:nc])); return w.solve(load=load,f0=f0,its=its,tol=1e-7)
    def third(s,law,th,tc,cases,S=None):
        """in units of the noise, how far off the best third of all readings is: one mistake of the map spoils many places, but not all, so this tells more of the law than the mean does"""
        S=s.whole(law,th,tc,cases) if S is None else S
        if S is None: return np.inf
        k=tc[:s.coord.n]; y=s.y[cases]; dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if s.coord.n else 1.; return float(np.quantile(np.abs((S.uf[:,np.searchsorted(s.w.free,s.at)]-s.coord(y,k))/sl)/s.noise,.3))
    def fit(s,law,th,tc,its=40,cases=None,at=None,log=None,free=None):
        """Levenberg-Marquardt through the whole: the answer of the whole to a small change of the law of its parts gives the slope"""
        w=s.w; c=np.arange(len(s.y)) if cases is None else np.asarray(cases); at=np.arange(len(s.at)) if at is None else np.asarray(at); A=w.Af; pos=np.searchsorted(w.free,s.at[at]); y=s.y[c][:,at]; nt,nc,nx=len(th),s.coord.n,len(s.extra)+len(s.loose); P=np.r_[law.prior(),np.full(nc,.01 if nc>1 else 1e-9),np.r_[np.full(len(s.extra),1e-9),np.full(len(s.loose),getattr(s,'pl',1e-3))]]; mu=1e-2; f0=None; th0=np.r_[np.zeros(nt),s.begin()]
        if isinstance(law,Form): law.open=free
        if free is not None: th0=np.where(np.r_[free,np.full(nc,bool(np.any(free))),np.ones(nx,bool)],th0,np.r_[th,tc]); P=np.where(np.r_[free,np.full(nc,bool(np.any(free))),np.ones(nx,bool)],P,1e12)
        def look(v,f0,jac=True):
            t,k=v[:nt],v[nt:nt+nc]; S=s.whole(law,t,v[nt:],c,f0=f0)
            if S is None or not np.all(np.isfinite(S.uf)): return None
            dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if nc else np.ones_like(y); e=((S.uf[:,pos]-s.coord(y,k))/sl/s.noise).ravel(); W=np.clip(np.abs(e)/3,1,None)**-.5 if s.far is None else (1+(e/s.far)**2)**-.5; o=[S,e*W] # far: what misses by much more than this counts no more than what misses by this
            if jac:
                a=np.abs(S.f)+1e-9*s.f1; x=np.concatenate([np.log(a/s.f1)[...,None],np.broadcast_to(s.LX,S.f.shape+(s.X.shape[1],))],-1); Y,_,J=law(x,t,True); D=(S.k*np.sign(S.f)*np.where(np.isfinite(S.r),S.r,0.)*np.exp(np.clip(Y,-60,40)))[...,None]*J; B=np.stack([ (S.Ki[l][pos]@A.T)@D[l] for l in range(len(c))]) ; Jt=(B/sl[...,None]).reshape(-1,nt)/s.noise
                if nc:
                    C=[]
                    for i in range(nc): # by looking twice: the coordinate moves the held joints and the reading of the instruments
                        h=np.zeros(nc); h[i]=1e-4; dv=(s.coord(s.held[c],k+h)-s.coord(s.held[c],k-h))/2e-4; dq=(np.where(w.fix.ravel(),dv.reshape(-1,w.J*w.d),0.)@w.A.T); du=np.stack([-(S.Ki[l][pos]@A.T)@(S.k[l]*np.broadcast_to(dq,(len(c),w.E))[l]) for l in range(len(c))]); dy=(s.coord(y,k+h)-s.coord(y,k-h))/2e-4; C.append(((du-dy)/sl).ravel()/s.noise)
                    Jt=np.c_[Jt,np.stack(C,1)]
                for E_ in s.extra: du=np.stack([-(E_[c[l]].ravel()[w.free]@S.Ki[l])[pos] for l in range(len(c))]); Jt=np.c_[Jt,(du/sl).ravel()/s.noise]
                for g_ in s.loose: g_=np.atleast_1d(g_); du=np.stack([(S.Ki[l][pos]@A[g_].T)@(S.k[l,g_]*np.where(S.k[l,g_]>0,(S.r[g_]*w.curve(S.f[l:l+1,g_],g_)[0][0]),0.)) for l in range(len(c))]); Jt=np.c_[Jt,(du/sl).ravel()/s.noise]
                o.append(Jt*W[:,None])
            return o
        v=np.r_[th,tc]; q=look(v,None)
        if q is None: return None
        cost=lambda q,v:float((q[1]**2).sum()+(P*(v-th0)**2)[1:].sum()*(1)); c0=cost(q,v)
        for it in range(its):
            S,e,J=q; G=J.T@J+np.diag(P); b=J.T@e+P*(v-th0)*np.r_[0,np.ones(len(v)-1)]; ok=False
            for _ in range(14):
                st=np.linalg.solve(G+mu*np.diag(np.diag(G)+1e-9),b); st=np.clip(st,-1.5,1.5); n=v-st; r=look(n,S.f,False)
                if r is not None and cost(r,n)<c0: ok=True; break
                mu*=4
            if not ok: break
            c1=cost(r,n); v=n; mu=max(mu/5,1e-9); q=look(v,r[0].f); fall=c0-c1; c0=c1
            if q is None: return None
            if fall<1e-4*c0: break
        s.last=q[0]; s.se=np.sqrt(np.maximum(np.diag(np.linalg.pinv(q[2].T@q[2]+np.diag(P))),0)); return v[:nt],v[nt:],float(np.sqrt(np.mean((q[1])**2)))
    def miss(s,law,th,tc,cases,at):
        S=s.whole(law,th,tc,cases)
        if S is None: return np.inf
        pos=np.searchsorted(s.w.free,s.at[at]); y=s.y[cases][:,at]; k=tc[:s.coord.n]; dp=1e-4*np.maximum(np.abs(y),1e-3); sl=np.maximum((s.coord(y+dp,k)-s.coord(y-dp,k))/(2*dp),1e-6) if s.coord.n else 1.; return float(np.sqrt(np.mean(((S.uf[:,pos]-s.coord(y,k))/sl)**2)))/s.noise
def study(s,seed=0,log=print,sec=4.,off=(),store=None):
    """off: numbers of the whole that may not be what the map says, tried only when no law of the parts meets the whole"""
    store=store or Store(); o=study_(s,seed,log,sec,store)
    if o is None: return None
    s.told=[]; first=s.first0=s.first
    for name,P in off:
        if o[0]<1.35: break
        keep=s.extra,s.coord; s.extra=s.extra+[P]; s.coord=s.coord0; n=study_(s,seed,log,sec,store); log(f"  with '{name}' left open: hidden {n[0]:.2f} instead of {o[0]:.2f}, {name} x {1+n[3][-1]:.3f} (+-{s.se[-1]:.3f})")
        if n[0]<.8*o[0]: o=n; first=s.first; s.told.append((name,1+float(n[3][-1])))
        else: s.extra,s.coord=keep
    s.first=first; return o
def study_(s,seed,log,sec,store):
    """network first, exact reading next, back into the whole, and again with what is left over"""
    s.coord0=getattr(s,'coord0',s.coord); rng=np.random.default_rng(seed); t0=time.process_time(); L=len(s.y); m=len(s.at); hc=np.sort(rng.choice(L,max(2,L//5),replace=False)); ha=np.sort(rng.choice(m,max(2,m//5),replace=False)); tr=np.setdiff1d(np.arange(L),hc); ta=np.setdiff1d(np.arange(m),ha); d=1+s.X.shape[1]; s.f1=float(np.abs(s.w.load).sum(-1).sum(-1).max()/np.sqrt(s.w.E)); R=[]
    judge=lambda law,th,tc:float(np.sqrt((s.miss(law,th,tc,hc,np.arange(m))**2+s.miss(law,th,tc,tr,ha)**2)/2)) # in units of the noise: 1 is as good as it gets
    span=float(np.ptp(s.y)) or 1.; law=Net(d); best=None
    simple=np.arange(law.n)<1+d; first=[]; few=tr[:4]; pos=np.searchsorted(s.w.free,s.at[ta]); tc0=s.begin(); lx=s.LX.mean(0) # many quick looks at straight laws: the size of the answer goes with the constant, so that needs no search
    for n in(1.,2.):
        for ex in itertools.product((-5.,-2.5,-1.,0.,1.),repeat=d-1):
            th=np.r_[-np.dot(ex,lx),n,ex,law.start(rng)[1+d:]]; S=s.whole(law,th,tc0,few)
            if S is None: continue
            h=s.coord(s.held[few],tc0[:s.coord.n]); hm=np.where(s.w.fix.ravel(),h,0).sum(1,keepdims=True)/s.w.fix.sum(); u=S.uf[:,pos]-hm; y=s.coord(s.y[few][:,ta],tc0[:s.coord.n])-hm; c=np.sum(u*y)/np.sum(u*u)
            if c<=0: continue
            th[0]+=np.log(c); first.append((float(np.mean(np.abs(c*u-y))),th))
    first.sort(key=lambda q:q[0]); log(f"  {len(first)} straight laws looked at, the best misses by {first[0][0]/s.noise:.0f} times the noise   ({time.process_time()-t0:.0f} s)")
    for k,(_,th) in enumerate(first[:5]): # then the straight part is fitted, then the bends are let loose
        r=s.fit(law,th,tc0,80,tr,ta,free=simple); r=r and s.fit(law,r[0],r[1],60,tr,ta) or r
        if r is None: continue
        g=judge(law,r[0],r[1]); log(f"  network inside the whole, start {k+1}: hidden states and places missed by {g:.2f} times the noise   ({time.process_time()-t0:.0f} s)")
        if best is None or g<best[0]: best=(g,)+r
        if g<1.3: break
        if s.ask is not None and g>2: # not even a free law meets the whole: perhaps it is the map, and then a law known from elsewhere is a firmer ground to doubt it from than one learned on a wrong map
            a,s.ask=s.ask,None
            if a(g): return None
    g0,th,tc,_=best; s.net=(law,th,tc,g0); s.netcoord=s.coord
    # ---- the coordinate read exactly
    co=s.coord
    if co.n>1:
        c2=Power(co.lo,co.hi); from scipy.optimize import least_squares; x=np.linspace(co.lo,co.hi,60); te=tc[co.n:]; a=least_squares(lambda a:c2(x,a)-co(x,tc[:co.n]),[1.5]).x; s.coord=c2; r=s.fit(law,th,np.r_[a,te],40,tr,ta); g1=judge(law,r[0],r[1]) if r else np.inf; log(f"  the coordinate: a power {r[1][0] if r else np.nan:.3f} of the potential, hidden {g1:.2f} (free curve {g0:.2f})")
        c3=Shifted(co.lo,co.hi); s.coord=c3; r3=s.fit(law,r[0] if r else th,np.r_[2.,.05,te],60,tr,ta); g3=judge(law,r3[0],r3[1]) if r3 else np.inf; log(f"  ... or a power {r3[1][0] if r3 else np.nan:.2f} counted from {-(r3[1][1]*(co.hi-co.lo)) if r3 else np.nan:.2f}, hidden {g3:.2f}")
        if g3<g1*.9 and g3<g0*1.1: g0,th,tc=g3,r3[0],r3[1]
        elif g1<g0*1.1: s.coord=c2; g0,th,tc=g1,r[0],r[1]
        else: s.coord=co
    # ---- a part is a whole too: does twice as much of a quantity mean two of them in a row, or side by side?
    for j in range(1,d):
        for row,side in (([j],[]),([],[j])):
            t=Tied(d,(law.row if isinstance(law,Tied) else [])+row,(law.side if isinstance(law,Tied) else [])+side); r=s.fit(t,t.start(law,th),tc,40,tr,ta); g=judge(t,r[0],r[1]) if r else np.inf
            if g<max(1.05*g0,1.1): log(f"  twice the {s.names[j-1]} is two parts {'in a row' if row else 'side by side'}: hidden {g:.2f} (before {g0:.2f})"); law,(th,tc),g0=t,r[:2],min(g,g0) if g>1 else g; break
    # ---- the law read exactly, where the whole really went
    S=s.whole(law,th,tc); s.f0=S.f; F=np.abs(S.f); wt=(F*np.abs(S.s)); ok=np.flatnonzero((wt>np.quantile(wt,.3)).ravel()); i=rng.choice(ok,min(400,len(ok)),replace=False); fi=F.ravel()[i]; ei=np.tile(np.arange(s.w.E),L)[i]; LX=np.c_[np.log(fi/s.f1),s.LX[ei]]; y,_=law(LX,th); names=["f"]+s.names
    A=np.c_[np.ones(len(LX)),LX]; b=np.linalg.lstsq(A,y,rcond=None)[0]; forms=[Form(lambda x,t:t[0]+x@t[1:],b,"power")]; log(f"  read as one product of powers: "+" ".join(f"{n}^{v:.2f}" for n,v in zip(names,b[1:])))
    out=[]
    def more(form):
        r=s.fit(form,form.th0,tc,40,tr,ta)
        if r is None: return None
        g=judge(form,r[0],r[1]); out.append((g,form,r[0],r[1])); return g
    g=more(forms[0]); s.first=out[0] if out else None; log(f"  put back into the whole: hidden {g:.2f} (network {g0:.2f})")
    # ---- more than one product of powers: the same eye that reads tables, and the same map of curves, read what the network came to
    if g is None or g>1.15*min(g0,1e9) and g>1.1:
        T=law if isinstance(law,Tied) else Tied(d); Z,add=T.less(LX); q=np.exp(Z); v=np.exp(y-add); one=" ".join(["x0"]+[f"x{j} inv *" for j in T.side]); V=[one]+[f"x{j}" for j in T.keep[1:]]; ends="".join(f" x{j} *" for j in T.row)
        E=[e for _,e,_ in store.read(q[:,0],v,3e-3,sec=0.)[0]]+[e for tol in(3e-4,3e-5) for _,e,_ in store.recognise(q[:,0],v,tol,top=8)] if len(V)==1 else [e for v_,e,_ in understand(q,v,[f"q{j}" for j in range(len(V))],store,sec=sec,seed=seed,exact=1e-3,deep=1)["tops"][:4]]; had=set()
        for e in E:
            k=" ".join("#" if j in where(e.split()) else t for j,t in enumerate(e.split()))
            if k in had: continue
            had.add(k); f=Said(" ".join(V[int(t[1:])] if t[0]=="x" and t[1:].isdigit() else t for t in e.split())+ends,[],np.ones(d)); g=more(f); log(f"  read as {say(f.e,names)[:110]}: hidden {g if g is None else round(g,2)}")
    out=[o for o in out if np.isfinite(o[0])]; lim=1.06*max(min(o[0] for o in out),1.); o=min([o for o in out if o[0]<=lim],key=lambda o:(o[1].text!="power",len(getattr(o[1],"e","").split()),o[0])) # of all that meet the whole equally well, the shortest
    o=tidy(s,o,judge,tr,ta,d,log) if o[1].text=="power" else plainer(s,o,judge,tr,ta,names,log); s.exact=o; s.cpu=time.process_time()-t0; return o
def plainer(s,o,judge,tr,ta,names,log):
    """numbers that nobody misses go, powers within reach of a simple number are set to it; the whole decides each time"""
    g,f,th,tc=o; bar=max(1.05*g,1.1)
    def attempt(t,fixed=()):
        nonlocal g,f,th,tc
        n=Said(" ".join(t),[],f.size,fixed=fixed); r=s.fit(n,np.r_[th[0],n.th0[1:]],tc,40,tr,ta); g2=judge(n,r[0],r[1]) if r else np.inf
        if g2<bar: g,f,th,tc=min(g,g2),n,r[0],r[1]; return True
        return False
    said=lambda:f.tokens(th); again=True
    while again:
        again=False; t=said()
        for k in f.K:
            if t[k+1]=="+" and not again: again=attempt(t[:k]+t[k+2:])
    for k in list(f.K):
        t=said(); v=float(t[k]); w=round(2*v)/2
        if t[k+1]=="^" and w!=0 and abs(v-w)<.12*abs(v): t[k]=repr(w); attempt(t,f.fixed+(k,))
    log(f"  plainer: {say(' '.join(said()),names)}: hidden {g:.2f}"); return g,f,th,tc
def tidy(s,o,judge,tr,ta,d,log):
    """What a part is in itself: a whole. Cut in two in the mind, its halves in a row or side by side must do together what it does. Each quantity of the parts is tried as such a one:
    in a row (twice as much of it is two parts in a row: the stretch adds up, power 1), side by side (twice as much of it is two parts carrying half each: only the load per amount counts).
    After that a power within reach of a simple number is set to it. Everything is fitted again each time and stays only when the whole is met as well as before."""
    g,form,th,tc=o; n=len(th); coord=s.coord; terms=range(0,n,1+d); fix=[]; s.inner=[]
    def lay(fix):
        """constants left free -> all constants"""
        tied={i for i,_,_ in fix}; k=[i for i in range(n) if i not in tied]; B=np.zeros((n,len(k))); c0=np.zeros(n)
        for q,i in enumerate(k): B[i,q]=1.
        for i,v,j in fix:
            if j is None: c0[i]=v
        for i,v,j in fix:
            if j is not None: B[i]=v*B[j]; c0[i]=v*c0[j]
        return Form(lambda x,t:form.f(x,c0+B@t),th[k],form.text),k,(lambda t:c0+B@t)
    if isinstance(coord,Power) and abs(tc[0]-round(tc[0]))<.15:
        class P_(Same):
            def __init__(q,a): q.a=np.array([float(a)])
            def __call__(q,p,t): return coord(p,q.a)
        s.coord=P_(round(tc[0])); r=s.fit(form,th,tc[1:],40,tr,ta); g2=judge(form,r[0],r[1]) if r else np.inf
        if g2<max(1.05*g,1.1): g,th,tc=g2,r[0],r[1]; s.zero_at=float(s.coord.a[0])
        else: s.coord=coord
    def attempt(more,name=None):
        nonlocal g,th,tc,fix
        f,k,full=lay(fix+more); t0=th[k]; r=s.fit(f,t0,tc,40,tr,ta)
        if r is None: return False
        g2=judge(f,r[0],r[1])
        if g2<max(1.05*g,1.12):
            fix=fix+more; th=full(r[0]); tc=r[1]; g=min(g,g2) if g2>1 else g2
            if name: s.inner.append(name)
            return True
        return False
    for j,nm in enumerate(s.names):
        i=2+j; done=False
        for how,more in sorted([("in a row",[(t+i,1.,None) for t in terms]),("side by side",[(t+i,-1.,t+1) for t in terms])],key=lambda q:sum(abs((th[a]-v) if b is None else (th[a]-v*th[b])) for a,v,b in q[1])):
            if sum(abs((th[a]-v) if b is None else (th[a]-v*th[b])) for a,v,b in more[:1])<1. and attempt(more,f"{nm} {how}"): break
    for i in sorted([i for i in range(n) if i%(1+d) and i not in {q[0] for q in fix}],key=lambda i:abs(th[i]-round(2*th[i])/2)):
        v=round(2*th[i])/2
        if abs(th[i]-v)<.2: attempt([(i,v,None)])
    log(f"  a part as a whole of parts: {', '.join(s.inner) or 'nothing'}; {len(fix)} of {n} constants are not free any more; hidden {g:.2f}"); return g,form,th,tc
