"""One relation, from what was seen to a law: take it apart (eye), know the pieces or look for them (store), put them together again, and let hidden rows judge the whole.
Several ways of taking apart may fit the slopes; only the one whose law foretells what it did not see is believed."""
import re,time
from store import *
VERBOSE=bool(os.environ.get("VERBOSE")); num=re.compile(r"^-?(\d|\.\d|inf|nan)")
class Piece:
    """a formula whose variable is another formula: kept apart so that after the last adjustment every piece can be learned by itself"""
    def __init__(s,h,arg=None,curve=None): s.h=h.split() if isinstance(h,str) else h; s.arg=arg; s.curve=curve
    def flat(s,ref):
        o=[]
        for k,t in enumerate(s.h):
            if t=="x0" and s.arg is not None: o+=s.arg.flat(ref)
            else:
                if num.match(t): ref.append((s.h,k))
                o.append(t)
        return o
    def __str__(s): return " ".join(s.flat([]))
class Sum(Piece): # u = a(x) + b(y)
    def __init__(s,a,b): s.a,s.b=a,b
    def flat(s,ref): return s.a.flat(ref)+s.b.flat(ref)+["+"]
class Over(Piece): # a law of several quantities at once: x0, x1 ... are formulas
    def __init__(s,h,V): s.h,s.V=h.split(),V
    def flat(s,ref):
        o=[]
        for k,t in enumerate(s.h):
            if t[0]=="x": o+=s.V[int(t[1:])].flat(ref)
            else:
                if num.match(t): ref.append((s.h,k))
                o.append(t)
        return o
class Raw(Piece):
    def __init__(s,e): s.h=e.split(); s.arg=None
def refit(p,wrap,X,Y,its=200):
    """adjust all numbers together on the first table, and write them back into the pieces"""
    ref=[]; e=wrap(" ".join(p.flat(ref))); f,g=fit(X,Y,e,its); a,b=e.split(),g.split()
    if len(a)!=len(b): return f,g
    k=[i for i,t in enumerate(a) if num.match(t)]
    for (h,j),i in list(zip(ref,k))[::-1]: h[j]=b[i]
    return f,g
def drop(e): # a constant added at the end says nothing about a stand-in
    t=e.split(); return " ".join(t[:-2]) if t[-1]=="+" and num.match(t[-2]) else e
def thin(X,Y,e,tol=1e-20): # numbers that are not needed go, plain numbers stay plain
    t=e.split(); f0,e=fit(X,Y,e,100); f0=max(f0,tol*np.var(Y)); t=e.split()
    for i,k in enumerate(t):
        if not num.match(k) or k in("1.0","2.0"): continue
        v=float(k); 
        for w in {0.,1.,float(np.round(v)),float(np.round(v*2)/2)}:
            if abs(w-v)<=1e-6*max(1,abs(v)) and w!=v: u=t[:]; u[i]=repr(w); y=value(X," ".join(u)); 
            else: continue
            if np.mean((y-Y)**2)<=4*f0: t=u; break
    return " ".join(t)
where=lambda t:[k for k,z in enumerate(t) if num.match(z)]
def isfunction(q,A): # do rows with nearly the same q have nearly the same answer?
    o=np.argsort(q); q,A=q[o],A[o]; m=len(q)
    if q[0]==q[-1]: return 9.
    l,r=np.arange(0,m-2),np.arange(2,m); w=(q[1:-1]-q[l])/(q[r]-q[l]+1e-300); e=A[1:-1]-(A[l]*(1-w)+A[r]*w); return float(np.median(np.abs(e))/(np.std(A)+1e-300))
# ---------------------------------------------------------------- hold all quantities but one still
def apart(e,x):
    """the numbers of a curve that can be told apart by what they do -> positions of tokens"""
    from scipy.linalg import qr
    t=e.split(); K=[k for k,z in enumerate(t) if num.match(z)]; y=value(x,e); J=[]
    for k in K: v=float(t[k]); h=1e-5*max(abs(v),1e-2); u=t[:]; u[k]=repr(v+h); J.append((value(x," ".join(u))-y)/h)
    J=np.array(J).T; n=np.sqrt((J**2).sum(0)); ok=[i for i in range(len(K)) if np.isfinite(n[i]) and n[i]>1e-9*np.linalg.norm(y)/max(abs(float(t[K[i]])),1e-2)]
    if not ok: return []
    _,R,P=qr(J[:,ok]/n[ok],mode="economic",pivoting=True); r=np.abs(np.diag(R)); return sorted(K[ok[P[i]]] for i in range(len(r)) if r[i]>1e-4)
def numbers(e,free,xs,cs,start=None):
    """the same curve seen at many places: its free numbers at each -> (numbers, misses)"""
    t=e.split(); K=[k for k,z in enumerate(t) if num.match(z)]; fixed=[k for k in K if k not in free]; h=t[:]
    for m,k in enumerate(fixed): h[k]=f"x{1+m}"
    T,miss=[],[]; fx=np.array([float(t[k]) for k in fixed]); old=[]
    for i,(x,c) in enumerate(zip(xs,cs)):
        if len(x)<len(free)+2: T.append([np.nan]*len(free)); miss.append(np.nan); continue
        Z=np.c_[x,np.tile(fx,(len(x),1))]; best=None
        for th in ([start] if start is not None else [])+old[-1:]+[[float(t[k]) for k in free]]:
            u=h[:]
            for k,v in zip(free,th): u[k]=repr(float(v))
            f,g=fit(Z,c," ".join(u),80); g=g.split()
            if len(g)==len(u) and np.isfinite(f) and (best is None or f<best[0]): best=(f,[float(g[k]) for k in free])
            if best and best[0]<1e-3*np.var(c): break
        if best is None: T.append([np.nan]*len(free)); miss.append(np.nan); continue
        T.append(best[1]); miss.append(math.sqrt(max(best[0],0))); old.append(best[1])
    return np.array(T,float),np.array(miss)
def goalong(e,xs,cs,eG,rel,d):
    """does one curve hold at all places if only some of its numbers change? -> (curve, which numbers, their values at every place, misses) with as few changing numbers as will do"""
    fr=apart(e,xs[0]); 
    if not fr: return None
    T,ms=numbers(e,fr,xs,cs); ms=ms/rel
    if not np.nanmedian(ms)<8*eG: return None
    go=True
    while len(fr)>1 and go: # numbers that are the same everywhere, or that nobody misses
        go=False
        for _,k in sorted((np.nanstd(T[:,k])/(abs(np.nanmedian(T[:,k]))+1e-300),k) for k in range(len(fr))):
            md=float(np.nanmedian(T[:,k])); pv=simple(md,.05*max(abs(md),.02),2); f2=[q for q in fr if q!=fr[k]]
            for z in ([pv] if pv is not None and pv!=md else [])+[md]:
                t=e.split(); t[fr[k]]=repr(float(z)); e2=" ".join(t); T2,m2=numbers(e2,f2,xs,cs); m2=m2/rel
                if np.nanmedian(m2)<max(2*np.nanmedian(ms),2*eG): go=True; break
            if go: e,fr,T,ms=e2,f2,T2,m2; break
    t=e.split()
    if t[-2:]==["0.0","+"] and len(t)-2 not in fr: t=t[:-2]; e=" ".join(t) # nothing added is nothing said
    if d>2 and t[0]=="x0" and t[2:4]==["+","abs"] and t[5:6]==["^"] and t[7:]==["*"] and float(t[6])>0: # (a x + b)^p says it more simply than c (x + a)^p
        a_,p_,c_=float(t[1]),float(t[4]),float(t[6]); s_=c_**(1/p_); sg=1. if xs[0][0,0]+a_>0 else -1.; e=f"x0 {sg*s_!r} * {sg*s_*a_!r} + {p_!r} ^"; fr=[k for k in apart(e,xs[0]) if k<5]; T,ms=numbers(e,fr,xs,cs); ms=ms/rel
        if fr==[1,3]: T=T*np.where(T@np.array([np.median(xs[0]),1.])<0,-1.,1.)[:,None]
    return e,fr,T,ms
def still(N,X,rows,store,left,led,offer,sub,log,seed=0):
    """hold all quantities but one still and a curve is left; its numbers are laws of the quantities that were held. The held values come from the look, so nothing new has to be measured"""
    G,F=N.look,N.look.F; d=N.d; off=lambda c:min(G.off,G.rel*float(np.median(np.abs(c))))+1e-14*np.std(N.A); r=np.random.default_rng(seed); U=N.U[rows]; near=lambda P:(lambda A:np.concatenate([((a**2).sum(1)[:,None]+(F.Z**2).sum(1)[None]-2*a@F.Z.T).min(1) for a in np.array_split(A,max(1,len(A)//2000))]))((F.U(P)-F.m)/F.s*F.l)<.7
    mid=np.median(U,0); sc=np.std(U,0)+1e-300; o=np.argsort((((U-mid)/sc)**2).sum(1)); pl=np.r_[o[:1],r.choice(o[1:],min(50 if d==2 else 220,len(o)-1),replace=False)]; pl=pl[np.argsort((((U[pl]-U[o[0]])/sc)**2).sum(1))]; cases=[]; unknown=[]; tolerance=lambda z,e:max((6*e)**2/(np.var(z)+1e-300),1e-11)
    for i in range(d):
        rest=[j for j in range(d) if j!=i]; q=np.quantile(U[:,i],np.linspace(.03,.97,30)); P=np.repeat(U[pl],len(q),0); P[:,i]=np.tile(q,len(pl)); ok=near(P).reshape(len(pl),-1); C=G(P).reshape(len(pl),-1); xs=[q[k][:,None] for k in ok]; cs=[c[k] for c,k in zip(C,ok)]
        if ok[0].sum()<12: continue
        a,b=xs[0][0,0],xs[0][-1,0]; xd=np.linspace(a,b,160) if a<=0 or b<4*a else np.geomspace(a,b,160); P=np.repeat(U[pl[:1]],160,0); P[:,i]=xd; cd=G(P); eG=off(cd); t=time.process_time(); c=store.recognise(xd,cd,tolerance(cd,eG),top=6) # the first one closely
        if cd.min()>0 or cd.max()<0: # its square, or what it is when turned over, may be the plainer curve: (a h + b)^q
            for k in (2.,-1.,-2.): z=np.abs(cd)**k; c+=[(v,f"{e} {1/k!r} ^"+(" -1.0 *" if cd[0]<0 else ""),n) for v,e,n in store.recognise(xd,z,tolerance(z,eG*k*np.median(np.abs(z/cd))),wide=False,top=2)]
        rel=np.array([off(c_)/eG if len(c_) else 1. for c_ in cs]); g=[(z,cv) for z,cv in ((goalong(e,xs,cs,eG,rel,d),cv) for _,e,cv in c) if z]; led.append(("known" if c else "unnamed",time.process_time()-t,0.)); cases+=[(z,i,rest,eG) for z,_ in g]
        if not g: unknown.append((i,rest,xs,cs,xd,cd,eG,rel))
    def finish(z,i,rest,eG):
        e,fr,T,ms=z; good=np.isfinite(ms)&(ms<20*eG); H=U[pl][:,rest][good]; t=e.split(); parts=[]; tail=2 if t[-1]=="*" and num.match(t[-2]) else 4 if len(t)>5 and t[-1]=="+" and num.match(t[-2]) and t[-3]=="*" and num.match(t[-4]) else 0; log(f"    held still but x{i}: {say(e,['x'])[:70]}   {len(fr)} numbers go along")
        for k in range(len(fr)):
            parts.append(sub(H,T[good][:,k],[N.V[j] for j in rest]) if not(tail and d==2 and fr[k]>=len(t)-tail) else None)
            if parts[-1]==[]: return False
        size=lambda w:sum(len(str(p)) for p in w)
        if tail and d==2: # the numbers inside have their laws; what stands in front and behind may be any curve of the quantity held, and every row now tells it exactly
            y=N.U[rows[:400],rest[0]]; D,Ty=anyfactor(y,tail==4); f=t[:-tail]; ins=[(k,p) for k,p in zip(fr,parts) if k<len(f)]
            for m,(k,_) in enumerate(ins): f[k]=f"x{1+m}"
            for w in sorted(itertools.product(*[p[:5] for _,p in ins]),key=size)[:10]:
                if left()<.5: break
                q=Over(" ".join(f),[Raw(N.V[i])]+[again_(p) for p in w]); ref=[]; e0=" ".join(q.flat(ref)); e1,miss,cw,_=settle(X[rows[:400]],N.A[rows[:400]],e0,value,where,D)
                if VERBOSE: log(f"      with {say(e0,[f'q{j}' for j in range(X.shape[1])])[:100]} the rest is a curve to {miss:.0e}")
                if miss>1e-13 or cw is None: continue
                for (h,j),k in zip(ref,where(e0.split())): h[j]=e1.split()[k]
                o=np.argsort(y); K=Ty.shape[1]; outs=[]
                for z in range(tail//2):
                    c_=Ty@cw[z*K:(z+1)*K]
                    if np.std(c_)<1e-6*(abs(np.mean(c_))+1e-9*np.std(N.A)): outs.append([Raw(f"1.0 {float(np.mean(c_))!r} *")]); continue
                    r_,how=store.read(y[o],c_[o],max(1e3*miss*np.var(N.A)/(np.var(c_)+1e-300),1e-11),sec=min(1.5,left()*.3),led=led); outs.append([Piece(e_,Raw(N.V[rest[0]]),cv_) for _,e_,cv_ in r_])
                for w2 in itertools.islice(itertools.product(*outs),6):
                    if offer(Over(" ".join(["x0","x1","*"]+(["x2","+"] if tail==4 else [])),[q]+list(w2)),N.wrap,N.how+[("held still",)]): return True
            return False
        for m,k in enumerate(fr): t[k]=f"x{1+m}"
        for w in sorted(itertools.product(*[p[:4] for p in parts]),key=size)[:12]:
            if offer(Over(" ".join(t),[Raw(N.V[i])]+[again_(q) for q in w]),N.wrap,N.how+[("held still",)]): return True
        return False
    had=set()
    for z,i,rest,eG in sorted(cases,key=lambda c:(len(c[0][1]),len(c[0][0].split())))[:8]: # the fewer numbers have to change, the better it was seen
        k=(i,len(z[1])," ".join(q for q in z[0].split() if not num.match(q)))
        if left()<1 or k in had: continue
        had.add(k)
        if finish(z,i,rest,eG): return True
    for i,rest,xs,cs,xd,cd,eG,rel in unknown:
        if left()<1.5: break
        t=time.process_time(); c=store.seek(xd,cd,tolerance(cd,eG),min(1.5,left()*.2)); led.append(("found" if c else "unnamed",0.,time.process_time()-t))
        for _,e,cv in c[:3]:
            z=goalong(e,xs,cs,eG,rel,d)
            if z and finish(z,i,rest,eG): return True
    return False
def again_(p): # a fresh copy: the last adjustment writes into the pieces
    if isinstance(p,Sum): return Sum(again_(p.a),again_(p.b))
    if isinstance(p,Over): return Over(" ".join(p.h),[again_(v) for v in p.V])
    if isinstance(p,Raw): return Raw(" ".join(p.h))
    return Piece(list(p.h),again_(p.arg) if p.arg is not None else None,p.curve)
# ----------------------------------------------------------------
class Reader:
    def __init__(s,store,X,led=None): s.store,s.X,s.led=store,X,led if led is not None else []
    def quantity(s,W,n,rows,tol,sec):
        """-> formulas for u = a(x) + b(y), best first, read from the curves of a web"""
        side=[]
        for c in n["parts"]:
            o=[]; k=rows[np.argsort(W.arg(c,rows))]; k=k[np.linspace(0,len(k)-1,min(300,len(k))).astype(int)]; y=W.B(c,W.arg(c,k))@c["w"]
            for a in ([Raw(c["of"][0])] if isinstance(c["of"],tuple) else s.quantity(W,c["of"],rows,tol,sec)[:2]):
                x=value(s.X[k],str(a))
                if not np.all(np.isfinite(x)) or np.std(x)==0: continue
                r,how=s.store.read(x,y,min(1e-4,max(tol,30*W.doubt(c,k)/(np.var(y)+1e-300))),wide=False,sec=sec,led=s.led,rough=1e-7); o+=[Piece(drop(e),a,cv) for _,e,cv in r]
            side.append(o)
        return [Sum(a,b) for i,a in enumerate(side[0][:3]) for j,b in enumerate(side[1][:3])]
def understand(X,Y,names,store,sec=20.,seed=0,led=None,log=None,exact=1e-12,deep=2):
    """-> dict(e, text, hidden, pieces, how, cpu). exact: how well the hidden rows must be foretold for the law to be believed as it stands. deep 0: only what the slopes say; 1: hold quantities still; 2: look again with other eyes, then search"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); best=None; led=[] if led is None else led; d=X.shape[1]
    for k in range(3 if deep>1 else 1):
        r=once(X,Y,names,store,sec if deep<2 else min(left(),.45*sec),seed+k,led,log,exact,min(deep,1))
        if best is None or r["hidden"]<best["hidden"]: best=r
        if best["exact"] or left()<.4*sec or d==1: break
    if deep>1 and not best["exact"] and left()>1:
        n=len(X); o=np.random.default_rng(seed).permutation(n); tr,hi=o[:int(.8*n)],o[int(.8*n):]; judge=lambda e:(lambda p:nmse(p,Y[hi]) if np.all(np.isfinite(p)) else 1e9)(value(X[hi],e))
        for k,N in sorted(best["ends"],key=lambda s:(s[0],-len(s[1].how)))[:1]: # a law of two or three quantities, sought on as few as were left
            if 2<=k<=3.5:
                t1=time.process_time(); c=store.surface(N.U[tr],N.A[tr],1e-9 if exact<1e-9 else 3*exact,sec=min(6.,left()*.5),seed=seed); led.append(("surface found" if c else "surface unnamed",0.,time.process_time()-t1))
                for v,e,_ in c:
                    p=Over(e,[Raw(q) for q in N.V]); f,e=refit(p,N.wrap,X[tr[:400]],Y[tr[:400]],200); v=judge(e)
                    if v<best["hidden"]: best=dict(best,e=e,hidden=v,text=say(e,names),pieces=p,how=N.how+[("surface",)],exact=v<exact)
                    if v<exact: break
        if not best["exact"] and left()>2: # the old way: search over everything at once
            from neumann2 import solve; t1=time.process_time(); sx=np.sqrt(np.mean(X[tr]**2,0))+1e-300; r=solve(X[tr],Y[tr],names,None,left(),seed,log=lambda s:None); e=" ".join(f"{t} {float(1/sx[int(t[1:])])!r} *" if t[0]=="x" and t[1:].isdigit() else t for t in r["e"].split())+f" {float(np.std(Y[tr]))!r} *"; f,e=fit(X[tr[:400]],Y[tr[:400]],e,100); v=judge(e); led.append(("searched",0.,time.process_time()-t1))
            if v<best["hidden"]: best=dict(best,e=e,hidden=v,text=say(e,names),pieces=None,how=[("searched",)],exact=v<exact)
    best["cpu"]=time.process_time()-t0; return best
def once(X,Y,names,store,sec,seed,led,log,exact,deep):
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); say_=log; log=log or (lambda s:None); r=np.random.default_rng(seed); n,d=X.shape; o=r.permutation(n); cut=int(.8*n); tr,hi=o[:cut],o[cut:]; few=tr[:400]; led=led if led is not None else []; best=[np.inf,None,None,[]]; tried=0; tops=[]
    def judge(e): p=value(X[hi],e); return nmse(p,Y[hi]) if np.all(np.isfinite(p)) else 1e9
    def offer(p,wrap,how,its=120):
        nonlocal tried; tried+=1; f,e=refit(p,wrap,X[few],Y[few],its); v=judge(e)
        if exact<v<1e-5: f,e=refit(p,wrap,X[few],Y[few],600); v=min(v,judge(e)) # near: give it time to settle
        if v<best[0]: best[:]=[v,e,p,how]
        tops.append((v,e,p)); log(f"      tried: hidden {v:.0e}  {say(e,names)[:150]}") if VERBOSE else None; return v<exact
    def done(): e=thin(X[few],Y[few],best[1]) if best[1] else None; v=judge(e) if e else np.inf; e,v=(e,v) if v<=max(exact,2*best[0]) else (best[1],best[0]); return dict(e=e,hidden=v,text=say(e,names) if e else None,pieces=best[2],how=best[3],cpu=time.process_time()-t0,exact=v<exact,led=led,tried=tried,tops=sorted(tops,key=lambda t:t[0])[:4])
    if np.all(X>0) and (np.all(Y>0) or np.all(Y<0)): # a mere product of powers is seen without looking
        A=np.c_[np.ones(cut),np.log(X[tr])]; b=np.linalg.lstsq(A,np.log(np.abs(Y[tr])),rcond=None)[0]
        if np.std(A@b-np.log(np.abs(Y[tr])))<max(1e-7,math.sqrt(exact)*.1): e=times([simple(v,max(1e-5,math.sqrt(exact)),12) or float(v) for v in b[1:]],[f"x{j}" for j in range(d)]); offer(Raw(f"1.0 {float(np.sign(Y[0])*np.exp(b[0]))!r} *"),lambda q:f"{q} {e} *",[("powers",)]); 
        if best[0]<exact: return done()
    def look(N): # look, now only at what is left
        N.look=G=Look(N.U[tr],N.A[tr],N.U[hi],N.A[hi],seed=seed,mixed=N.d<=3); lo,hq=np.quantile(N.U,.06,0),np.quantile(N.U,.94,0); N.u=N.U[np.all((N.U>=lo)&(N.U<=hq),1)][:400]; N.a,N.g=G(N.u),G.slopes(N.u); return G
    def look1(N): # the first look; when it is rough, let it choose its own axes
        G=look(N)
        if G.v>1e-7:
            T=turned(G,N.U[tr],N.A[tr],N.U[hi],N.A[hi],seed=seed,log=log)
            if T is not G: T.v=max(min(T.v,T.e**2*9),T.e**2); N.look=T; N.a,N.g=T(N.u),T.slopes(N.u); return T
        return G
    root=Node([f"x{j}" for j in range(d)],X,Y,None,None,None,lambda e:e) if d>1 else Node(["x0"],X,Y,X[:400],Y[:400],np.ones((min(n,400),1)),lambda e:e); F=look1(root) if d>1 else None; log(f"  looked: hidden rows foretold to {F.v if F else 0:.0e}   ({time.process_time()-t0:.2f} s)"); fv=F.v if F else 1e-20
    if F and exact>1e-9: g=np.abs(Y-F(X)); g=g<8*np.median(g)+1e-12*np.std(Y); tr,hi=tr[g[tr]],hi[g[hi]]; few=tr[:400] # a rough table may hold a few rows that are simply wrong
    seen=set(); R=Reader(store,X,led); ends=[]; root.first=[]; root.err=fv**.5
    def curve(N,V): # one quantity is left
        q=N.U[:,0]; rough=any("~" in h[0] for h in N.how); sharp=exact<1e-9 and not rough
        if sharp and any("stand" in h[0] for h in N.how) and where(V.split()): # its numbers are only roughly known: the answer has to become a function of it
            V,miss,_,_=settle(X[few],N.A[few],V,value,where,anycurve())
            if miss>1e-13: return False
            q=value(X,V)
        f=isfunction(q[tr],N.A[tr]) if np.all(np.isfinite(q)) else 9.
        if f>(3e-4 if sharp else max(.02,3*N.err)): return False
        c,how=store.read(q[tr],N.A[tr],1e-11 if sharp else 1e-4 if exact<1e-9 else 3*exact,sec=min(3.,left()*.4) if deep and (f<3e-5 or not sharp) else 0.,led=led)
        for v,e,cv in c:
            if offer(Piece(e,Raw(V),cv),N.wrap,N.how+[(how,)]): return True
        ends.append((1,N)); return None if f<2e-3 else False
    def web(N): # two curves in a third, all without names yet
        W=Web(N,tr[:1200],hi,K=19 if len(tr)>400 else 11); log(f"    seen shape, learned as a web of curves: hidden rows {W.v:.0e}, own {W.f:.0e}")
        if W.f>(1e-8 if exact<1e-9 else 30*exact): return False
        tol=max(W.f,1e-13)
        for u in R.quantity(W,W.root,tr[:600],tol,min(1.5,left()*.2) if deep else 0.)[:6]:
            t1=time.process_time(); ref=[]; e0=" ".join(u.flat(ref)); e1,miss,_,_=settle(X[few],N.A[few],e0,value,where,anycurve()); led.append(("settled",0.,time.process_time()-t1)); log(f"      stand-in {say(e0,names)[:110]}: the answer is a function of it to {miss:.0e}") if VERBOSE else None
            if miss>(max(1e-15,min(30*W.f,1e-7)) if exact<1e-9 else 30*exact): continue
            for (h,j),i in list(zip(ref,[i for i,z in enumerate(e0.split()) if num.match(z)])): h[j]=e1.split()[i]
            q=value(X,e1); c,how=store.read(q[tr],N.A[tr],max(1e3*miss,1e-11) if exact<1e-9 else max(30*miss,3*exact),sec=min(2.,left()*.3) if deep else 0.,led=led)
            for v,e,cv in c:
                if offer(Piece(e,u,cv),N.wrap,N.how+[(how,)]): return True
        return None if W.f<1e-12 else False
    def sub(H,y,V): # a number of a held curve as a law of what was held -> pieces, best first
        ok=np.isfinite(y); H,y=H[ok],y[ok]; 
        if len(y)<12: return []
        if np.std(y)<1e-4*abs(np.mean(y)): return [Raw(f"1.0 {float(np.mean(y))!r} *")]
        if H.shape[1]==1:
            q=H[:,0]; f=isfunction(q,y); o=[]
            if f>.05: return []
            for tol in (1e-4,1e-6,1e-9): # how exact these numbers are is not known: plain laws that fit roughly and closer ones that fit better are both worth a try
                if tol<f*f*1e-2: continue
                o+=[Piece(e,Raw(V[0]),cv) for _,e,cv in store.read(q,y,tol,sec=.7 if tol==1e-4 and deep else 0.,led=led)[0][:2] if not any(len(e.split())==len(p.h) and all(a==b or num.match(a) and num.match(b) for a,b in zip(e.split(),p.h)) for p in o)]
            return sorted(o,key=lambda p:len(p.h))[:4]
        z=understand(H,y,[f"q{k}" for k in range(H.shape[1])],store,sec=min(4.,left()*.3),seed=seed,led=led,exact=1e-7,deep=1 if deep else 0); return [Over(e,[Raw(v) for v in V]) for v,e,_ in z["tops"] if v<1e-3][:2]
    def go(N,depth=0):
        """True: solved. None: this way of seeing is right, but it could not be finished. False: nothing"""
        if left()<.05*sec or depth>8: return False
        key=(tuple(str(v) if isinstance(v,str) else str(v[1])+str(v[4]) for v in N.V),N.wrap("1.0"),N.look is not None)
        if key in seen: return False
        seen.add(key); clear=all(isinstance(v,str) for v in N.V)
        if N.d==0: c=np.median(N.A); return np.std(N.A[tr])<.02*abs(c) and offer(Raw(f"1.0 {float(c)!r} *"),N.wrap,N.how)
        if N.d==1 and clear and depth: return curve(N,N.V[0])
        if N.d==1 and not clear: return web(N)
        tol=max(1.5e-3,min(20*N.err,.02)); U=units(N,tol) if np.all(N.U!=0) else []
        if depth==0:
            for M in U[:3]:
                k=store.recall(M.lat,X,Y,few,hi,exact,led)
                if k: k[2]["held"]+=1; best[:]=[k[0],k[1],None,M.how+[("law known",k[2]["seen"][0])]]; return True
            root.first=U
        if N.d==1: U=U or []; z=curve(N,N.V[0]); 
        else: z=False
        if z: return True
        for ways in (lambda:pairs(N,min(.12,max(.01,40*N.err))) if N.err>1e-4 and N.d>2 else [],lambda:[M for M in shifts(N,max(1e-3,min(15*N.err,.02))) if M.how[-1][0]=="shift"][:2] if N.d>1 else [],lambda:U[:3],lambda:peel(N,max(1e-3,min(3*N.err,.01)))[:2],lambda:[join(N,o_) for o_ in standins(N,max(3e-3,min(10*N.err,.02)))[:2]] if N.d>1 else [],lambda:[M for M in shifts(N,max(1e-3,min(15*N.err,.02))) if M.how[-1][0]!="shift"][:1] if N.d>1 else []):
            for M in ways():
                M.err=N.err; z=go(M,depth+1)
                if z is not False: return z
        if N.d==1 or not clear: return False
        right=False
        if N.look is None: # fewer quantities than when it was looked at: look again, only at them
            G=look(N); e0,N.err=N.err,G.v**.5; log(f"  looked again at {N.d}: {G.v:.0e}   ({time.process_time()-t0:.2f} s)")
            if G.v>max(30*e0**2,1e-7): ends.append((N.d+.5,N)); return False
            seen.discard(key[:2]+(True,)); return go(N,depth)
        if not U and deep and G_ok(N) and still(N,X,tr[:900],store,left,led,offer,sub,log,seed): return True
        if not U: ends.append((N.d,N)); return None if depth else False
        return False
    def G_ok(N): return N.look.v<1e-4
    ok=go(root)
    out=done(); out["ends"]=ends; out["look"]=F; out["root"]=root; return out
def remember(r,X,names,store,frm):
    """what was understood is kept: the pieces as curves, the law under the pattern of its units"""
    if not r["exact"]: return []
    kept=[]
    def walk(p):
        if isinstance(p,Sum): walk(p.a); walk(p.b); return
        if isinstance(p,Over): [walk(v) for v in p.V]; return
        if isinstance(p,Raw) or p is None: return
        q=value(X,str(p.arg)); kept.append(store.learn(" ".join(p.h),p.curve,float(np.quantile(q,.02)),float(np.quantile(q,.98)),frm,r["cpu"])); walk(p.arg)
    walk(r["pieces"]); U=getattr(r.get("root"),"first",[]) if r.get("root") is not None else []; 
    if U and not any(h[0]=="law known" for h in r["how"]): kept.append(store.keep(r["e"],U[0],X,frm,r["cpu"]))
    store.log.append(dict(frm=frm,cpu=round(r["cpu"],3),how=[h[0] for h in r["how"]])); return kept
