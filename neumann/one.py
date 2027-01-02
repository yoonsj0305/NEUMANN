"""One relation instead of many formulas. When every quantity is looked at in the coordinate that suits it (a power of it, its logarithm, ...), a law may be nothing but one relation in which each quantity, the answer too, stands once at most: P(u1..ud) = w Q(u1..ud), P and Q sums of products. Then there is nothing to search: the numbers of the relation are found by least squares, all at once, and what nobody misses goes."""
import math,itertools,numpy as np
def col(x,kind,p,deg):
    """a quantity in its coordinate -> columns 1,u,.. and how they change with the coordinate's own number"""
    with np.errstate(all="ignore"):
        if kind=="p": u=np.log(x) if p==0 else x if p==1 else x*x if p==2 else np.abs(x)**p; du=u*np.log(np.abs(x)+1e-300) if p!=0 else np.zeros_like(x)
        elif kind=="e": u=np.exp(np.clip(p*x,-60,60)); du=x*u
        elif kind=="s": return np.stack([np.ones_like(x),np.sin(p*x),np.cos(p*x)],1),np.stack([np.zeros_like(x),x*np.cos(p*x),-x*np.sin(p*x)],1)
        C=[np.ones_like(x)]; D=[np.zeros_like(x)]
        for k in range(1,deg+1): D.append(k*C[-1]*du); C.append(C[-1]*u)
    return np.stack(C,1),np.stack(D,1)
def times(L): 
    B=L[0]
    for C in L[1:]: B=(B[:,:,None]*C[:,None,:]).reshape(len(B),-1)
    return B
ANS={"1":(lambda y:y,lambda y:np.ones_like(y)),"0":(lambda y:np.log(y),lambda y:1/y),"2":(lambda y:y*y,lambda y:2*np.abs(y)+1e-300)}
def seen_as(ans):
    """the answer in its coordinate, and how steep that is: itself, its logarithm (0), its square (2), any power (^p)"""
    if ans in ANS: return ANS[ans]
    q=float(ans[1:]); return (lambda y:np.abs(y)**q),(lambda y:abs(q)*np.abs(y)**(q-1)+1e-300)
def unseen_as(ans,v): return v if ans=="1" else np.exp(v) if ans=="0" else np.sqrt(np.maximum(v,0)) if ans=="2" else np.maximum(v,0)**(1/float(ans[1:]))
def as_words(ans,v): return v if ans=="1" else f"{v} exp" if ans=="0" else f"{v} abs sqrt" if ans=="2" else f"{v} abs {1/float(ans[1:])!r} ^"
class One:
    def __init__(s,X,y,sg,kinds,ps,degs,ans="1",keep=None,twice=False):
        s.twice=twice or keep is not None and len(keep)%3==0 and len(keep)//3*2!=0 and len(keep)==3*int(np.prod([3 if k=="s" else a+1 for k,a in zip(kinds,degs)])) # does the answer stand squared as well?
        s.X,s.y,s.sg,s.kinds,s.p,s.degs,s.ans=X,y,sg,list(kinds),np.array(ps,float),list(degs),ans; s.n,s.d=X.shape; f,g=seen_as(ans)
        with np.errstate(all="ignore"): s.w=f(y); s.h=1/(sg*g(y))
        s.C=[col(X[:,j],s.kinds[j],s.p[j],s.degs[j]) for j in range(s.d)]; s.B=times([c for c,_ in s.C]); s.m=s.B.shape[1]; s.keep=np.ones((2+s.twice)*s.m,bool) if keep is None else keep; s.c=None; s.f=np.inf
    def copy(s): t=One.__new__(One); t.__dict__.update(s.__dict__); t.p=s.p.copy(); t.keep=s.keep.copy(); t.C=list(s.C); return t
    def parts(s): K=s.keep[:s.m].sum(); return s.keep[:s.m],s.keep[s.m:2*s.m],K
    def cut(s): K=s.keep[:s.m].sum(); L=K+s.keep[s.m:2*s.m].sum(); return K,L # where the numbers of Q and of S begin
    def start(s,turns=4):
        """P - wQ = 0 is linear in the numbers: the direction that is missed least"""
        a,b,K=s.parts(); K,L=s.cut(); A=np.c_[s.B[:,a],-s.w[:,None]*s.B[:,b]]; q=np.ones(s.n); best=None
        if s.twice: k2=s.keep[2*s.m:]; A=np.c_[A,-(s.w*s.w)[:,None]*s.B[:,k2]]
        for _ in range(turns):
            Z=A*(s.h/q)[:,None]; z=np.linalg.norm(Z,axis=0)+1e-300
            try: c=np.linalg.eigh((Z/z).T@(Z/z))[1][:,0]/z if Z.shape[1]<s.n else np.linalg.svd(Z/z,full_matrices=False)[2][-1]/z
            except Exception: return s
            Q=s.B[:,b]@c[K:L]+(2*s.w*(s.B[:,k2]@c[L:]) if s.twice else 0.)
            if (Q<0).sum()>s.n/2: c,Q=-c,-Q
            f=s.miss(c)[0]
            if best is None or f<best[0]: best=(f,c)
            q=np.maximum(np.abs(Q),1e-3*np.median(np.abs(Q))+1e-300)
        s.f,s.c=best; return s
    def flat(s):
        """another start: nothing below the line but one"""
        a,b,K=s.parts(); A=s.B[:,a]*s.h[:,None]; z=np.linalg.norm(A,axis=0)+1e-300; c=np.linalg.lstsq(A/z,s.w*s.h,rcond=1e-10)[0]/z; q=np.zeros(s.keep[s.m:].sum()); q[0]=1.; s.c=np.r_[c,q]; s.f=s.miss(s.c)[0]; return s
    def torn(s):
        if s.c is None: return True
        Q=s.miss(s.c)[3]; return bool(np.any(Q>0) and np.any(Q<0))
    def miss(s,c,B=None):
        a,b,K=s.parts(); K,L=s.cut(); B=s.B if B is None else B
        with np.errstate(all="ignore"):
            P=B[:,a]@c[:K]; Q=B[:,b]@c[K:L]; v=P/Q if not s.twice else None
            if s.twice: R=B[:,s.keep[2*s.m:]]@c[L:]; F=P-s.w*Q-s.w*s.w*R; Q=Q+2*s.w*R; v=s.w+F/Q # one step to where the relation holds
            r=(s.w-v)*s.h; f=float(r@r)
        return (f if np.isfinite(f) else np.inf),r,v,Q
    def slope(s,free):
        a,b,K=s.parts(); f,r,v,Q=s.miss(s.c); t=s.h/Q; J=[s.B[:,a]*t[:,None],-s.B[:,b]*(v*t)[:,None]]; K,L=s.cut(); k2=s.keep[2*s.m:] if s.twice else None
        if s.twice: J.append(-s.B[:,k2]*(v*v*t)[:,None])
        for j in free: D=times([c if k!=j else e for k,(c,e) in enumerate(s.C)]); J.append((((D[:,a]@s.c[:K])-v*(D[:,b]@s.c[K:L])-(v*v*(D[:,k2]@s.c[L:]) if s.twice else 0.))*t)[:,None])
        return np.concatenate(J,1),r
    def settle(s,its=15,free=()):
        """all numbers together, the coordinates' own among them"""
        free=list(free); mu=1e-4
        if s.c is None: s.start()
        if not np.isfinite(s.f): return s
        for _ in range(its):
            s.c=s.c/np.linalg.norm(s.c); J,r=s.slope(free); z=np.linalg.norm(J,axis=0)+1e-300; J=J/z; H=J.T@J; g=J.T@r; k=len(s.c); hit=False
            for _ in range(6):
                try: st=np.linalg.solve(H+(mu+1e-10)*np.eye(len(H)),g)/z
                except Exception: mu*=10; continue
                c=s.c+st[:k]; t=s
                if free:
                    t=s.copy()
                    for j,e in zip(free,st[k:]):
                        lim=.5 if s.kinds[j]=="p" else .3*abs(s.p[j]); t.p[j]=np.clip(s.p[j]+np.clip(e,-lim,lim),-6,9); t.p[j]=t.p[j] if t.p[j]!=0 else 1e-3; t.C[j]=col(s.X[:,j],s.kinds[j],t.p[j],s.degs[j])
                    t.B=times([q for q,_ in t.C])
                f=t.miss(c)[0]
                if f<s.f: hit=True; break
                mu*=8
            if not hit: break
            small=f>s.f*(1-1e-5)-1e-9; s.__dict__.update(t.__dict__); s.c,s.f=c,f; mu=max(mu/10,1e-10)
            if small: break
        return s
    def chi(s): return np.inf if s.c is None else s.f/max(1,s.n-len(s.c)+1-sum(k!="p" or p not in(1.,2.) for k,p in zip(s.kinds,s.p)))
    def spare(s,ln):
        """what nobody misses goes: in the order in which it is missed least, as far as it can be foretold, then the numbers are settled again"""
        while len(s.c)>2:
            s.c=s.c/np.linalg.norm(s.c); J,_=s.slope([]); z=np.linalg.norm(J,axis=0)+1e-300; c=s.c*z; J=J/z; pin=int(np.argmax(np.abs(c))); I=[i for i in range(len(c)) if i!=pin]; V=np.linalg.pinv(J[:,I].T@J[:,I]+1e-13*np.eye(len(I)),hermitian=True); b=c[I].copy(); gone=[]; cost=0.; V=V.copy(); alive=list(range(len(I))); idx=np.flatnonzero(s.keep)
            while len(alive)>1:
                v=b[alive]**2/np.maximum(np.diag(V)[alive],1e-300)/2; a,bb,K=s.parts(); i=alive[int(np.argmin(v))]
                if v.min()>ln: break
                g=V[:,i]/V[i,i]; b=b-g*b[i]; V=V-np.outer(g,V[i]); alive.remove(i); gone.append(I[i])
            done=False
            while gone:
                kp=s.keep.copy(); kp[idx[gone]]=False
                if sum(bool(k.any()) for k in kp.reshape(-1,s.m))>1:
                    for from_ in (True,False):
                        t=s.copy(); t.keep=kp; t.f=np.inf; t.c=None
                        if from_: t.c=np.delete(s.c,gone); t.f=t.miss(t.c)[0]
                        if not np.isfinite(t.f): t.c=None
                        t.settle(6)
                        if t.f/2<s.f/2+ln*len(gone): s.__dict__.update(t.__dict__); done=True; break
                if done: break
                gone=gone[:len(gone)//2]
            if not done: break
        return s
    def more(s,ln):
        """is one of the absent ones missed after all?"""
        a,b,K=s.parts(); f,r,v,Q=s.miss(s.c); t=s.h/Q; J,_=s.slope([]); N=np.c_[tuple([s.B*t[:,None],-s.B*(v*t)[:,None]]+([-s.B*(v*v*t)[:,None]] if s.twice else []))][:,~s.keep]; q=np.linalg.qr(J/(np.linalg.norm(J,axis=0)+1e-300))[0]; z=np.linalg.norm(N,axis=0)+1e-300; N=N-q@(q.T@N); e=np.linalg.norm(N,axis=0); g=np.where(e>1e-5*z,(N.T@r)**2/np.maximum(e*e,1e-300),0.)/2; i=int(np.argmax(g)) if len(g) else -1
        if i<0 or g[i]<ln: return False
        u=s.copy(); k=np.flatnonzero(~s.keep)[i]; u.keep[k]=True; at=int(np.searchsorted(np.flatnonzero(u.keep),k)); u.c=np.insert(s.c,at,0.); u.f=s.f; u.settle(8)
        if u.f/2<s.f/2-ln: s.__dict__.update(u.__dict__); return True
        return False
    def told(s,X):
        B=times([col(X[:,j],s.kinds[j],s.p[j],s.degs[j])[0] for j in range(s.d)]); return unseen_as(s.ans,s.miss_(B))
    def said(s,sx,sy):
        """as a formula of the quantities as they were given: sx, sy: the sizes they were measured by"""
        def co(j,k): # the k-th column of quantity j
            x=f"x{j} {float(1/sx[j])!r} *" if sx[j]!=1 else f"x{j}"; p=float(s.p[j])
            if k==0: return ""
            if s.kinds[j]=="s": return f"{x} {p!r} * {'sin' if k==1 else 'cos'}"
            if s.kinds[j]=="e": return f"{x} {p*k!r} * exp"
            if p==0: return f"{x} abs log"+{1:"",2:" sq",3:" cube"}[k]
            q=p*k; c=float(sx[j]**-q); c=f" {c!r} *" if abs(c-1)>1e-12 else ""; x=f"x{j}" # a power carries its size outside
            return (x if q==1 else f"{x} sq" if q==2 else f"{x} cube" if q==3 else f"{x} sq sq" if q==4 else f"{x} abs sqrt" if q==.5 else f"{x} abs {q!r} ^")+c
        m=[c.shape[1] for c,_ in s.C]; a,b,K=s.parts(); names=[[co(j,k) for k in range(m[j])] for j in range(s.d)]; T=[" ".join(z+(" *" if i else "") for i,z in enumerate([z for z in t if z])) or "1.0" for t in itertools.product(*names)]
        K,L=s.cut(); c=s.c/s.c[K:][np.argmax(np.abs(s.c[K:]))]; plus=lambda I,v:" ".join(f"{T[i]} {float(x)!r} *"+(" +" if k else "") for k,(i,x) in enumerate(zip(I,v)))
        P=plus(np.flatnonzero(a),c[:K]); Q=plus(np.flatnonzero(b),c[K:L]) or "0.0"
        if s.twice:
            R=plus(np.flatnonzero(s.keep[2*s.m:]),c[L:]); P=P or "0.0"; u=s.side()*np.sign(s.c[K:][np.argmax(np.abs(s.c[K:]))]); v=f"{Q} -1.0 * {Q} sq {P} {R} * 4.0 * + abs sqrt {float(u)!r} * + {R} inv * 0.5 *"; return f"{as_words(s.ans,v)} {float(sy)!r} *"
        v=P if len(c)-K==1 and b[0] else f"{P} {Q} inv *"
        return f"{as_words(s.ans,v)} {float(sy)!r} *"
    def miss_(s,B):
        a,b,K=s.parts(); K,L=s.cut(); P=B[:,a]@s.c[:K]; Q=B[:,b]@s.c[K:L]
        if not s.twice: return P/Q
        R=B[:,s.keep[2*s.m:]]@s.c[L:]; return (-Q+s.side()*np.sqrt(np.maximum(Q*Q+4*P*R,0)))/(2*R)
    def side(s): return 1. if np.median(s.miss(s.c)[3])>0 else -1.
PLAIN=(1.,2.,3.,4.,.5,0.,1.5)
def begin(X,y,sg,kinds,p,degs,ans,its,free,twice=False):
    s=One(X,y,sg,kinds,p,degs,ans,twice=twice).settle(its,free)
    if s.torn() or s.chi()>1.3: t=One(X,y,sg,kinds,p,degs,ans,twice=twice).flat().settle(its+5,free); s=t if t.f<s.f or s.torn() and not t.torn() and t.chi()<1.5 else s
    return s
def bends(s): return [j for j in range(s.d) if s.kinds[j]!="p" or s.degs[j]==1 and np.all(s.X[:,j]>0)] # whose coordinate has a number of its own
def sought(X,y,sg,kinds,degs,ans,p0=None,log=None,starts=(1.,2.,4.,.5),enough=1.15,twice=False):
    """the relation with every quantity in a coordinate of this kind -> One, all its numbers in it"""
    d=X.shape[1]; p=[1.]*d if p0 is None else list(p0); s=begin(X,y,sg,kinds,p,degs,ans,20,(),twice); free=bends(s)
    if s.chi()>enough and free:
        t=s.copy().settle(25,free); s=t if t.f<s.f else s
        for _ in range(2): # another start for one of them
            if s.chi()<1.3: break
            C=[begin(X,y,sg,kinds,[q if k==j else v for k,v in enumerate(s.p)],degs,ans,5,free,twice) for j in free if kinds[j]=="p" for q in starts if abs(q-s.p[j])>.3]
            if not C: break
            t=min(C,key=lambda t:t.f); t.settle(20,free)
            if t.f<.7*s.f: s=t
            else: break
    if log: log(f"      {ans} {[k+str(a) for k,a in zip(kinds,degs)]} chi {s.chi():.2f} {np.round(s.p,2)}")
    return s
def rounded(s,ln,again=()):
    """numbers of the coordinates that may as well be plain are plain"""
    free=bends(s)
    for j in free:
        for q in sorted(PLAIN+(-1.,-2.,-.5)+tuple(again),key=lambda q:abs(q-s.p[j])) if s.kinds[j]=="p" else []:
            if s.p[j]==q or abs(s.p[j]-q)>.45: continue
            p=s.p.copy(); p[j]=q; t=One(s.X,s.y,s.sg,s.kinds,p,s.degs,s.ans,s.keep.copy(),s.twice); t.settle(8,[i for i in free if s.p[i] not in PLAIN and i!=j])
            if t.f/2<s.f/2+ln: s.__dict__.update(t.__dict__); break
    return s
def weighs(s,ln): return s.f/2+ln*numbers(s)
def thinned(s,ln):
    s.spare(ln)
    for _ in range(3):
        if not s.more(ln): break
        s.spare(ln)
    return rounded(s,ln).spare(ln)
def grown(s,at,ln,p=None,most=14):
    """the other way round: from a law of a single product, one term after another as long as one is missed"""
    k=np.zeros_like(s.keep); k[at]=True; k[s.m]=True; t=One(s.X,s.y,s.sg,s.kinds,s.p if p is None else p,s.degs,s.ans,k,s.twice).start(); free=[j for j in bends(s)]
    if not np.isfinite(t.f): return None
    t.settle(12,free)
    while len(t.c)<most and t.chi()>1. and t.more(ln): t.settle(6,free)
    return t
def plainly(s,ln):
    """the plainest of the relations that tell the rows as well: numbers that may as well be plain are plain, numbers that nobody misses are none. It is come to from above, everything there and less and less, and from below, one product and more and more"""
    was=s.copy(); s=thinned(rounded(s,ln),ln); C=[s]
    for p in ([None] if np.all(was.p==1) else [None,np.where([k=="p" for k in was.kinds],1.,was.p)]):
        if numbers(min(C,key=lambda t:weighs(t,ln)))<4: break
        t=grown(was,was.m-1,ln,p)
        if t is not None and t.chi()<1.3*max(1.,was.chi()): C.append(thinned(t,ln))
    return min(C,key=lambda t:weighs(t,ln))
CHOICE=.5
def price(n,d):
    """what a number costs: how sharply so many rows know it, and that it was chosen among so many that could stand there"""
    return .5*math.log(n)+CHOICE*math.log(2**(d+1))
def numbers(s): return len(s.c)-1+sum(k!="p" or p not in PLAIN for k,p in zip(s.kinds,s.p))
