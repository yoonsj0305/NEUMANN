"""One relation, from what was seen to a law: take it apart (eye), know the pieces or look for them (store), put them together again, and let hidden rows judge the whole.
Several ways of taking apart may fit the slopes; only the one whose law foretells what it did not see is believed."""
import re,time
from store import *
from words import foretold,remains,dress,taken,spoken,bent,goeson
VERBOSE=bool(os.environ.get("VERBOSE")); 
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
def natural(e,X):
    """the same formula said plainly: sums of sizes under exp become products of powers, powers of powers one power, and whole powers keep the sign of what they act on, so that the formula also holds on the other side of zero"""
    plain_=lambda p:round(2*p)/2 if abs(p-round(2*p)/2)<1e-7*max(1,abs(p)) else p; sign=lambda n:(lambda v:1 if np.all(v>0) else -1 if np.all(v<0) else 0)(value(X,post(n)))
    def base(n): # one thing that is not a product: taken positive where it has one sign
        g=sign(n); return (1.,{post(n):1.}) if g>=0 else (-1.,{post(neg(n)):1.})
    def neg(n): return float(-n) if isinstance(n,float) else ("+",neg(n[1]),neg(n[2])) if n[0]=="+" else ("*",n[1],-n[2]) if n[0]=="*" and isinstance(n[2],float) else ("*",n,-1.)
    def raised(c,P,p): return abs(c)**p*(1 if c>0 or p!=round(p) or p%2==0 else -1),{k:v*p for k,v in P.items()}
    def fac(n):
        if isinstance(n,float): return n,{}
        if isinstance(n,str): return base(n)
        o=n[0]
        if o=="*": (a,P),(b,Q)=fac(n[1]),fac(n[2]); P=dict(P); [P.__setitem__(k,P.get(k,0)+v) for k,v in Q.items()]; return a*b,P
        if o in("inv","sq","cube"): return raised(*fac(n[1]),dict(inv=-1.,sq=2.,cube=3.)[o])
        if o in("sqrt","abs") or o=="^" and isinstance(n[2],float):
            p=dict(sqrt=.5,abs=1.).get(o) or plain_(n[2]); g=sign(n[1]); 
            if g or p%2==0: c,P=fac(n[1]); q=raised(c,P,p); return abs(q[0]),q[1]
            return 1.,{post(("abs",go(n[1]))):p}
        if o=="exp":
            k,L=lin(n[1]); c,P=math.exp(k) if abs(k)<600 else 1.,{}; rest=[("*",("exp",0),k)] if abs(k)>=600 else []
            for w,m in L:
                if m[0]=="log" and sign(m[1]): d,Q=raised(*fac(m[1]),w); c*=abs(d); [P.__setitem__(z,P.get(z,0)+v) for z,v in Q.items()]
                else: rest.append((w,m))
            if rest: r=None; 
            for w,m in rest: r=("*",go(m),w) if r is None else ("+",r,("*",go(m),w))
            if rest: P[post(("exp",r))]=1.
            return c,P
        return base(tuple([o]+[go(z) for z in n[1:]]))
    def lin(n): # a sum as numbers times things
        if isinstance(n,float): return n,[]
        if n[0]=="+": (a,L),(b,M)=lin(n[1]),lin(n[2]); return a+b,L+M
        if n[0]=="*":
            for i,j in((1,2),(2,1)):
                if isinstance(n[j],float): k,L=lin(n[i]); return k*n[j],[(w*n[j],m) for w,m in L]
        return 0.,[(1.,n)]
    def go(n):
        if isinstance(n,(float,str)): return n
        if n[0]=="+":
            a,b=go(n[1]),go(n[2])
            return a+b if isinstance(a,float) and isinstance(b,float) else a if b==0. else b if a==0. else ("+",a,b)
        c,P=fac(n); o=None
        for k,p in P.items():
            p=plain_(p); t=tree(k)
            if p==0: continue
            t=t if p==1 else (dict([(-1.,"inv"),(2.,"sq"),(3.,"cube"),(.5,"sqrt")]).get(p),t) if p in(-1.,2.,3.,.5) else ("inv",("sq",t)) if p==-2 else ("inv",("sqrt",t)) if p==-.5 else ("^",t,float(p)); o=t if o is None else ("*",o,t)
        return float(c) if o is None else o if abs(c-1)<1e-9 else ("*",o,float(c))
    try: n=post(go(tree(e))); v,w=value(X,n),value(X,e); return n if np.all(np.isfinite(v)) and nmse(v,w)<1e-20 and len(n.split())<=len(e.split())+4 else e
    except (ValueError,OverflowError,ZeroDivisionError,TypeError,IndexError): return e
def asproduct(e,X):
    """k + a log f + b log g -> f g^(b/a), if that is what it is"""
    def lin(n):
        if isinstance(n,float): return []
        if n[0]=="+": a,b=lin(n[1]),lin(n[2]); return None if a is None or b is None else a+b
        if n[0]=="*" and isinstance(n[2],float) or n[0]=="*" and isinstance(n[1],float): c,m=(n[2],n[1]) if isinstance(n[2],float) else (n[1],n[2]); a=lin(m); return None if a is None else [(w*c,z) for w,z in a]
        return [(1.,n[1])] if n[0]=="log" else None
    L=lin(tree(e))
    if not L or len(L)<2: return None
    k=L[0][0]; t=[]
    for w,f in L: p=w/k; r=simple(p,1e-3); f=post(f); t+=[f"{f} abs" if np.any(value(X,f)<0) else f]+([] if r==1 else [repr(float(r if r else p)),"^"])+(["*"] if len(t) else [])
    return natural(" ".join(t),X)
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
def numbers(e,free,xs,cs,start=None,ws=None,warm=None):
    """the same curve seen at many places: its free numbers at each -> (numbers, misses)"""
    t=e.split(); K=[k for k,z in enumerate(t) if num.match(z)]; fixed=[k for k in K if k not in free]; h=t[:]
    for m,k in enumerate(fixed): h[k]=f"x{1+m}"
    T,miss=[],[]; fx=np.array([float(t[k]) for k in fixed]); old=[]
    for i,(x,c) in enumerate(zip(xs,cs)):
        if len(x)<len(free)+2: T.append([np.nan]*len(free)); miss.append(np.nan); continue
        Z=np.c_[x,np.tile(fx,(len(x),1))]; best=None
        for th in [warm[i]] if warm is not None and np.all(np.isfinite(warm[i])) else ([start] if start is not None else [])+old[-1:]+[[float(t[k]) for k in free]]:
            u=h[:]
            for k,v in zip(free,th): u[k]=repr(float(v))
            f,g=fit(Z,c," ".join(u),80,None if ws is None else ws[i]); g=g.split()
            if len(g)==len(u) and np.isfinite(f) and (best is None or f<best[0]): best=(f,[float(g[k]) for k in free])
            if best and best[0]<1e-3*np.var(c): break
        if best is None: T.append([np.nan]*len(free)); miss.append(np.nan); continue
        T.append(best[1]); miss.append(math.sqrt(max(best[0],0))); old.append(best[1])
    T=np.array(T,float); I=np.flatnonzero(np.isfinite(T).all(1)) if len(T) else []; m=len(free)
    if len(I)>2 and 0<m<5: # the same curve may be said with some of its numbers turned round: then all places say it the same way
        def at(i,th): u=t[:]; [u.__setitem__(k,repr(float(v))) for k,v in zip(free,th)]; return value(xs[i]," ".join(u))
        for S in (q for n in range(1,m+1) for q in itertools.combinations(range(m),n)):
            g=np.where(np.isin(np.arange(m),S),-1.,1.); j=S[int(np.argmax(np.median(np.abs(T[I][:,S]),0)))]; w=np.sign(T[I,j]); 
            if np.all(w==w[0]): continue
            if all((lambda p,q:np.all(np.isfinite(p)) and np.abs(p-q).max()<1e-9*np.abs(p).max())(at(i,T[i]),at(i,T[i]*g)) for i in I[:3]): k=I[w!=(1. if (w>0).mean()>=.5 else -1.)]; T[k]=T[k]*g
    return T,np.array(miss)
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
            for z in ([pv] if pv is not None and pv!=md else [])+[md,float(e.split()[fr[k]])]: # its usual value, or the one where it was seen best
                t=e.split(); t[fr[k]]=repr(float(z)); e2=" ".join(t); T2,m2=numbers(e2,f2,xs,cs); m2=m2/rel
                if np.nanmedian(m2)<max(2*np.nanmedian(ms),2*eG): go=True; break
            if go: e,fr,T,ms=e2,f2,T2,m2; break
    t=e.split()
    if t[-2:]==["0.0","+"] and len(t)-2 not in fr: t=t[:-2]; e=" ".join(t) # nothing added is nothing said
    if d>2 and t[0]=="x0" and t[2:4]==["+","abs"] and t[5:6]==["^"] and t[7:]==["*"] and float(t[6])>0: # (a x + b)^p says it more simply than c (x + a)^p
        a_,p_,c_=float(t[1]),float(t[4]),float(t[6]); s_=c_**(1/p_); sg=1. if xs[0][0,0]+a_>0 else -1.; e=f"x0 {sg*s_!r} * {sg*s_*a_!r} + {p_!r} ^"; fr=[k for k in apart(e,xs[0]) if k<5]; T,ms=numbers(e,fr,xs,cs); ms=ms/rel
        if fr==[1,3]: T=T*np.where(T@np.array([np.median(xs[0]),1.])<0,-1.,1.)[:,None]
    return e,fr,T,ms
def follow(e,fr,x,y,A,yT,T,frames=(None,(1,3e-2),(-1,3e-2),(1,1e-3),(-1,1e-3)),Ks=(4,7,11,16,24,34)):
    """every changing number of a curve becomes itself some curve of the quantity held, fitted to the rows themselves: what was only roughly seen in the look becomes exact -> (misses, values of the numbers at the rows, how far off each may be)"""
    t=e.split(); h=[f"x{1+fr.index(k)}" if k in fr else z for k,z in enumerate(t)]; f_=" ".join(h); m=len(fr); A0=A; w_=1/(np.abs(A)+np.median(np.abs(A))+1e-300); w_=w_/np.sqrt(np.mean(w_**2)) if np.abs(A).max()>12*np.median(np.abs(A)) else np.ones(len(A)); A=A*w_; vy=np.var(A)+1e-300; best=None; C=np.polynomial.chebyshev.chebvander; at=lambda th:value(np.c_[x,th]," ".join(h))*w_; lo,r=y.min(),np.ptp(y); pos=lo>0 and y.max()/lo>3
    for d in frames:
        z=lambda q:(np.log(q) if pos else q) if d is None else np.log(q-lo+r*d[1]) if d[0]>0 else np.log(lo+r-q+r*d[1]); a,b=z(y).min(),z(y).max(); S=lambda q,K:C(np.clip(2*(z(np.clip(q,lo,lo+r))-a)/(b-a)-1,-1,1),K-1); W=None
        for K in Ks:
            B=S(y,K)
            if W is None:
                BT=S(yT,K); w=np.ones(len(yT)); W=np.zeros((K,m))
                for j in range(m):
                    for _ in range(8): W[:,j]=np.linalg.lstsq(BT*w[:,None],T[:,j]*w,rcond=None)[0]; q=np.abs(T[:,j]-BT@W[:,j]); w=1/np.sqrt(1+(q/(1.5*np.median(q)+1e-300))**2)
            else: W=np.r_[W,np.zeros((K-len(W),m))]
            p=at(B@W)
            if not np.all(np.isfinite(p)): break
            R=A-p; f=np.mean(R*R)/vy; mu=1e-3; slow=0
            for it in range(60):
                th=B@W; J=[]
                for j in range(m): q=th.copy(); hj=1e-6*(np.abs(q[:,j])+np.abs(q[:,j]).mean()*.1+1e-12); q[:,j]+=hj; J.append(np.nan_to_num((at(q)-p)/hj)[:,None]*B)
                J=np.concatenate(J,1); G=J.T@J; g=J.T@R; ok=False
                for _ in range(8):
                    st=np.linalg.solve(G+np.diag(mu*np.diag(G)+1e-13*np.trace(G)/len(G)+1e-300),g).reshape(m,K).T; p2=at(B@(W+st)); f2=np.mean((A-p2)**2)/vy if np.all(np.isfinite(p2)) else np.inf
                    if f2<f: ok=True; break
                    mu*=6
                if not ok: break
                W=W+st; slow=slow+1 if f2>.8*f else 0; p,R,f=p2,A-p2,f2; mu=max(mu/8,1e-15)
                if slow>4 or f<1e-23: break
            if best is None or f<best[0]: best=(f,B@W,J,K,B)
            if f<1e-20 or f>1e-2 or K>=16 and f>1e-6: break
        if best and best[0]<1e-16: break
    if best is None: return 9.,None,None
    f,th,J,K,B=best; l,V=np.linalg.eigh(J.T@J);  g=l>1e-13*l[-1]; Cv=(V[:,g]/l[g])@V[:,g].T*(f*vy+1e-300); return f,th,[np.einsum("ij,jk,ik->i",B,Cv[j*K:(j+1)*K,j*K:(j+1)*K],B) for j in range(m)]
def still(N,X,rows,every,store,left,led,offer,sub,log,seed=0):
    """hold all quantities but one still and a curve is left; its numbers are laws of the quantities that were held. The held values come from the look, so nothing new has to be measured"""
    G,F=N.look,N.look.F; d=N.d; off=lambda c:min(G.off,G.rel*float(np.median(np.abs(c))))+1e-14*np.std(N.A); r=np.random.default_rng(seed); U=N.U[rows]; near=lambda P:(lambda A:np.concatenate([((a**2).sum(1)[:,None]+(F.Z**2).sum(1)[None]-2*a@F.Z.T).min(1) for a in np.array_split(A,max(1,len(A)//2000))]))((F.U(P)-F.m)/F.s*F.l)<.7
    mid=np.median(U,0); sc=np.std(U,0)+1e-300; o=np.argsort((((U-mid)/sc)**2).sum(1)); inn=np.all((U>=np.quantile(U,.05,0))&(U<=np.quantile(U,.95,0)),1) if d>2 else np.ones(len(U),bool); o=o[inn[o]] if inn.sum()>150 else o; pl=np.r_[o[:1],r.choice(o[1:],min(50 if d==2 else 220,len(o)-1),replace=False)]; pl=pl[np.argsort((((U[pl]-U[o[0]])/sc)**2).sum(1))]; cases=[]; unknown=[]; tolerance=lambda z,e:max((6*e)**2/(np.var(z)+1e-300),1e-11)
    for i in range(d):
        rest=[j for j in range(d) if j!=i]; q=np.quantile(U[:,i],np.linspace(.03,.97,30)); P=np.repeat(U[pl],len(q),0); P[:,i]=np.tile(q,len(pl)); ok=near(P).reshape(len(pl),-1); C=G(P).reshape(len(pl),-1); xs=[q[k][:,None] for k in ok]; cs=[c[k] for c,k in zip(C,ok)]
        if ok[0].sum()<12: continue
        a,b=xs[0][0,0],xs[0][-1,0]; xd=np.linspace(a,b,160) if a<=0 or b<4*a else np.geomspace(a,b,160); P=np.repeat(U[pl[:1]],160,0); P[:,i]=xd; cd=G(P); eG=off(cd); t=time.process_time(); c=store.recognise(xd,cd,tolerance(cd,eG),top=6) # the first one closely
        if cd.min()>0 or cd.max()<0: # its square, or what it is when turned over, may be the plainer curve: (a h + b)^q
            for k in (2.,-1.,-2.): z=np.abs(cd)**k; c+=[(v,f"{e} {1/k!r} ^"+(" -1.0 *" if cd[0]<0 else ""),n) for v,e,n in store.recognise(xd,z,tolerance(z,eG*k*np.median(np.abs(z/cd))),wide=False,top=2)]
        rel=np.array([off(c_)/eG if len(c_) else 1. for c_ in cs]); g=[(z,cv) for z,cv in ((goalong(e,xs,cs,eG,rel,d),cv) for _,e,cv in c) if z]; led.append(("known" if c else "unnamed",time.process_time()-t,0.)); cases+=[(z,i,rest,eG) for z,_ in g]
        if not g: unknown.append((i,rest,xs,cs,xd,cd,eG,rel))
    def rowsay(e,fr,i,rest,yT,T,quick=False): # the rows themselves say how the numbers change with the one quantity held
        t=e.split(); q_=rows[:500]; y=N.U[q_,rest[0]]; t1=time.process_time(); f,th,du=follow(e,fr,N.U[q_,i],y,N.A[q_],yT,T,**(dict(frames=(None,),Ks=(4,7)) if quick else {})); led.append(("followed",0.,time.process_time()-t1))
        if quick: return f
        if f>1e-6 and len(fr)>1: # too many numbers move, and they get in each other's way: hold one of them, the one that changes least
            for k_ in sorted(range(len(fr)),key=lambda k_:np.nanstd(T[:,k_])/(abs(np.nanmedian(T[:,k_]))+1e-2))[:2]:
                md=float(t[fr[k_]]); pv=simple(md,.03*max(abs(md),.05),2); u=t[:]; u[fr[k_]]=repr(float(pv if pv is not None else md)); f2_=[z for z in fr if z!=fr[k_]]
                if left()<.5: break
                g_,th2,du2=follow(" ".join(u),f2_,N.U[q_,i],y,N.A[q_],yT,np.delete(T,k_,1))
                if g_<.01*f: t,e,fr,f,th,du=u," ".join(u),f2_,g_,th2,du2; break
        if 1e-20<f<1e-3: # a few rows may carry far larger errors than the others: they do not decide
            h_=[f"x{1+fr.index(k_)}" if k_ in fr else z for k_,z in enumerate(t)]; R_=np.abs(value(np.c_[N.U[q_,i],th]," ".join(h_))-N.A[q_]); g_=R_<30*np.median(R_)+1e-15*np.std(N.A[q_])
            if .8<g_.mean()<1: q_=q_[g_]; y=y[g_]; f,th,du=follow(e,fr,N.U[q_,i],y,N.A[q_],y,th[g_])
        k=0
        while k<len(fr) and len(fr)>1 and f<1e-3 and left()>.5: # a number that hardly changes is a plain one, or the same everywhere
            c_=th[:,k]; md=float(np.median(c_)); w_=np.median(np.abs(c_-md)); pv=simple(md,.08*max(abs(md),.05),2); hit=False
            for v in ([pv] if pv is not None and w_<.1*max(abs(md),.05) else [])+([md] if w_<.02*abs(md) else []):
                u=t[:]; u[fr[k]]=repr(float(v)); f2_=[z for z in fr if z!=fr[k]]; g_,th2,du2=follow(" ".join(u),f2_,N.U[q_,i],y,N.A[q_],y,np.delete(th,k,1))
                if g_<max(3*f,1e-18): t,fr,f,th,du,hit=u,f2_,g_,th2,du2,True; break
            k=0 if hit else k+1
        log(f"      its numbers followed along the rows: {say(' '.join(t),['x'])[:60]}, {len(fr)} change, missed by {f:.0e}")
        if f>1e-9: return False
        for coin in (False,True) if f<1e-12 else (False,):
            if coin: # nothing known says it: then the curves themselves are kept, over the widest range the rows allow
                w_=every[np.argsort(N.U[every,rest[0]])]; q2=np.unique(np.r_[q_,w_[:12],w_[-12:]]); y2=N.U[q2,rest[0]]; g_,th2,du2=follow(" ".join(t),fr,N.U[q2,i],y2,N.A[q2],y,th)
                if g_<1e-12: y,th,du=y2,th2,du2
            o=np.argsort(y); outs=[]
            for j in range(len(fr)):
                w_=o[du[j][o]<=max(20*np.median(du[j]),1e-13*np.var(th[:,j]))]; w_=w_ if len(w_)>.5*len(o) else o; c_=th[:,j]; vc=np.var(c_[w_])+1e-300 # where the rows do not say it, it is not read
                if vc<1e-12*np.mean(c_)**2: outs.append([Raw(f"1.0 {float(np.mean(c_))!r} *")]); continue
                r_,how=store.read(y[w_],c_[w_],min(1e-5,max(30*float(np.mean(du[j][w_]))/vc,1e-11)),sec=min(1.,left()*.2),led=led,rough=1e-5,coin=coin); outs.append([Piece(e_,Raw(N.V[rest[0]]),cv_) for _,e_,cv_ in r_])
                if VERBOSE: log(f"        number {j}: {how} {[(float(f'{v_:.0e}'),say(e_,['x'])[:50]) for v_,e_,_ in r_[:4]]} doubt {30*float(np.mean(du[j][w_]))/vc:.0e}, {len(w_)} rows")
                if not r_: break
            if any(not z_ for z_ in outs): continue
            u=t[:]
            for m,k in enumerate(fr): u[k]=f"x{1+m}"
            for w in sorted(itertools.product(*[p[:3]+[q for q in p[3:] if store.fresh(q.curve)] for p in outs]),key=lambda w:(any(store.fresh(getattr(p,"curve",None)) for p in w),sum(len(str(p)) for p in w)))[:10 if coin else 8]:
                if offer(Over(" ".join(u),[Raw(N.V[i])]+[again_(q) for q in w]),N.wrap,N.how+[("held still",)]): return True
        return False
    def finish(z,i,rest,eG):
        e,fr,T,ms=z; good=np.isfinite(ms)&(ms<20*eG); H=U[pl][:,rest][good]; t=e.split(); parts=[]; tail=2 if t[-1]=="*" and num.match(t[-2]) else 4 if len(t)>5 and t[-1]=="+" and num.match(t[-2]) and t[-3]=="*" and num.match(t[-4]) else 0; log(f"    held still but x{i}: {say(e,['x'])[:70]}   {len(fr)} numbers go along")
        if d==2 and rowsay(e,fr,i,rest,H[:,0],T[good]): return True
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
    def allrows(): # the look may be too rough to compare many places: a curve seen at one place is tried on all rows, its numbers free to change
        F_={}
        for i in range(2):
            h=1-i; q=np.quantile(U[:,i],np.linspace(.04,.96,160)); xd=np.unique(np.linspace(q[0],q[-1],160) if q[0]<=0 or q[-1]<4*q[0] else np.geomspace(q[0],q[-1],160))
            for b in (.5,.2,.8):
                P=np.empty((len(xd),2)); P[:,i]=xd; P[:,h]=np.quantile(U[:,h],b); k=near(P)
                if k.sum()<40 or left()<1: continue
                cd=G(P[k]); 
                for _,e,_ in store.recognise(xd[k],cd,min(.01,tolerance(cd,3*max(off(cd),.5*G.off))),top=6):
                    fr=apart(e,xd[k][:,None]); sk=(i," ".join("#" if num.match(z) else z for z in e.split()))
                    if 0<len(fr)<5 and sk not in F_: F_[sk]=(len(e.split()),e,fr,i,[h],b)
        done=[]
        for _,e,fr,i,rest,b in sorted(F_.values(),key=lambda z:(len(z[2]),z[0]))[:14]:
            if left()<1: break
            T0=np.tile([float(e.split()[k]) for k in fr],(9,1)); yT=np.quantile(U[:,rest[0]],np.linspace(.05,.95,9)); done.append((rowsay(e,fr,i,rest,yT,T0,True),e,fr,i,rest,yT,T0))
            if done[-1][0]<1e-7: break
        if VERBOSE: log(f"    tried on all rows: {[(chr(48+z[3])+chr(58)+say(z[1],[chr(120)])[:40],float(f"{z[0]:.0e}")) for z in sorted(done,key=lambda z:z[0])[:5]]}")
        for f,e,fr,i,rest,yT,T0 in sorted(done,key=lambda z:z[0])[:2]:
            if VERBOSE: log(f"    tried on all rows: {say(e,['x'])[:70]} missed by {f:.0e}")
            if f<1e-2 and rowsay(e,fr,i,rest,yT,T0): return True
        return False
    rough=d==2 and G.v>1e-6
    if rough and allrows(): return True
    had=set()
    for z,i,rest,eG in sorted(cases,key=lambda c:(len(c[0][1]),len(c[0][0].split())))[:8]: # the fewer numbers have to change, the better it was seen
        k=(i,len(z[1])," ".join(q for q in z[0].split() if not num.match(q)))
        if left()<1 or k in had: continue
        had.add(k)
        if finish(z,i,rest,eG): return True
    if d==2 and not rough and allrows(): return True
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
                r,how=s.store.read(x,y,min(1e-4,max(tol,30*W.doubt(c,k)/(np.var(y)+1e-300))),wide=False,sec=sec,led=s.led,rough=1e-7,coin=W.f<1e-10)
                if how!="plain": # what adds up may be the size of something: then the thing itself is asked for
                    m,d_=float(np.mean(y)),float(np.std(y))+1e-300; q,h_=s.store.read(x,np.exp((y-m)/d_),min(1e-4,max(tol,30*W.doubt(c,k)/(np.var(y)+1e-300))),wide=False,sec=0.,led=s.led); r=sorted([(v,f"{e} log {d_!r} * {m!r} +",cv) for v,e,cv in q[:3]]+list(r),key=lambda z:.4*math.log10(z[0]+1e-30)+.15*len(z[1].split())) if h_ in("plain","known","dreamt") else r
                o+=[Piece(drop(e),a,cv) for _,e,cv in r]
            side.append(o)
        return [Sum(a,b) for i,a in enumerate(side[0][:3]) for j,b in enumerate(side[1][:3])]
def understand(X,Y,names,store,sec=20.,seed=0,led=None,log=None,exact=1e-12,deep=2,blur=0.,bends=None,noise=1e-12):
    """-> dict(e, text, hidden, pieces, how, cpu). exact: how well the hidden rows must be foretold for the law to be believed as it stands. deep 0: only what the slopes say; 1: hold quantities still; 2: look again with other eyes, then search"""
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); best=None; led=[] if led is None else led; d=X.shape[1]
    def scattered(r): # the rows may carry scatter: then a law is what leaves nothing that can be foretold
        from rough import rough,overlaid; from moving import worthwhile; g=[z for z in overlaid(X,Y,store,.4*sec,seed) if np.isfinite(z[0])][:1]
        if (not g or g[0][2]>=.045) and worthwhile(store,4,sec,"depths of tables"): t_=time.process_time(); h=[z for z in rough(X,Y,store.words(),.3*sec,seed) if np.isfinite(z[0])]; overlaid.depth["spent"][4]=time.process_time()-t_; overlaid.depth["wide"]=4 if h and h[0][2]<.045 else overlaid.depth["wide"]; g=h[:1] if h and (h[0][2]<.045 or not g or h[0][0]<g[0][0]) else g # the older way, when this one leaves something
        led.append(("read through scatter",0.,0.)); lk=r["look"]; h_=np.random.default_rng(seed).permutation(len(Y))[:max(40,len(Y)//5)]; v_=nmse(np.nan_to_num(lk(X[h_])),Y[h_]) if lk is not None and d>1 else np.inf
        if not g: return r
        v,e,more=g[0]; z=dict(r,e=e,hidden=v,text=say(e,names),pieces=None,how=[("read through scatter",)],exact=False)
        return dict(z,exact=True,pieces=Raw(e),rough=v,cpu=time.process_time()-t0) if more<.045 and v<1.2*max(v_,1e-30) and v<.9 and v>1e-9 else z if v<r["hidden"] else r
    tried_=False
    if deep>1 and noise<1e-11 and exact<1e-9 and len(Y)>=150: # are these rows that carry scatter? Then they are not first read as if they were exact
        from apart import shaky; from rough import overlaid
        if shaky(X,Y)>3e-3:
            z=scattered(dict(e=None,text=None,hidden=np.inf,pieces=None,how=[],exact=False,seen=1.,look=None,led=led,ends=[],tops=[],cpu=0.)); tried_=True
            if z["exact"] and z["hidden"]>1e-5: return z
            if (overlaid.depth or {}).get("enough") and z["e"]: return z
            best=z # so small a rest may be no scatter at all, only more than the look could follow: the exact way is asked as well
    for k in range(3 if deep>1 else 1):
        r=once(X,Y,names,store,sec if deep<2 else min(left(),.45*sec),seed+k,led,log,exact,min(deep,1),blur,bends,noise,shy=deep>1 and k==0)
        if r.get("scatter"):
            z=best if tried_ else scattered(r); from moving import worthwhile
            if z["exact"] or not worthwhile(store,4,sec,"depths of tables"): return z
            r2=once(X,Y,names,store,min(left(),.4*sec),seed+k,led,log,exact,min(deep,1),blur,bends,noise); r=r2 if r2["exact"] or r2["hidden"]<z["hidden"] else z; tried_=True
        if best is None or (not r["exact"],r["hidden"])<(not best["exact"],best["hidden"]): best=r
        if best["exact"] or left()<.4*sec or d==1 or r["seen"]>.01: break # what looks this rough is no exact law, and other eyes will not make it one
    if deep>1 and not best["exact"] and left()>1:
        n=len(X); o=np.random.default_rng(seed).permutation(n); tr,hi=o[:int(.8*n)],o[int(.8*n):]; judge=lambda e:(lambda p:nmse(p,Y[hi]) if np.all(np.isfinite(p)) else 1e9)(value(X[hi],e))
        for k,N in sorted(best["ends"],key=lambda s:(s[0],-len(s[1].how)))[:1]: # a law of two or three quantities, sought on as few as were left
            if 2<=k<=3.5:
                t1=time.process_time(); c=store.surface(N.U[tr],N.A[tr],1e-9 if exact<1e-9 else 3*exact,sec=min(6.,left()*.5),seed=seed); led.append(("surface found" if c else "surface unnamed",0.,time.process_time()-t1))
                for v,e,_ in c:
                    p=Over(e,[Raw(q) for q in N.V]); f,e=refit(p,N.wrap,X[tr[:400]],Y[tr[:400]],200); v=judge(e)
                    if v<best["hidden"]: best=dict(best,e=e,hidden=v,text=say(e,names),pieces=p,how=N.how+[("surface",)],exact=v<exact and (noise>1e-11 or exact>1e-9 or not remains(e,X[tr[:900]],Y[tr[:900]])[1]))
                    if v<exact: break
        if not best["exact"] and best["seen"]>1e-6 and not tried_ and noise<1e-11 and left()>1 and len(Y)>=150: z=scattered(best); best=z if z["exact"] or z["hidden"]<best["hidden"] else best
        if best.get("rough"): return best
        if not best["exact"] and left()>.6*sec: # the old way: search over everything at once
            from neumann2 import solve; t1=time.process_time(); sx=np.sqrt(np.mean(X[tr]**2,0))+1e-300; r=solve(X[tr],Y[tr],names,None,min(left(),4. if best["seen"]<.01 else 10.),seed,log=lambda s:None); e=" ".join(f"{t} {float(1/sx[int(t[1:])])!r} *" if t[0]=="x" and t[1:].isdigit() else t for t in r["e"].split())+f" {float(np.std(Y[tr]))!r} *"; f,e=fit(X[tr[:400]],Y[tr[:400]],e,100); v=judge(e); led.append(("searched",0.,time.process_time()-t1))
            if v<best["hidden"]: best=dict(best,e=e,hidden=v,text=say(e,names),pieces=None,how=[("searched",)],exact=v<exact and (noise>1e-11 or exact>1e-9 or not remains(e,X[tr[:900]],Y[tr[:900]])[1]))
    best["cpu"]=time.process_time()-t0; return best
BENDS=(("{} {!r} * exp",lambda x,q:np.exp(np.clip(x*q,-50,50)),(.03,30.),"both"),("{} inv {!r} * exp",lambda x,q:np.exp(np.clip(q/x,-50,50)),(.1,30.),"over"),("{} {!r} * 1.0 + inv",lambda x,q:1/(1+x*q),(.03,300.),"up"),("{} {!r} * sq 1.0 + inv",lambda x,q:1/(1+(x*q)**2),(.1,60.),""),("{} {!r} ^",lambda x,q:np.abs(x)**q,(.2,7.),"power"),("{} {!r} * sin",lambda x,q:np.sin(x*q),(.2,15.),""),("{} {!r} * cos",lambda x,q:np.cos(x*q),(.2,15.),""),("{} {!r} * tanh",lambda x,q:np.tanh(x*q),(.2,30.),""),("{} {!r} * 1.0 + abs log",lambda x,q:np.log(np.abs(1+x*q)+1e-300),(.03,300.),"up"))
def handful(X,Y,exact,bends=True):
    """is the answer a few simple terms put together: quantities, squares, products and shares of two, and at most two bends (a curve of one quantity with one number in it, by itself or times another quantity)? Seen without looking, and also where the rows are a mere path along which nothing can be held still -> formula or None"""
    n,d=X.shape; big=np.abs(X).max(0)+1e-300; tol=.1*math.sqrt(exact); s0=np.std(Y)+1e-300; one=np.ones(n)
    def least(A,keep=0): # which terms are needed: the least goes first; the last few (keep) are asked for -> which, how much, missed
        z=np.linalg.norm(A,axis=0)+1e-300; A=A/z; m=A.shape[1]; k=np.arange(m); f=lambda k:np.linalg.lstsq(A[:,k],Y,rcond=1e-13)[0]; e=lambda k,b:float(np.std(A[:,k]@b-Y)/s0); b=f(k); e0=e(k,b)
        while e0<tol and len(k)>keep+1:
            c=np.where(k<m-keep,np.abs(b),np.inf); q=k[c>1e-6*np.abs(b).max()] if c.min()<=1e-6*np.abs(b).max() else np.delete(k,np.argmin(c)); g=f(q)
            if e(q,g)>max(3*e0,.1*tol): break
            k,b=q,g
        return k,b/z[k],e0
    said=lambda T,k,b:" ".join([(f"{T[i]} {float(v)!r} *" if T[i]!="1.0" else repr(float(v)))+(" +" if q else "") for q,(i,v) in enumerate(zip(k,b))])
    S=[("1.0",one)]+[(f"x{i}",X[:,i]) for i in range(d)]+[(f"x{i} x{j} *",X[:,i]*X[:,j]) for i in range(d) for j in range(i,d)]; inv=[i for i in range(d) if np.abs(X[:,i]).min()>1e-3*big[i]]; T=S+[(f"x{i} inv",1/X[:,i]) for i in inv]+[(f"x{j} x{i} inv *",X[:,j]/X[:,i]) for i in inv for j in range(d) if j!=i]
    if d<4: T+=[z for i in range(d) if X[:,i].min()>0 for z in((f"x{i} sqrt",np.sqrt(X[:,i])),(f"x{i} log",np.log(X[:,i])))]+[(f"x{i} x{i} abs *",X[:,i]*np.abs(X[:,i])) for i in range(d) if X[:,i].min()<0<X[:,i].max()]+[(f"x{i} x{j} * x{k} *",X[:,i]*X[:,j]*X[:,k]) for i in range(d) for j in range(i,d) for k in range(j,d)]
    T=T if len(T)<=n/4 else S
    if len(T)>n/4: return None
    k,b,e=least(np.stack([v for _,v in T],1))
    if e<tol and len(k)<=min(max(4,2+len(T)//8),len(T)//2): return said([t for t,_ in T],k,b)
    if d>5 or not bends: return None
    B=np.stack([v for _,v in S],1); by=[("",one)]+[(f"x{i} *",X[:,i]) for i in range(d)]; best=[.01*tol,None]
    P=[(f"x{i}",X[:,i]) for i in range(d)]+[(f"x{j} x{i} -1.0 * +",X[:,j]-X[:,i]) for i in range(d) for j in range(i+1,d) if d<4]; X=np.stack([v for _,v in P],1); low=X.min(0); big=np.abs(X).max(0)+1e-300 # what may bend: each quantity, and the difference of any two
    def gain(Z,U,r): w=(Z*Z).sum(0); Z=Z-U@(U.T@Z); return (r@Z)**2/((Z*Z).sum(0)+1e-22*w+1e-300)
    def scan(U): # one more bend, every number for it at once
        r=Y-U@(U.T@Y); O=[]
        for t,f,(a,c),kind in BENDS:
            q=np.geomspace(a,c,24); step=q[1]/q[0]; q=np.r_[-q[::-1],q] if kind in("both","power","over") else q
            for i in range(len(P)):
                if kind in("power","over") and low[i]<=0: continue
                z=q if kind=="power" else q*low[i] if kind=="over" else q/big[i]; z=z[z*low[i]>-.98] if kind=="up" else z; C=f(X[:,i:i+1],z)
                for m,v in by:
                    g=gain(C*v[:,None],U,r); w=int(np.argmax(g)); c,z1=z[w],step
                    for _ in range(3): y=c*np.geomspace(1/z1,z1,9); y=y[y*low[i]>-.98] if kind=="up" else y; g=gain(f(X[:,i:i+1],y)*v[:,None],U,r); w=int(np.argmax(g)); c=y[w]; z1=z1**.3 # closer
                    O.append((float(1-g[w]/(r@r)),(f,t,i,m,v),float(c)))
        return sorted(O,key=lambda o:o[0])
    def settle(H,z): # the numbers in the bends; everything straight is solved for on the way
        from scipy.optimize import least_squares; g=np.sign(z); col=lambda z:np.stack([f(X[:,i],q)*v for (f,t,i,m,v),q in zip(H,z)],1)
        def left(l): A=np.c_[B,col(g*np.exp(l))]; A=A/(np.linalg.norm(A,axis=0)+1e-300); return (Y-A@np.linalg.lstsq(A,Y,rcond=1e-13)[0])/s0/math.sqrt(n)
        try: o=least_squares(left,np.log(np.abs(z)),x_scale=.1,xtol=1e-15,ftol=1e-15,gtol=1e-15,max_nfev=40)
        except (ValueError,np.linalg.LinAlgError): return np.inf,z
        z=g*np.exp(o.x); e=float(np.sqrt(2*o.cost))
        if e<best[0]:
            k,b,_=least(np.c_[B,col(z)],len(H))
            if len(k)<=min(4,max(2,len(S)//2))+len(H): best[:]=[.1*e,said([t for t,_ in S]+[t.format(P[i][0],float(q))+(" "+m if m else "") for (f,t,i,m,v),q in zip(H,z)],k,b)]
        return e,z
    top=sorted([(*settle([h],np.array([z])),h) for _,h,z in scan(np.linalg.qr(B)[0])[:14]],key=lambda o:o[0])
    if best[1] is None: # two bends, with two numbers: all pairs of them at once
        U=np.linalg.qr(B)[0]; r=Y-U@(U.T@Y); C=[]
        for t,f,(a,c),kind in BENDS:
            for i in range(len(P)):
                if kind in("power","over") and low[i]<=0: continue
                q=np.geomspace(a,c,20); q=np.r_[-q[::-1],q] if kind in("both","power","over") else q; z=q if kind=="power" else q*low[i] if kind=="over" else q/big[i]; z=z[z*low[i]>-.98] if kind=="up" else z; Z=f(X[:,i:i+1],z)
                C+=[((f,t,i,m,v),z,Z*v[:,None]) for m,v in by]
        def both(part,O): # two of these: the best numbers for every pair
            at=np.cumsum([0]+[len(c[1]) for c in part]); Z=np.concatenate([c[2] for c in part],1); Z=Z-U@(U.T@Z); Z=(Z/(np.linalg.norm(Z,axis=0)+1e-300)).astype(np.float32); G=Z.T@Z; g=Z.T@r.astype(np.float32); W=(g[:,None]**2+g[None]**2-2*g[:,None]*g[None]*G)/(1-G*G+1e-5); W[np.tril_indices(len(W))]=-1
            for u in range(len(part)):
                for v in range(u,len(part)): w=W[at[u]:at[u+1],at[v]:at[v+1]]; k=int(np.argmax(w)); x,y=divmod(k,w.shape[1]); O.append((-float(w[x,y]),len(O),[part[u][0],part[v][0]],np.array([part[u][1][x],part[v][1][y]])))
        O=[]; [both([c for c in C if (c[0][1],c[0][2])==k],O) for k in sorted({(c[0][1],c[0][2]) for c in C})]; [settle(o[2],o[3]) for o in sorted(O,key=lambda o:o[:2])[:12]] # the same bend twice comes first
        if best[1] is None and d<4: O=[]; both(C,O); [settle(o[2],o[3]) for o in sorted(O,key=lambda o:o[:2])[:36]]
    if best[1] is None:
        for e,z,h in top[:4]:
            for _,h2,z2 in scan(np.linalg.qr(np.c_[B,h[0](X[:,h[2]],z[0])*h[4]])[0])[:8]: settle([h,h2],np.r_[z,z2])
    return best[1]
def obeys(X,Y,most=4,noise=1e-12,own=False):
    """does the answer obey a short relation: a sum of products of the quantities and of the answer itself that always comes to nothing? Every share of two such sums and every root of a square is one, and it is seen at once, without looking -> formula or None"""
    V=np.c_[X,Y]; big=np.median(np.abs(V),0)+1e-300; V=V/big; k=np.all(np.isfinite(V)&(np.abs(V)<(1e8 if own else 30)),1) # own: every row by its own size, so that rows of many sizes say equally much
    if k.mean()<.6: return None
    V=V[k]; X=X[k]; Y=Y[k]; n,d=X.shape; M=[((0,)*(d+1),np.ones(n))]; last=M # rows where something is far larger than usual say nothing about the rest
    def total(T): # [(number, powers)] -> formula
        w=lambda c,e:" ".join([f"x{j}"+(f" x{j} *"*(q-1)) for j,q in enumerate(e) if q][:1]+[f"x{j} *"+(f" x{j} *"*(q-1)) for j,q in enumerate(e) if q][1:]+([repr(c),"*"] if c!=1 else [])) if any(e) else repr(c); return " ".join(w(c,e)+(" +" if i else "") for i,(c,e) in enumerate(T))
    def over(a,b): # a share of two sums, in its shortest form
        q=np.min([e for _,e in a+b],0); f=b[0][0]; near=lambda c:next((float(np.sign(c)*v) for v in(1.,2.,3.,4.,.5,.25) if abs(abs(c)-v)<1e-7),float(c)); a,b=[[(near(c/f),tuple(np.array(e)-q)) for c,e in z] for z in(a,b)]
        return total(a) if len(b)==1 and not any(b[0][1]) and b[0][0]==1 else f"{total(a)} {total(b)} inv *"
    for deg in range(1,most+1):
        last=[(tuple(e[:i])+(e[i]+1,)+tuple(e[i+1:]),v*V[:,i]) for e,v in last for i in range(d+1) if not any(e[i+1:])]; M=M+last
        if len(M)>n/2.5: return None
        if deg<2 and not own: continue
        if own and n>1.6*len(M)+20: # what does not close on a few rows does not close at all
            B=np.stack([v[:len(M)+12] for _,v in M],1); B=B/np.abs(B).max(1)[:,None]; B=B/(np.linalg.norm(B,axis=0)+1e-300); q_=np.linalg.svd(B,compute_uv=False)
            if q_[-1]>30*noise*q_[0]: continue
        A=np.stack([v for _,v in M],1); A=A/np.abs(A).max(1)[:,None] if own else A; z=np.linalg.norm(A,axis=0)+1e-300; s,v=np.linalg.svd(A/z,full_matrices=False)[1:]
        if s[-1]>noise*s[0]: continue
        if s[-2]<1e2*max(s[-1],1e-15*s[0]):
            if not own: return None # more than one: the quantities are tied among themselves, or it is simpler than this
            from scipy.linalg import qr as qr_; o_=[i for i,(e,_) in enumerate(M) if e[-1]==0]; R_,p_=qr_(A[:,o_]/z[o_],mode="r",pivoting=True); R_=np.abs(np.diag(R_)); gone={o_[i] for i in p_[:len(R_)][R_<1e-13*R_[0]]} # what the quantities say among themselves is not said twice
            if gone:
                keep_=[i for i in range(len(M)) if i not in gone]; M=[M[i] for i in keep_]; last=[l for l in last if any(l[0]==m[0] for m in M)]; A=A[:,keep_]; z=z[keep_]; s,v=np.linalg.svd(A/z,full_matrices=False)[1:]
                if s[-1]>noise*s[0]: continue
            q_=int(np.sum(s<1e2*max(s[-1],1e-15*s[0])))
            if q_>1: # several things hold at once: the plainest that says the answer on every row
                if q_>3: return None
                N_=v[-q_:].T; big_=np.flatnonzero(np.abs(N_).max(1)>1e-6*np.abs(N_).max()); best_=None
                for I in itertools.islice(itertools.combinations(big_,q_-1),1500):
                    c_=np.linalg.svd(N_[list(I)])[2][-1]; w_=N_@c_; m_=np.abs(w_).max(); on=np.flatnonzero(np.abs(w_)>1e-7*m_); f_=sum(w_[i]/z[i]*A[:,i]*max(M[i][0][-1],0) for i in on) # does it say how the answer changes, on every row?
                    if np.ndim(f_) and np.abs(f_).min()>1e-9*np.median(np.abs(f_)) and np.median(np.abs(f_))>0 and (best_ is None or len(on)<len(best_)): best_=on
                if best_ is None or len(best_)>10: return None
                M=[M[i] for i in best_]; A=A[:,best_]; z=z[best_]; s,v=np.linalg.svd(A/z,full_matrices=False)[1:]
        k=np.flatnonzero(np.abs(v[-1])>max(1e-7,30*s[-1]/s[-2])*np.abs(v[-1]).max()); s,v=np.linalg.svd(A[:,k]/z[k],full_matrices=False)[1:]
        if len(k)<2 or s[-1]>10*noise*s[0] or len(k)>10: return None
        P={}
        for w,i in zip(v[-1]/z[k],k): e=np.array(M[i][0]); P.setdefault(int(e[-1]),[]).append((float(w/np.prod(big**e)),tuple(int(q) for q in e[:-1]))) # by the power of the answer
        neg=lambda T:[(-c,e) for c,e in T]
        if max(P)==1: return over(neg(P[0]),P[1]) if 0 in P else None
        if max(P)==2 and 1 not in P: e=f"{over(neg(P[0]),P[2])} abs sqrt" if 0 in P else None; return e if e is None or np.median(Y)>0 else e+" -1.0 *"
        if max(P)==2:
            b,c=over(neg(P[1]),P[2]),over(P.get(0,[(0.,(0,)*d)]),P[2]); O=[f"{b} {b} sq {c} -4.0 * + abs sqrt {g}+ 0.5 *" for g in("","-1.0 * ")]; return min(O,key=lambda e:nmse(value(X,e),Y))
        return None
    return None
def obeys_somehow(X,Y,most=4,noise=1e-12):
    """the same, with the answer as it is, as an exponent (of e, of ten, in tenths of ten), by its size, or with everything squared"""
    for c in(None,1.,math.log(10),math.log(10)/10,0.):
        if c is None: Z=Y
        elif c: 
            if np.abs(c*Y).max()>30: continue
            Z=np.exp(c*Y)
        else:
            if np.any(Y==0) or np.any(np.sign(Y)!=np.sign(Y[0])): continue
            Z=np.log(np.abs(Y))
            if np.ptp(Z)<1e-6: continue
        e=obeys(X,Z,most,noise)
        if e: return e if c is None else f"{e} abs log {1/c!r} *" if c else f"{e} exp {float(np.sign(Y[0]))!r} *"
    e=obeys(X*X,Y*Y,most,noise) if np.all(np.sign(Y)==np.sign(Y[0])) else None # or everything by its square
    return e and " ".join(f"{t} sq" if t[0]=="x" and t[1:].isdigit() else t for t in e.split())+f" abs sqrt {float(np.sign(Y[0]))!r} *"
def path(X,m=150):
    """are the rows only a path (or a sheet) through the space of the quantities? then what lies across it cannot be told from them"""
    n,d=X.shape
    if d<2 or n<20*d: return False
    from scipy.spatial import cKDTree; Z=(X-X.mean(0))/(X.std(0)+1e-300); i=np.random.default_rng(0).permutation(n)[:m]; q=cKDTree(Z).query(Z[i],2*d+3)[1]; v=np.linalg.svd(Z[q]-Z[q].mean(1,keepdims=True),compute_uv=False); return bool(np.median(v[:,-1]/(v[:,0]+1e-300))<.03)
def once(X,Y,names,store,sec,seed,led,log,exact,deep,blur=0.,bends=None,noise=1e-12,words=(),shy=False):
    t0=time.process_time(); left=lambda:sec-(time.process_time()-t0); say_=log; log=log or (lambda s:None); r=np.random.default_rng(seed); n,d=X.shape; o=r.permutation(n); cut=int(.8*n); tr,hi=o[:cut],o[cut:]; few=tr[:400]; led=led if led is not None else []; best=[np.inf,None,None,[]]; tried=0; tops=[]
    def judge(e):
        p=value(X[hi],e); k=inside(e,X[hi],store.shapes) if " F" in e else slice(None)
        return nmse(p[k],Y[hi][k]) if np.all(np.isfinite(p)) and (" F" not in e or k.mean()>.9) else 1e9
    def offer(p,wrap,how,its=120):
        nonlocal tried; tried+=1; few_=few; e=wrap(str(p))
        if " F" in e: k=inside(e,X[few],store.shapes); few_=few[k] if k.mean()>.7 else few
        f,e=refit(p,wrap,X[few_],Y[few_],its); v=judge(e)
        if exact<v<1e-5: f,e=refit(p,wrap,X[few_],Y[few_],600); v=min(v,judge(e)) # near: give it time to settle
        if v<best[0]: best[:]=[v,e,p,how]
        tops.append((v,e,p)); log(f"      tried: hidden {v:.0e}  {say(e,names)[:150]}") if VERBOSE else None; return v<exact and (noise>1e-11 or exact>1e-9 or best[1] is not e or finished())
    fv=1e-20; early=False
    def done(): e=best[1] and (best[1] if " F" in best[1] else natural(thin(X[few],Y[few],best[1]),X[few])); v=judge(e) if e else np.inf; e,v=(e,v) if v<=max(1e-3*exact,3*best[0]) else (best[1],best[0]); whole_=v<exact and (noise>1e-11 or exact>1e-9 or n<300 or not remains(e,X[tr[:900]],Y[tr[:900]])[1]); return dict(e=e,hidden=v,text=say(e,names) if e else None,pieces=best[2],how=best[3]+([("nearly right: something small is left that it does not explain",)] if v<exact and not whole_ else []),cpu=time.process_time()-t0,exact=whole_,led=led,tried=tried,seen=fv,tops=sorted(tops,key=lambda t:t[0])[:4])
    def finished(): # nothing but rounding may be left
        r_,more,e_=remains(best[1],X[tr[:900]],Y[tr[:900]]); v_=judge(e_)
        if v_<=best[0]*1.01 and e_!=best[1]: best[0],best[1]=v_,e_
        if more and r_<1e-2 and best[1] not in gone_on and len(gone_on)<4 and "F" not in best[1]:
            gone_on.add(best[1]); g=goeson(best[1],X[tr[:900]],Y[tr[:900]],store,min(2.,.12*sec),log=log if VERBOSE else None)
            if g and judge(g)<=max(best[0],1e-24): best[:]=[judge(g),g,Raw(g),best[3]+[("what was left goes on",)]]; return True
        return not more
    gone_on=set()
    words=store.words() if words==() else words
    if np.all(X>0) and (np.all(Y>0) or np.all(Y<0)): # a mere product of powers is seen without looking
        A=np.c_[np.ones(cut),np.log(X[tr])]; b=np.linalg.lstsq(A,np.log(np.abs(Y[tr])),rcond=None)[0]
        if np.std(A@b-np.log(np.abs(Y[tr])))<max(1e-7,math.sqrt(exact)*.1): e=times([simple(v,max(1e-5,math.sqrt(exact)),12) or float(v) for v in b[1:]],[f"x{j}" for j in range(d)]); offer(Raw(f"1.0 {float(np.sign(Y[0])*np.exp(b[0]))!r} *"),lambda q:f"{q} {e} *",[("powers",)]); 
        if best[0]<exact: return done()
    if d>1 and exact<1e-9: # laws that are seen at once, without looking
        thin_=path(X) if bends is None else bends
        for f,how in ((lambda:(obeys_somehow(X[few],Y[few],4,4e-15) if noise<1e-11 else None) or obeys_somehow(X[few],Y[few],4,noise),"a relation"),(lambda:handful(X[few],Y[few],exact,thin_),"a few simple terms"))[::-1 if thin_ else 1]:
            e=f()
            if e and offer(Raw(e),lambda q:q,[(how,)]) and (noise>1e-11 or finished()): # and where does it belong among what is known?
                r=done(); u=X[few][:300]; I=np.eye(d)*1e-5; a=value(u,r["e"]); g=np.stack([(value(u*(1+q),r["e"])-value(u*(1-q),r["e"]))/(2e-5*np.where(u[:,j]==0,1,u[:,j])) for j,q in enumerate(I)],1); N=Node([f"x{j}" for j in range(d)],X,Y,u,a,g,lambda e:e)
                U=units(N,1e-6) if np.all(np.isfinite(g)) and np.all(N.u!=0) and np.all(a!=0) else []; k=store.recall(U[0].lat,X,Y,few,hi,exact,led) if U else None
                if k: k[2]["held"]+=1; r["how"]=r["how"]+[("law known",k[2]["seen"][0])]
                from types import SimpleNamespace; r["root"]=SimpleNamespace(first=U); return r
    def bywords(): # sizes first; then words. The time it takes is not taken from the eye
        nonlocal sec; t1=time.process_time(); ok_=bywords_(); sec+=.7*(time.process_time()-t1); return ok_
    def bywords_():
        for P,W,S in dress(X[tr],Y[tr])+[([0.]*d,{},list(range(d)))]:
            fr,h=taken(X,P,W); Y1=Y/fr; g=np.isfinite(Y1); wrap=(lambda q,h=h:f"{q} {h} *") if h else (lambda q:q)
            if not S:
                c=float(np.median(Y1[few])); 
                if offer(Raw(f"1.0 {c!r} *"),wrap,[("sizes",)]) and finished(): return True
                if best[0]<.3: # nearly so: what it leaves says the rest
                    g_=goeson(wrap(f"1.0 {c!r} *"),X[tr[:900]],Y[tr[:900]],store,min(2.,.12*sec),log=log if VERBOSE else None)
                    if g_ and judge(g_)<exact: best[:]=[judge(g_),g_,Raw(g_),[("sizes first",),("what was left goes on",)]]; return True
                continue
            i_=tr[g[tr]][:1200]; put_=lambda e:" ".join(f"x{S[int(t[1:])]}" if t[0]=="x" and t[1:].isdigit() else t for t in e.split())
            for f,how in ((lambda:spoken(X[i_][:,S],Y1[i_],words,(.2 if early else .12)*sec*(1+.12*max(0,len(words)-3))),"a relation in words"),(lambda:bent(X[i_][:,S],Y1[i_],.05*sec),"a relation with a number in a word")):
                e=f(); led.append((how if e else "no relation in words",0.,0.))
                if e and offer(Raw(put_(e)),wrap,([("sizes first",)] if h else [])+[(how,)]) and finished(): return True
            if len(S)<d and left()>1 and g.mean()>.99 and (len(S)==1 or Look(X[i_[:900]][:,S],Y1[i_[:900]],X[hi][:300,S],Y1[hi][:300],seed=seed).v<(3e-2 if early else max(1e-6,30*fv))): # is it really a mere factor?
                q=once(X[:,S],np.where(g,Y1,0.),[names[j] for j in S],store,.85*left(),seed,led,say_,exact,deep,blur,bends,noise,None) if len(S)>1 else None
                if len(S)==1: c,how=store.read(X[tr,S[0]],Y1[tr],1e-11,sec=min(1.5,left()*.2),led=led,coin=True); q=dict(e=c[0][1],exact=True,pieces=Piece(c[0][1],Raw("x0"),c[0][2]),how=[(how,)]) if c else None
                if q and q["e"] and q["exact"] and offer(Raw(put_(q["e"])),wrap,[("sizes first",)]+list(q["how"])) and finished(): return True
        return False
    wordy=d>1 and noise<1e-11 and exact<1e-9 and n>=300 and words is not None; early=wordy and (lambda q:q[1]>1e3*q[0])(np.quantile(np.abs(Y),[.02,.98])) # an answer of many sizes is no thing to look at
    def look(N): # look, now only at what is left
        nonlocal tr,hi,few
        bad=~np.isfinite(N.U).all(1)|~np.isfinite(N.A)|(np.abs(N.A)>1e4*np.quantile(np.abs(N.A[np.isfinite(N.A)]),.9)) # where a unit is almost nothing, what is measured in it says nothing
        if bad.any() and bad.mean()<.2: tr,hi=tr[~bad[tr]],hi[~bad[hi]]; few=tr[:400]
        N.look=G=Look(N.U[tr],N.A[tr],N.U[hi],N.A[hi],seed=seed,mixed=N.d<=3); lo,hq=np.quantile(N.U,.06,0),np.quantile(N.U,.94,0); N.u=N.U[np.all((N.U>=lo)&(N.U<=hq),1)][:400]; N.a,N.g=G(N.u),G.slopes(N.u); return G
    def look1(N): # the first look; when it is rough, let it choose its own axes
        G=look(N)
        if G.v>1e-7:
            T=turned(G,N.U[tr],N.A[tr],N.U[hi],N.A[hi],seed=seed,log=log)
            if T is not G: T.v=max(min(T.v,T.e**2*9),T.e**2); N.look=T; N.a,N.g=T(N.u),T.slopes(N.u); G=T
        mixed_=[j for j in range(d) if X[:,j].min()<0]
        if G.v>1e-4 and (mixed_ or np.any(X==0)) and np.std(np.abs(Y))>0: # quantities of both signs that run over many sizes: how large the answer is may depend only on how large they are
            A_,B_=np.abs(X),np.abs(Y); ok=(A_>0).all(1)&(B_>1e-9*np.median(B_)); a_,b_=tr[ok[tr]],hi[ok[hi]]
            if len(a_)>60 and len(b_)>10:
                Q=Look(A_[a_],B_[a_],A_[b_],B_[b_],seed=seed); T=turned(Q,A_[a_],B_[a_],A_[b_],B_[b_],seed=seed,log=log); e_=lambda F_:float((np.median(np.abs(np.log(np.abs(F_(A_[b_])/B_[b_])+1e-300)))/(np.std(np.log(B_[b_]))+1e-300))**2); v_=e_(T); log(f"    seen by sizes alone: {v_:.0e}")
                if v_<G.v: lo_,hq_=np.quantile(A_[a_],.04,0),np.quantile(A_[a_],.96,0); z_=A_[a_][np.all((A_[a_]>=lo_)&(A_[a_]<=hq_),1)][:500]; T.v=v_; N.alt=M=Node(N.V,N.U,N.A,z_,T(z_),T.slopes(z_),N.wrap); M.sized=True; M.look=T; M.err=v_**.5
        return G
    root=Node([f"x{j}" for j in range(d)],X,Y,None,None,None,lambda e:e) if d>1 else Node(["x0"],X,Y,X[:400],Y[:400],np.ones((min(n,400),1)),lambda e:e); F=look1(root) if d>1 else None; log(f"  looked: hidden rows foretold to {F.v if F else 0:.0e}   ({time.process_time()-t0:.2f} s)"); fv=F.v if F else 1e-20
    if shy and noise<1e-11 and n>=150:
        G=F or Look(X[tr],Y[tr],X[hi],Y[hi],mixed=True,seed=seed); i=hi[np.isfinite(G(X[hi]))]
        if G.v>1e-5 and foretold(X[i],Y[i]-G(X[i]),k=12,m=1500)<.06: out=done(); out.update(ends=[],look=G,root=root,scatter=True); return out # the eye leaves nothing but scatter: then it is not to be read as if it were exact
    if F and exact>1e-9: g=np.abs(Y-F(X)); g=g<8*np.median(g)+1e-12*np.std(Y); tr,hi=tr[g[tr]],hi[g[hi]]; few=tr[:400] # a rough table may hold a few rows that are simply wrong
    if wordy and fv>1e-6 and bywords(): return done()
    early=fv>1e-6; seen=set(); R=Reader(store,X,led); ends=[]; root.first=[]; root.err=max(fv**.5,blur)
    def curve(N,V): # one quantity is left
        q=N.U[:,0]; rough=any("~" in h[0] for h in N.how); sharp=exact<1e-9 and not rough
        if sharp and any("stand" in h[0] for h in N.how) and where(V.split()): # its numbers are only roughly known: the answer has to become a function of it
            V,miss,_,_=settle(X[few],N.A[few],V,value,where,anycurve())
            if miss>1e-13: return False
            q=value(X,V)
        f=isfunction(q[tr],N.A[tr]) if np.all(np.isfinite(q)) else 9.
        if f>(3e-4 if sharp else max(.02,3*N.err)): return False
        c,how=store.read(q[tr],N.A[tr],1e-11 if sharp else 1e-4 if exact<1e-9 else max(3*exact,3*blur**2),sec=min(1.5,left()*.4) if deep and (f<3e-5 or not sharp) else 0.,led=led,coin=sharp)
        for v,e,cv in c:
            if offer(Piece(e,Raw(V),cv),N.wrap,N.how+[(how,)]):
                if store.fresh(cv) and how=="new curve": # it holds: now it may be learned from all rows
                    k=np.r_[tr,hi]; z=store.coin(q[k],N.A[k],1e-6,cv); z and offer(Piece(z[1],Raw(V),cv),N.wrap,N.how+[(how,)])
                return True
        ends.append((1,N)); return None if f<2e-3 else False
    def web(N): # two curves in a third, all without names yet
        W=Web(N,tr[:1200],hi,K=19 if len(tr)>400 else 11); log(f"    seen shape, learned as a web of curves: hidden rows {W.v:.0e}, own {W.f:.0e}")
        if W.f>(1e-8 if exact<1e-9 else 30*exact): return False
        tol=max(W.f,1e-13)
        for u in R.quantity(W,W.root,tr[:600],tol,min(1.5,left()*.2) if deep else 0.)[:6]:
            t1=time.process_time(); ref=[]; e0=" ".join(u.flat(ref)); e1,miss,_,_=settle(X[few],N.A[few],e0,value,where,anycurve()); led.append(("settled",0.,time.process_time()-t1)); log(f"      stand-in {say(e0,names)[:110]}: the answer is a function of it to {miss:.0e}") if VERBOSE else None
            if miss>(max(1e-15,min(30*W.f,1e-7)) if exact<1e-9 else 30*exact): continue
            for (h,j),i in list(zip(ref,[i for i,z in enumerate(e0.split()) if num.match(z)])): h[j]=e1.split()[i]
            g=asproduct(e1,X[few]) # sizes that add up: then what they are the sizes of is one product, and the answer is plainer in that
            if g:
                q=value(X,g); c,how=store.read(q[tr],N.A[tr],max(1e3*miss,1e-11) if exact<1e-9 else max(30*miss,3*exact),sec=0.,led=led)
                for v,e,cv in c:
                    if offer(Piece(e,Raw(g),cv),N.wrap,N.how+[(how,)]): return True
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
        z=understand(H,y,[f"q{k}" for k in range(H.shape[1])],store,sec=min(4.,left()*.3),seed=seed,led=led,exact=1e-7,deep=1 if deep else 0,blur=2e-3)
        if VERBOSE: log(f"        a number as a law of {len(V)}: {len(y)} places, {z['cpu']:.1f} s, {z['hidden']:.0e} {[h[0] for h in z['how']]} {(z['text'] or '')[:90]}")
        return [Over(e,[Raw(v) for v in V]) for v,e,_ in z["tops"] if v<1e-3][:2]
    def go(N,depth=0):
        """True: solved. None: this way of seeing is right, but it could not be finished. False: nothing"""
        if left()<.05*sec or depth>8: return False
        key=(tuple(str(v) if isinstance(v,str) else str(v[1])+str(v[4]) for v in N.V),N.wrap("1.0"),N.look is not None,N.sized)
        if key in seen: return False
        seen.add(key); clear=all(isinstance(v,str) for v in N.V)
        if N.d==0: c=np.median(N.A); return np.std(N.A[tr])<.02*abs(c) and offer(Raw(f"1.0 {float(c)!r} *"),N.wrap,N.how)
        if N.d==1 and clear and depth: return curve(N,N.V[0])
        if N.d==1 and not clear: return web(N)
        tol=max(1.5e-3,min(20*N.err,.05 if N.sized else .02)); U=units(N,tol) if np.all(N.u!=0) else []
        if depth==0:
            for M in U[:3]:
                k=store.recall(M.lat,X,Y,few,hi,exact,led)
                if k: k[2]["held"]+=1; best[:]=[k[0],k[1],None,M.how+[("law known",k[2]["seen"][0])]]; return True
            root.first=U
        if exact<1e-9 and not N.sized and N.look is not None:
            for M in U[:2]: # in its own units, with fewer quantities, the answer may obey a relation that could not be seen before
                if 0<M.d<5 and not np.any(M.A[tr[:1000]]==0): 
                    t1=time.process_time(); e=obeys_somehow(M.U[tr[:1000]],M.A[tr[:1000]],{1:7,2:6,3:6,4:4}[M.d],noise); led.append(("a relation" if e else "no relation",time.process_time()-t1,0.))
                    if e and offer(Raw(" ".join(M.V[int(t[1:])] if t[0]=="x" and t[1:].isdigit() else t for t in e.split())),M.wrap,M.how+[("a relation",)]): return True
        if N.d==1: U=U or []; z=curve(N,N.V[0]); 
        else: z=False
        if z: return True
        for ways in (lambda:idle(N,.01),lambda:pairs(N,min(.2,max(.02,60*N.err))),lambda:U[:3]) if N.sized else (lambda:idle(N,min(.03,max(1e-3,3*N.err))) if N.d>1 else [],lambda:pairs(N,min(.12,max(.01,40*N.err))) if N.err>1e-4 and N.d>2 else [],lambda:[M for M in shifts(N,max(1e-3,min(15*N.err,.02))) if M.how[-1][0]=="shift"][:2] if N.d>1 else [],lambda:[join(N,o_) for o_ in differences(N,max(3e-3,min(40*N.err,.03)))[:2]] if N.d>1 else [],lambda:U[:3],lambda:peel(N,max(1e-3,min(3*N.err,.01)))[:2],lambda:undress(N,max(1.5e-3,min(10*N.err,.01))) if exact<1e-9 and 1<N.d<4 and all(isinstance(v,str) for v in N.V) else [],lambda:[join(N,o_) for o_ in standins(N,max(3e-3,min(30*N.err,.02)))[:2]] if N.d>1 else [],lambda:[M for M in shifts(N,max(1e-3,min(15*N.err,.02))) if M.how[-1][0]!="shift"][:1] if N.d>1 else []):
            for M in ways():
                M.err=N.err; M.loose=N.sized or getattr(N,"loose",False); z=go(M,depth+1)
                if z is not False: return z
        if N.d==1 or not clear or N.sized: return False
        right=False
        if N.look is None: # fewer quantities than when it was looked at: look again, only at them
            G=look(N); e0,N.err=N.err,max(G.v**.5,blur); log(f"  looked again at {N.d}: {G.v:.0e}   ({time.process_time()-t0:.2f} s)")
            if G.v>(3e-2 if getattr(N,"loose",False) else max(30*e0**2,1e-7)): ends.append((N.d+.5,N)); return False
            seen.discard(key[:2]+(True,False)); return go(N,depth)
        if not U and deep and isinstance(N.look,Turned): N.err=max(look(N).v**.5,blur) # places have to be judged near or far: for that the plain look is needed
        if not U and deep and G_ok(N) and still(N,X,tr[:900],tr,store,left,led,offer,sub,log,seed): return True
        if not U: ends.append((N.d,N)); return None if depth else False
        return False
    def G_ok(N): return N.look.v<(3e-2 if N.d==2 else 3e-3)
    alt=getattr(root,"alt",None); ok=None
    for R0 in ([root] if alt is None else [root,alt] if fv<3e-3 else [alt,root]):
        if ok is not True: ok=go(R0)
    if wordy and not early and ok is not True and left()>.2*sec: bywords() # the eye saw it but could not say it
    out=done(); out["ends"]=ends; out["look"]=F; out["root"]=root; return out
def remember(r,X,names,store,frm):
    """what was understood is kept: the pieces as curves, the law under the pattern of its units"""
    if not r["exact"]: return []
    kept=[]
    if isinstance(r["pieces"],Raw): # words that stood in a relation have held once more
        for c in store.curves.values():
            m=[z for z in c["e"].split() if z[0]=="F"]
            if m and all(z in r["e"].split() for z in m): c["held"]+=1; c["seen"]=(c["seen"]+[frm])[-6:]
    def walk(p):
        if isinstance(p,Sum): walk(p.a); walk(p.b); return
        if isinstance(p,Over): [walk(v) for v in p.V]; return
        if isinstance(p,Raw) or p is None: return
        q=value(X,str(p.arg)); kept.append(store.learn(" ".join(p.h),p.curve,float(np.quantile(q,.02)),float(np.quantile(q,.98)),frm,r["cpu"])); walk(p.arg)
    walk(r["pieces"]); U=getattr(r.get("root"),"first",[]) if r.get("root") is not None else []; 
    if U and not any(h[0]=="law known" for h in r["how"]): kept.append(store.keep(r["e"],U[0],X,frm,r["cpu"],names))
    elif not U and not kept and np.all(X!=0): kept.append(store.product(r["e"],X,frm,r["cpu"],names))
    store.log.append(dict(frm=frm,cpu=round(r["cpu"],3),how=[h[0] for h in r["how"]])); return kept
def rooted(X,Y,e):
    """where a law belongs among what is known: what stays the same in it when units change"""
    from types import SimpleNamespace; d=X.shape[1]; u=X[:300]; I=np.eye(d)*1e-5; a=value(u,e); g=np.stack([(value(u*(1+q),e)-value(u*(1-q),e))/(2e-5*np.where(u[:,j]==0,1,u[:,j])) for j,q in enumerate(I)],1); N=Node([f"x{j}" for j in range(d)],X,Y,u,a,g,lambda e:e)
    return SimpleNamespace(first=units(N,1e-6) if np.all(np.isfinite(g)) and np.all(u!=0) and np.all(a!=0) else [])
def fewrows(X,Y,names,store,most=60,only=None,sec=2.):
    """rows too few or too rough to read a law from can still say which of the known laws it is, for only the scales of a known law are open: every law with as many quantities, judged on rows it did not see -> [(share missed, formula, law)]"""
    from scipy.optimize import least_squares
    t0=time.process_time(); d=X.shape[1]; n=len(Y); fold=np.random.default_rng(0).permutation(n)%5; med=np.median(np.abs(X),0); vy=np.var(Y)+1e-300; O=[]; k=0; same=lambda l:sorted(l.get("names",[]))==sorted(names)
    def outside(l): # a law that turned out to hold only where it was found is not offered elsewhere
        if not l.get("only"): return False
        if not same(l): return True
        i=[names.index(v) for v in l["names"]]; lo,hi=np.quantile(X,[.1,.9],0)[:,i]; w=np.array(l["hi"])-np.array(l["lo"]); return bool(np.any(hi>np.array(l["hi"])+.1*w) or np.any(lo<np.array(l["lo"])-.1*w))
    for L in only or sorted((l for D in store.laws.values() for l in D if l["on"] and len(l["size"])==d and not outside(l)),key=lambda l:(not same(l),-l["held"])):
        F=list(L["free"]); S=np.array(L["size"])
        for m in [[names.index(v) for v in L["names"]]] if same(L) else itertools.permutations(range(d)): # quantity i of the law is quantity m[i] here
            if k>=most or time.process_time()-t0>sec: break # a great many laws may be known
            k+=1; Z=X[:,list(m)]
            def at(s,i): q=np.ones(d); q[F]=np.exp(s); return np.nan_to_num(value(Z[i]*q,L["e"]),nan=1e30,posinf=1e30,neginf=-1e30)
            size=lambda s,i:(lambda v:(v@Y[i])/(v@v+1e-300))(at(s,i))
            def fitted(i,starts):
                if not F: return np.zeros(0)
                R=[least_squares(lambda s:np.clip((size(s,i)*at(s,i)-Y[i])/vy**.5,-1e6,1e6),s0,method="lm",max_nfev=60) for s0 in starts]; return min(R,key=lambda r:r.cost).x
            q=np.arange(n); g=[np.arange(-24,24.1,.6)]*1 if len(F)==1 else [np.arange(-9,9.1,1.5)]*len(F); c0=np.log(S/med[list(m)]); c0=c0[F]-(np.mean(np.delete(c0,F)) if len(F)<d else 0.) if len(F)==1 else c0[F] # units may be any: first a walk over all sizes
            s=fitted(q,[np.array(w) for w in sorted(itertools.product(*g),key=lambda w:(lambda v:float(np.mean((v*(v@Y)/(v@v+1e-300)-Y)**2)) if np.all(np.abs(v)<1e30) else 9e99)(at(np.array(w),q)))[:3]] if F else []); p=np.empty(n)
            for f in range(5): a=np.flatnonzero(fold!=f); b=np.flatnonzero(fold==f); z=fitted(a,[s]); p[b]=size(z,a)*at(z,b)
            c=np.ones(d); c[F]=np.exp(s); i=np.arange(n); O.append((float(np.mean((p-Y)**2)/vy)," ".join(f"x{m[int(t[1:])]} {float(c[int(t[1:])])!r} *" if t[0]=="x" and t[1:].isdigit() else t for t in L["e"].split())+f" {float(size(s,i))!r} *",L))
    return sorted(O,key=lambda o:o[0])[:5]
