"""Knowing a curve when it is seen. A curve keeps its nature when its axes are stretched and moved; what stays is how its slopes of successive order stand to each other. That signature is one point for every place on the curve,
so all curves together are one map, and what is seen is looked up there instead of being compared with one curve after another: ten or ten thousand, it takes as long.
The map may also hold curves that nobody has seen yet: what comes out when known ones are put into each other (dream). They need not be searched for anew in every problem."""
import os,math,itertools,time,warnings,numpy as np; warnings.filterwarnings("ignore")
from core import value,fit
D=.08; h=.04; MODES=[("log","aff"),("log","pow"),("lin","aff"),("lin","pow"),("lin","tilt")]
R_=np.arange(-4.6,4.6+h/2,h); GRID=[("log",np.exp(R_),R_,None),("lin",np.arange(-6,6+h/2,h),np.arange(-6,6+h/2,h),None)]+[("lin",g*np.exp(R_[q]),g*np.exp(R_[q]),1) for g in(1,-1) for q in(slice(0,110),slice(150,231))] # where a curve is looked at: by size, by value, and by value close to zero and far away
def stencil(m): k=np.arange(-m,m+1); V=np.vander(k*1.,2*m+1,increasing=True).T; return np.stack([np.linalg.solve(V,np.eye(2*m+1)[o]*math.factorial(o))/h**o for o in range(1,6)]) # weights for slopes of order 1..5
S5,S4=stencil(5),stencil(4)
def normal(T):
    """four successive slopes freed of the units of both axes -> (unit vector, log of the rate that was taken out)"""
    a,b,c,d=T.T; w=.5*np.log((c*c+np.abs(b*d)+1e-280)/(b*b+np.abs(a*c)+1e-280)); v=T*np.exp(-w[:,None]*np.arange(4.)); return v/(np.sqrt((v*v).sum(1,keepdims=True))+1e-290),w
def key(v): c=np.floor(v/D).astype(np.int32)+32; return ((c[...,0]*64+c[...,1])*64+c[...,2])*64+c[...,3]
ST=np.array([[1,0,0,0,0],[1,1,0,0,0],[1,3,1,0,0],[1,7,6,1,0],[1,15,25,10,1.]]); SI=np.linalg.inv(ST)
def turn(S,x,y,src,to):
    """slopes of order 1..5 of y by x, by log x, of log y ...: one can be had from another"""
    to=(to[0],"aff") if to[1]=="tilt" else to
    if src==to: return S
    k=np.arange(1,6); (a,b),(c,d)=src,to
    if b!=d: # y <-> log y
        o=[]; q=np.ones(len(S)) if b=="aff" else None; C=lambda n,m:math.comb(n-1,m-1)
        if b=="aff": 
            Y=[np.ones(len(S))]+[S[:,i]/y for i in range(5)]
            for n in range(1,6): o.append(Y[n]-sum(C(n,m)*o[m-1]*Y[n-m] for m in range(1,n)))
        else:
            Y=[np.ones(len(S))]
            for n in range(1,6): Y.append(sum(C(n,m)*S[:,m-1]*Y[n-m] for m in range(1,n+1)))
            o=[Y[n]*y for n in range(1,6)]
        S=np.stack(o,1)
    if a!=c: S=(S*x[:,None]**k)@ST.T if c=="log" else (S@SI.T)/x[:,None]**k
    return S
def slopes(x,y,at,modes):
    """for every way of drawing the curve: its slopes at some places, and how far off their signature may be. They are taken where a smooth curve through the points settles best, over all of it or over a part"""
    C=np.polynomial.chebyshev; k=np.arange(1,6); r=np.random.default_rng(0); log=("log","aff") in modes; S0=np.log(x) if log else x; so=.5*((at+1)/2*(S0[-1]-S0[0])+S0[0])+.5*np.quantile(S0,(at+1)/2); X=np.exp(so) if log else so; got={m:[np.zeros((len(at),4)),np.zeros(len(at)),np.full(len(at),9.)] for m in modes}
    def through(sel,pl):
        a_=x[sel]; b_=y[sel]; o=np.arange(len(a_))%4; a,b=o!=1,o==1; src=[]
        for how,out in [m for m in modes if m[1]!="tilt"]:
            s=np.log(a_) if how=="log" else a_; t=np.log(np.abs(b_)) if out=="pow" else b_; z=(2*s-s[0]-s[-1])/(s[-1]-s[0]); sd=np.std(t)+1e-300; best=None
            for K in (6,9,13,18,25,34):
                if a.sum()<K*1.7: break
                c=C.chebfit(z[a],t[a],K); e=np.sqrt(np.mean((C.chebval(z[b],c)-t[b])**2))/sd
                if best is None or e<best[0]*.7: best=(e,c,K)
                if e<1e-13: break
            if best is None: continue
            f=2/(s[-1]-s[0]); q=((np.log(X[pl]) if how=="log" else X[pl])-(s[0]+s[-1])/2)*f; S=np.stack([C.chebval(q,C.chebder(best[1],o_))*f**o_ for o_ in k],1); v=C.chebval(q,best[1]); src.append((best[0],(how,out),S,best[0]*sd*(1.2*best[2])**k*f**k,np.sign(y[0])*np.exp(v) if out=="pow" else v))
        src.sort(key=lambda s_:s_[0])
        for m in modes:
            j=slice(0,4) if m[1]=="aff" else slice(1,5)
            for e,f_,S,err,Y in src[:2]:
                v,w=normal(turn(S,X[pl],Y,f_,m)[:,j]); far=np.max([np.abs(normal(turn(S+err*r.normal(size=S.shape)*.3,X[pl],Y,f_,m)[:,j])[0]-v).max(1) for _ in range(3)],0); far=np.where(np.isfinite(far),far,9.); g=far<got[m][2][pl]; q=pl[g]; got[m][0][q],got[m][1][q],got[m][2][q]=v[g],w[g],far[g]
        return src[0][0] if src else 9.
    n=len(x); thin=lambda q,m:q[np.linspace(0,len(q)-1,min(m,len(q))).astype(int)]; through(thin(np.arange(n),300),np.arange(len(at)))
    for share,m in((.4,3),(.15,8)): # where one curve over everything does not settle: part by part, narrower and narrower
        poor=np.where(np.min([got[m_][2] for m_ in modes],0)>1e-3)[0]
        if n*share<30 or not len(poor): break
        for a in np.linspace(0,1-share,m):
            lo,hi=int(a*(n-1)),int((a+share)*(n-1)); c=S0[lo],S0[hi]; w=.08*(c[1]-c[0]); pl=poor[(so[poor]>=c[0]+w)&(so[poor]<=c[1]-w)]; through(thin(np.arange(lo,hi+1),220),pl) if len(pl) else None
    return X,got
def pw(e,p): return e if p==1 else f"{e} {({-1:'inv',2:'sq',3:'cube',.5:'sqrt',-.5:'sqrt inv',-2:'sq inv'}).get(p) or f'{float(p)!r} ^'}"
class Bank:
    def __init__(s,path=None):
        s.e=[]; s.seg={m:[] for m in MODES}; s.new={m:[] for m in MODES}; s.have={}
        if path and os.path.exists(path): d=np.load(path,allow_pickle=False); s.e=str(d["e"]).split("\n"); s.have=dict(zip(d["hk"].tolist(),d["hi"].tolist())); s.seg={m:[tuple(d[f"{i}{j}"] for j in range(3))] for i,m in enumerate(MODES) if f"{i}0" in d}; [s.seg.setdefault(m,[]) for m in MODES]
    def save(s,path): s.ready(True); np.savez_compressed(path,e="\n".join(s.e),hk=np.array(list(s.have)),hi=np.array(list(s.have.values())),**{f"{i}{j}":q for i,m in enumerate(MODES) if s.seg[m] for j,q in enumerate(s.seg[m][0])})
    def add(s,e,lo=-np.inf,hi=np.inf):
        """put a curve on the map -> (its number, was it new). lo, hi: where it is known, if it has no formula"""
        i=len(s.e); put={}; old=None; W=np.lib.stride_tricks.sliding_window_view
        with np.errstate(all="ignore"):
            for how,z,g,bent in GRID:
                y=value(z[:,None],e); ok=np.isfinite(y)&(np.abs(y)<1e200)&(z>=lo)&(z<=hi)
                if ok.sum()<20: continue
                for out in("aff","tilt","pow") if how=="lin" else ("aff","pow"):
                    if out!="tilt":
                        t=np.log(np.abs(y)) if out=="pow" else y; q=ok&np.isfinite(t); t=np.where(q,t,0); w=W(t,11); fine=W(q,11).all(1)
                        if out=="pow" and not(np.all(y[ok]>0) or np.all(y[ok]<0)): fine&=np.abs(W(np.where(ok,np.sign(y),0),11).sum(1))==11
                        f0=np.where(fine)[0]
                        if len(f0)<8: 
                            if out=="aff": break
                            continue
                        A0,B0=w[f0]@S5.T,w[f0][:,1:-1]@S4.T; x0=z[5:-5][f0]; A0,B0=(turn(q_,x0,None,("log","aff"),("lin","aff")) for q_ in(A0,B0)) if bent else (A0,B0)
                    j=slice(0,4) if out=="aff" else slice(1,5); f,x,A,B=f0,x0,A0[:,j],B0[:,j]; k=np.abs(A*(np.abs(x)*h if bent else np.full(len(x),h))[:,None]**np.arange(1,6)[j]).max(1)>1e-9*(np.abs(w[f]).max(1)+1e-300); v,r=normal(A); u,_=normal(B); k&=(np.abs(u-v).max(1)<.01)&(np.abs(r)<30); f,v,r=f[k],v[k],r[k]
                    if len(f)<8: continue
                    c=g[5:-5][f]; jump=np.diff(f)!=1; n=np.r_[np.where(~jump,np.ceil(np.abs(np.diff(v,axis=0)).max(1)/(.6*D)),1).clip(1,12),1].astype(int); m=np.repeat(np.arange(len(f)),n); a=(np.arange(len(m))-np.repeat(np.cumsum(n)-n,n))/np.repeat(n,n); m2=np.minimum(m+1,len(f)-1); dc=np.diff(c); go=np.r_[np.diff(v,axis=0)/dc[:,None],[(v[-1]-v[-2])/dc[-1]]]; gr=np.r_[np.diff(r)/dc,0.]; bad=np.r_[jump,True]; go[bad],gr[bad]=0,0
                    v=v[m]*(1-a)[:,None]+v[m2]*a[:,None]; r=r[m]*(1-a)+r[m2]*a; c=c[m]*(1-a)+c[m2]*a; k=key(v); st=np.where(np.r_[True,k[1:]!=k[:-1]])[0]; en=np.r_[st[1:],len(k)]-1; mid=(st+en)//2 # no gaps: one entry for every cell that is passed
                    put.setdefault((how,out),[]).append((k[mid],np.full(len(mid),i,np.int32),np.c_[v[mid],go[m[mid]],r[mid],gr[m[mid]],c[mid],np.abs(c[en]-c[st])/2+np.abs(dc[np.minimum(m[mid],len(dc)-1)])/2].astype(np.float32)))
        new=False
        for m,l in put.items(): # each way of drawing is kept once
            mk=hash((m,tuple(np.concatenate([q[0] for q in l]).tolist())))
            if mk in s.have: old=s.have[mk]
            else: s.have[mk]=i; s.new[m]+=l; new=True
        if not new: return old,False
        s.e.append(e); return i,True
    def ready(s,all_=False):
        for m in MODES:
            l=s.new[m]; s.new[m]=[]
            if l: s.seg[m].append(s.sort([np.concatenate([q[j] for q in l]) for j in range(3)]))
            if len(s.seg[m])>(1 if all_ else 5): s.seg[m]=[s.sort([np.concatenate([q[j] for q in s.seg[m]]) for j in range(3)])]
    def sort(s,c): o=np.argsort(c[0],kind="stable"); return tuple(q[o] for q in c)
    def places(s,so,v,w,far,how,out):
        """where on the map could this be? -> [(number, power or stretch, shift, place)]"""
        good=np.where(far<.04)[0]
        if len(good)<4: return []
        G=[[] for _ in range(6)]; box=np.array(list(itertools.product((-1,1),repeat=4)))
        for n in good:
            ep=max(.006,min(.02,far[n]))
            for a,b in((1,1),(-1,1),(1,-1),(-1,-1)): # both axes may be turned over
                q=v[n]*a*np.array([b,1,b,1] if out=="aff" else [1,b,1,b])
                for k in np.unique(key(q+box*ep)):
                    for T in s.seg[(how,out)]:
                        l,m=np.searchsorted(T[0],k),np.searchsorted(T[0],k,side="right")
                        if m<=l: continue
                        E=T[2][l:m].astype(np.float32); d=q-E[:,:4]; V=E[:,4:8]; vv=(V*V).sum(1); t=np.clip((d*V).sum(1)/(vv+1e-9),-E[:,11],E[:,11]); miss=np.abs(d-V*t[:,None]).max(1); g=miss<ep
                        if g.any(): p=b*np.exp(w[n]-E[g,8]-E[g,9]*t[g]); [z.append(x_) for z,x_ in zip(G,(T[1][l:m][g],np.full(g.sum(),n),p,E[g,10]+t[g]-p*so[n],1/(np.sqrt(vv[g])+1e-6),miss[g]))]
        if not G[0]: return []
        I,Q,P,B,L,M=map(np.concatenate,G); o=np.lexsort((L,I)); I,Q,P,B,L=I[o],Q[o],P[o],B[o],L[o]; st=np.where(np.r_[True,I[1:]!=I[:-1]])[0]; n=np.diff(np.r_[st,len(I)]); need=max(4,int(.7*len(good))); C=[]
        for a,m in zip(st[n>=need],n[n>=need]):
            if len(np.unique(Q[a:a+m]))<need: continue
            had=[]
            for k in range(a,a+min(m,12)):
                if any(abs(P[k]-p)<.05*abs(p) and abs(B[k]-b)<.05*(1+abs(b)) for p,b in had): continue
                had.append((P[k],B[k])); C.append((int(I[a]),float(P[k]),float(B[k]),float(so[Q[k]])))
                if len(had)==3: break
        return C
    def ask(s,q,A,tol,top=3,wide=True,useful=()):
        """q sorted, A: what was seen -> [(miss, formula of q, number of the curve or None)]"""
        s.ready(); x,y=q,A; pos=x[0]>0; one=np.all(y>0) or np.all(y<0); vy=np.var(y)+1e-300; pick=np.linspace(0,len(x)-1,min(48,len(x))).astype(int); X,Y=x[pick],y[pick]; ay=np.abs(Y); O=[]; floor=max(.03*tol,1e-26)
        def judge(f_,i,its=60,slack=1.):
            f_=f_.split(); fixed=[k for k,t in enumerate(f_) if t[0]=="#"]; f,g=fit(np.c_[X,np.tile([float(f_[k][1:]) for k in fixed],(len(X),1))] if fixed else X[:,None],Y," ".join(f"x{1+fixed.index(k)}" if k in fixed else t for k,t in enumerate(f_)),its); g=" ".join(f_[fixed[int(t[1:])-1]][1:] if t[0]=="x" and t!="x0" else t for t in g.split()); w=value(x[:,None],g); w=float(np.mean((w-y)**2)/vy) if np.all(np.isfinite(w)) else 9.
            if w<tol*slack: O.append((w,g,i))
        def best():
            O.sort(key=lambda o:math.log10(max(o[0],floor))*.4+.15*len(o[1].split())); K=[]; had=set()
            for o in O:
                k=" ".join(f"{float(t):.3g}" if t[-1].isdigit() and t[0] not in "xF" else t for t in o[1].split())
                if k not in had: had.add(k); K.append(o)
            return K[:top]
        for how in ("lin","log") if pos else ("lin",): # the plainest: lines and bends of second order
            u=np.log(X) if how=="log" else X; U="x0 log" if how=="log" else "x0"
            for out in ("aff","pow") if one else ("aff",):
                t=np.log(ay) if out=="pow" else Y
                for n in(1,2):
                    c=np.polyfit(u,t,n); r=np.polyval(c,u)
                    if np.mean(((np.exp(np.clip(r,-600,600)) if out=="pow" else r)-(ay if out=="pow" else Y))**2)<max(tol,1e-24)*vy:
                        c=[float(z) for z in c]; g=float(np.sign(Y[0])*math.exp(min(c[-1],600))); a=f"{U} {c[0]!r} *" if n==1 else f"{U} sq {c[0]!r} * {U} {c[1]!r} * +"
                        if out=="aff": judge("x0" if n==1 and how=="lin" and abs(c[0]-1)<1e-9 and abs(c[1])<1e-9*np.abs(Y).max() else f"{a} {c[-1]!r} +" if abs(c[-1])>1e-9*np.abs(Y).max() else a,None)
                        elif how=="log" and n==1: judge(f"{pw('x0',float(np.round(c[0]*12)/12) if abs(c[0]*12-round(c[0]*12))<1e-5 else c[0])} {g!r} *",None)
                        else: judge(f"{a} exp {g!r} *",None)
                        if tol<1e-6: return best() # in a rough table many plain curves are within reach: all of them are candidates
        for how in ("log","lin") if pos else ("lin",): # c x^p + d, c exp(kx) + d, and the same with a straight line added
            u=np.log(X) if how=="log" else X; u0=u.mean(); top_=np.abs(u-u0).max()+1e-300; ks=np.r_[-np.geomspace(.1,12,22)[::-1],np.geomspace(.1,12,22)]/top_; H=np.exp(ks[:,None]*(u-u0))
            for line in(0,1):
                Qr,_=np.linalg.qr(np.c_[np.ones(len(X)),X][:,:1+line]); H2=H-(H@Qr)@Qr.T; y2=Y-Qr@(Qr.T@Y); r=((y2@y2)-(H2@y2)**2/((H2*H2).sum(1)+1e-300))/(len(X)*vy); ok=(H2*H2).sum(1)>1e-9*(H*H).sum(1); j=int(np.argmin(np.where(ok,r,9)))
                if r[j]>.02 or line and (y2@y2)<max(tol,1e-24)*len(X)*vy: continue
                k=float(ks[j]); c=np.linalg.lstsq(np.c_[np.exp(k*(u-u0)),X,np.ones(len(X))][:,[0,2] if not line else [0,1,2]],Y,rcond=None)[0]; g=float(c[0]*np.exp(-k*u0)); judge((f"x0 {k!r} ^ {g!r} *" if how=="log" else f"x0 {k!r} * exp {g!r} *")+(f" x0 {float(c[1])!r} * +" if line else "")+f" {float(c[-1])!r} +",None,slack=10. if tol>1e-9 and not line else 1.)
                if tol<1e-6 and not line and O and min(o[0] for o in O)<3*floor: return best()
        lo,wd=X.min(),np.ptp(X)+1e-300; Z0=np.concatenate([X-lo+wd*np.geomspace(.004,30,26)[:,None],lo+wd-X+wd*np.geomspace(.004,30,26)[:,None]]) # c (x+a)^p + d, c log(x+a) + d
        for al in (-1.,-2.,-.5,.5,2.,0.):
            H=Z0**al if al else np.log(Z0); H2=H-H.mean(1,keepdims=True); yc=Y-Y.mean(); r=1-(H2@yc)**2/((H2*H2).sum(1)*(yc@yc)+1e-300); j=int(np.argmin(r))
            if r[j]>.01: continue
            sg=1. if j<26 else -1.; a0=float(Z0[j][0]-sg*X[0])*sg; c=np.polyfit(np.abs(X+a0)**al if al else np.log(np.abs(X+a0)),Y,1); judge(f"x0 {a0!r} + abs "+(f"{al!r} ^" if al else "log")+f" {float(c[0])!r} * {float(c[1])!r} +",None)
        if tol<1e-6 and O and min(o[0] for o in O)<3*floor: return best()
        R=[]; modes=[m for m in (MODES if pos else MODES[2:]) if m[1]!="pow" or one]; Xa,J=slopes(x,y,np.linspace(-.7,.7,9),modes)
        for how,out in modes:
            v,w,far=J[(how,out)]; so=np.log(Xa) if how=="log" else Xa
            if (far<.02).sum()>=6 and np.ptp(v[far<.02],0).max()<.02: # the same everywhere: a power of the distance from some place, or an exponential
                g=far<.02; c=np.polyfit(so[g],np.exp(-w[g]),1); b0=v[g].mean(0); U="x0 log" if how=="log" else "x0"
                if abs(c[0])*np.ptp(so)<.03*np.exp(-w[g]).mean(): E=[f"{U} {float(z*np.exp(w[g].mean()))!r} * exp" for z in(1,-1)]
                else: z0=float(c[1]/c[0]); u=(np.log(X) if how=="log" else X)+z0; al=(1-2*0)*0; E=[f"{U} {z0!r} + abs {float(p_)!r} ^" for p_ in(.5,-.5,-1,.25,1.5,-1.5,-2,3,1/3,2.5,-.25)]+[f"{U} {z0!r} + abs log"]
                for e in E:
                    H=value(X[:,None],e)
                    if not np.all(np.isfinite(H)): continue
                    M=np.c_[H,np.ones(len(H))]+0 if out=="aff" else np.c_[H,np.log(X) if how=="log" else X,np.ones(len(H))]; t=Y if out=="aff" else np.log(ay); c=[float(z) for z in np.linalg.lstsq(M,t,rcond=None)[0]]
                    if np.mean((M@c-t)**2)>.05*np.var(t): continue
                    if out=="tilt": continue
                    if out=="aff": judge(f"{e} {c[0]!r} * {c[1]!r} +",None); [judge(f"{e} {c[0]!r} *",None)] if abs(c[1])<.02*np.abs(Y).max() else None
                    else: judge(f"{e} {c[0]!r} * exp"+((f" {pw('x0',round(c[1]*2)/2)} *" if round(c[1]*2) else "") if how=="log" else f" x0 {c[1]!r} * exp *")+f" {float(np.sign(Y[0])*math.exp(min(c[-1],600)))!r} *",None)
                if O: return best()
            if out!="aff" and not wide: continue
            H,hyp=[],[]
            for i,p,b,s0 in s.places(so,v,w,far,how,out): # look at each once, as it stands
                if how=="log": r=min((1.,-1.,2.,-2.,.5,-.5,3.,-3.,1.5,-1.5,1/3,-1/3,4.,-4.),key=lambda z:abs(math.log(abs(p/z))) if p*z>0 else 9); k=abs(math.log(abs(p/r)))<.04; b,p=(b+(p-r)*s0,r) if k else (b,p)
                H.append(value((np.exp(np.clip(b+p*np.log(X),-600,600)) if how=="log" else p*X+b)[:,None],s.e[i])); hyp.append((i,p,b))
            if not H: continue
            with np.errstate(all="ignore"):
                H=np.array(H); L=np.log(np.abs(H)) if out=="pow" else H; ok=np.isfinite(L).all(1); L=np.where(ok[:,None],L,0); F=np.c_[np.ones(len(X))] if out=="aff" else np.c_[np.ones(len(X)),np.log(X) if how=="log" else X]; Qr,_=np.linalg.qr(F); t=np.log(ay) if out=="pow" else Y; off=lambda Z:Z-(Z@Qr)@Qr.T; L2,t2=off(L),off(t); m=1-(L2@t2)**2/((L2*L2).sum(1)*(t2@t2)+1e-300); m=np.where(ok&((L2*L2).sum(1)>1e-20*(L*L).sum(1)),m,9.)*(t2@t2)/(len(X)*np.var(t)+1e-300)
            for k in np.argsort(m)[:9]:
                if m[k]>.05: break
                M=np.c_[L[k],F[:,::-1]]; c=np.linalg.lstsq(M,t,rcond=None)[0]; R.append((float(m[k]),hyp[k][0],how,out,hyp[k][1],hyp[k][2],c))
        if useful and pos and tol>1e-10 and (tol>1e-6 or not(O and min(o[0] for o in O)<3*floor)):
            u=np.log(X); u0=u.mean(); ps=np.r_[np.geomspace(.2,4,11),-np.geomspace(.2,4,11)]; bs=np.linspace(-4.5,3.5,29); W=np.exp(ps[:,None,None]*(u-u0)+bs[None,:,None]).reshape(-1,len(X))
            for i in useful:
                H=value(W.reshape(-1,1),s.e[i]).reshape(W.shape)
                for out in ("aff","pow") if one and wide else ("aff",):
                    with np.errstate(all="ignore"):
                        L=np.log(np.abs(H)) if out=="pow" else H; ok=np.isfinite(L).all(1); L=np.where(ok[:,None],L,0); F=np.c_[np.ones(len(X))] if out=="aff" else np.c_[np.ones(len(X)),u]; Qr,_=np.linalg.qr(F); t=np.log(ay) if out=="pow" else Y; L2,t2=L-(L@Qr)@Qr.T,t-(t@Qr)@Qr.T; m=1-(L2@t2)**2/((L2*L2).sum(1)*(t2@t2)+1e-300); m=np.where(ok&((L2*L2).sum(1)>1e-14*(L*L).sum(1)),m,9.)*(t2@t2)/(len(X)*np.var(t)+1e-300)
                    k=int(np.argmin(m))
                    if m[k]<.02: p,b=float(ps[k//len(bs)]),float(bs[k%len(bs)]); c=np.linalg.lstsq(np.c_[L[k],F[:,::-1]],t,rcond=None)[0]; R.append((float(m[k])*.1,i,"log",out,p,b-p*u0,c))
        R.sort(key=lambda r:r[0]); R=sorted(sum(([r for r in R if r[3]==o_ and r[0]<.05][:7] for o_ in("aff","pow","tilt")),[]),key=lambda r:r[0])
        for m,i,how,out,p,b,c in R:
            a=f"{pw('x0',p)} {math.exp(b)!r} *" if how=="log" else f"x0 {p!r} * {b!r} +"; e=" ".join(a if t=="x0" else "#"+t if t[-1].isdigit() and t[0]!="F" else t for t in s.e[i].split())
            if out=="aff": judge(f"{e} {float(c[0])!r} * {float(c[1])!r} +",i); [judge(f"{e} {float(c[0])!r} *",i)] if abs(c[1])<.02*np.abs(Y).max() else None; continue
            if out=="tilt": judge(f"{e} {float(c[0])!r} * x0 {float(c[1])!r} * +"+(f" {float(c[2])!r} +" if abs(c[2])>1e-6*np.abs(Y).max() else ""),i); continue
            g=float(np.sign(Y[0])*np.exp(np.clip(c[2],-600,600))); qs=[z for z in(1.,-1.,.5,-.5,2.,-2.,1.5,-1.5,.25,-.25,3.,-3.,1/3,-1/3) if abs(c[0]-z)<.12*abs(z)][:1] or [float(c[0])]
            for q_ in qs:
                f=pw(f"{e} abs" if q_ not in(1.,-1.,2.,-2.,3.,-3.) and np.any(value(X[:,None],e.replace('#',''))<0) else e,q_)
                for mm in ({round(c[1]*2)/2,round(c[1]*3)/3} if how=="log" else {float(c[1])}): judge(f+((f" {pw('x0',mm)} *" if mm else "") if how=="log" else f" x0 {mm!r} * exp *" if abs(mm)>1e-9 else "")+f" {g!r} *",i)
            if len(O)>=top and O[0][0]<1e-3*tol: break
        return best()
U1=["exp","log","sin","cos","tanh","sqrt","sq","inv","cube","sqrt inv"]
def dream(bank,known=(),levels=3,most=20000,sec=1e9):
    """put what is known into each other and keep whatever has a shape of its own"""
    t0=time.process_time(); seen=set(); new=[]
    def try_(e):
        if e in seen or len(bank.e)>=most or time.process_time()-t0>sec: return None
        seen.add(e); i,n=bank.add(e)
        if n: new.append(e)
        return e if n else None
    ones=lambda e:[f"{e} 1.0 +",f"{e} -1.0 +",f"{e} -1.0 * 1.0 +"]; pairs=lambda e,g:[f"{e} {g} *",f"{e} {g} /",f"{e} {g} +",f"{e} {g} -1.0 * +"]; mirror=lambda e:[f"{e} {e} inv +",f"{e} {e} inv -1.0 * +"]
    L=[["x0"]]; first=[z for z in map(try_,[f"x0 {u}" for u in U1[:5]]+ones("x0")+["x0 exp -1.0 +","x0 exp 1.0 +","x0 inv","x0 sq 1.0 +","x0 sq -1.0 +","x0 sq -1.0 * 1.0 +"]+mirror("x0")+list(known)) if z]; L.append(first)
    for l in range(2,levels+1):
        out=[]
        for e in L[-1]:
            for z in [f"{e} {u}" for u in U1]+ones(e)+mirror(e)+pairs(e,"x0")+([f"{e} x0 sq *",f"{e} x0 sq /",f"x0 {e} -1.0 * +"] if l==2 else []): z=try_(z); out+=[z] if z else []
        if l==2:
            for e,g in itertools.permutations(first,2):
                for z in pairs(e,g): z=try_(z); out+=[z] if z else []
        L.append(out)
    return new
