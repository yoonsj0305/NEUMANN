"""The answer behind a veil. A law may be one plain relation between the quantities and something that nobody measured and of which the answer is only the outward look: w(answer) = P(u1..ud). Nobody says what w is. It is taken for any smooth curve at all and found together with the relation: if that tells the rows, there is such an inner quantity. Only then is its curve given a name, as short as it can be (powers, exponentials, logarithms, shares of a whole, one after another), and the name is a word from then on: the next law is asked about it straight away."""
import math,itertools,numpy as np
from one import col,times,PLAIN,price
# --- the curve itself
class Veil:
    def __init__(s,X,y,sg,k=7,q=None):
        """q: the answer may be measured by powers of the quantities themselves before it is looked at"""
        s.n,s.d=X.shape; s.q=np.zeros(s.d) if q is None else np.array(q,float); m=np.exp(np.log(np.abs(X)+1e-300)@s.q); m=m/np.median(m); s.X,s.y,s.raw=X,y*m,(y,sg); s.sg=np.broadcast_to(sg,(s.n,)).astype(float)*m; y=s.y; s.log=bool(np.all(y>4*s.sg) and y.max()/y.min()>4); z=np.log(y) if s.log else y; lo,hi=z.min(),z.max(); s.at=(lo,hi); t=(2*z-lo-hi)/(hi-lo); s.k=k; s.F,G=s.cheb(t); s.D=G*(2/(hi-lo))*(1/y if s.log else np.ones_like(y))[:,None]; s.a=None; s.p=None; s.f=np.inf; s.keep=np.ones(2**s.d,bool)
    def cheb(s,t):
        T=[np.ones_like(t),t]; U=[np.zeros_like(t),np.ones_like(t)]
        for i in range(2,s.k+1): T.append(2*t*T[-1]-T[-2]); U.append(2*T[i-1]+2*t*U[-1]-U[-2])
        return np.stack(T[1:],1),np.stack(U[1:],1)
    def B(s,p,slope=False):
        C=[col(s.X[:,j],"p",p[j],1) for j in range(s.d)]; B=times([c for c,_ in C])[:,s.keep]
        return (B,[times([c if k!=j else e for k,(c,e) in enumerate(C)])[:,s.keep] for j in range(s.d)]) if slope else B
    def begin(s,p,a=None,turns=5):
        """for these coordinates: the curve and the relation that part the least, the steepness of the curve taken from the last turn"""
        B=s.B(p); B=B/np.linalg.norm(B,axis=0); best=(np.inf,None,None); g=(1/s.y if s.log else np.ones(s.n)) if a is None else s.D@a
        for _ in range(turns):
            h=1/(s.sg*np.maximum(np.abs(g),1e-3*np.median(np.abs(g)))); q=np.linalg.qr(B*h[:,None])[0]; A=s.F*h[:,None]; R=A-q@(q.T@A); o=h/np.linalg.norm(h); N=A-np.outer(o,o@A)
            try: L=np.linalg.cholesky(N.T@N+1e-9*np.trace(N.T@N)/s.k*np.eye(s.k)); i=np.linalg.inv(L); v,E=np.linalg.eigh(i@(R.T@R)@i.T); a=i.T@E[:,0]
            except Exception: break
            g=s.D@a
            if g.sum()<0: a,g=-a,-g
            f=s.miss(p,a)[0]
            if f<best[0]: best=(f,a,p)
        return best
    def miss(s,p,a,B=None):
        B=s.B(p) if B is None else B; w=s.F@a; g=s.D@a
        if np.any(g<=0): g=np.maximum(g,1e-2*np.median(np.abs(g))+1e-300)
        h=1/(s.sg*g); z=np.linalg.norm(B*h[:,None],axis=0)+1e-300
        try: c=np.linalg.lstsq(B*h[:,None]/z,w*h,rcond=1e-11)[0]/z
        except Exception: return np.inf,None,None,None
        r=(w-B@c)*h; f=float(r@r); return (f if np.isfinite(f) else np.inf),c,r,h
    def settle(s,p,a,its=12,free=True):
        p=np.array(p,float); f,c,r,h=s.miss(p,a); mu=1e-3; J_=[j for j in range(s.d) if (free is True or free and j in free) and np.all(s.X[:,j]>0)]
        for _ in range(its):
            B,dB=s.B(p,True); w=s.F@a; J=np.concatenate([-B*h[:,None],s.F*h[:,None]-(r*s.sg*h)[:,None]*s.D]+[-(dB[j]@c*h)[:,None] for j in J_],1); z=np.linalg.norm(J,axis=0)+1e-300; J=J/z; H=J.T@J; v=J.T@r; hit=False
            for _ in range(5):
                st=-np.linalg.solve(H+(mu+1e-9)*np.eye(len(H)),v)/z; m=len(c); a2=a+st[m:m+s.k]; p2=p.copy(); p2[J_]=np.clip(p[J_]+np.clip(st[m+s.k:],-.4,.4),-6,6) if J_ else p[J_]; p2[p2==0]=1e-3; t=s.miss(p2,a2)
                if t[0]<f: hit=True; break
                mu*=8
            if not hit: break
            small=t[0]>f*(1-1e-4); f,c,r,h=t; a=a2/np.linalg.norm(a2); p=p2; f,c,r,h=s.miss(p,a); mu=max(mu/8,1e-9)
            if small: break
        s.p,s.a,s.c,s.f=p,a,c,f; return s
    def chi(s): return s.f/max(1,s.n-len(s.c)-s.k+1-s.d)
    def turns(s): g=s.D@s.a; return bool((g<=0).mean()>.01)
    def copy(s): t=Veil.__new__(Veil); t.__dict__.update(s.__dict__); t.keep=s.keep.copy(); return t
    def thin(s,ln):
        """products that nobody misses go (the one that is always there is only where the curve begins)"""
        while s.keep.sum()>2:
            B=s.B(s.p); f,c,r,h=s.miss(s.p,s.a,B); J=np.c_[-B*h[:,None],s.F*h[:,None]-(r*s.sg*h)[:,None]*s.D]; z=np.linalg.norm(J,axis=0)+1e-300; V=np.linalg.pinv((J/z).T@(J/z)+1e-9*np.eye(len(z)),hermitian=True); m=len(c); v=(c*z[:m])**2/np.maximum(np.diag(V)[:m],1e-300)/2; I=np.flatnonzero(s.keep); o=[i for i in np.argsort(v) if I[i]!=0]; L=[int((v[o]<ln).sum()),1]; done=False
            for k in sorted({max(1,L[0]),max(1,L[0]//2),1},reverse=True):
                if k>s.keep.sum()-2: continue
                t=s.copy(); t.keep[I[o[:k]]]=False; t.settle(s.p,s.a,10)
                if t.f/2<s.f/2+ln*k: s.__dict__.update(t.__dict__); done=True; break
            if not done: break
        return s
    def products(s): M=np.array(list(itertools.product((0,1),repeat=s.d)))[s.keep]; return M
    def plain(s,ln):
        """its coordinates' numbers, as plain as the rows allow. Of a single product only their proportions count"""
        M=s.products()[1:]; free=[j for j in range(s.d) if M[:,j].any() and np.all(s.X[:,j]>0)]; G=PLAIN+(-1.,-2.,-3.,-.5,-1.5,-4.)
        if len(M)==1:
            C=[]
            for q in {abs(s.p[j]) for j in free if abs(s.p[j])>.05}:
                for u in(1.,2.,3.,.5):
                    p=s.p/q*u; r=np.array([min((g for g in G if g!=0),key=lambda g:abs(g-v)) if j in free else v for j,v in enumerate(p)]); r=np.where(np.abs(r-p)<.12,r,p); t=s.copy(); t.settle(r,s.a,12,False); C.append((t.f/2+ln*sum(v not in G for j,v in enumerate(r) if j in free)+.5*sum(abs(v)!=1 for j,v in enumerate(r) if j in free)+.2*(np.median(r)<0),t))
            return min(C,key=lambda z:z[0])[1] if C else s
        for j in free:
            for g in sorted(G,key=lambda g:abs(g-s.p[j])):
                if g==s.p[j] or abs(g-s.p[j])>.35: continue
                t=s.copy(); p=s.p.copy(); p[j]=g; rest=[i for i in free if p[i] not in G]; t.settle(p,s.a,12,rest)
                if t.f/2<s.f/2+ln: s.__dict__.update(t.__dict__); break
        return s
    def said(s,sx):
        """the inner quantity as a formula of the quantities as they were given, without where it begins"""
        o=[]
        for m,c in zip(s.products(),s.c):
            if not m.any(): continue
            L=[]
            for j in np.flatnonzero(m): p=float(s.p[j]); u=f"x{j} {float(1/sx[j])!r} *" if sx[j]!=1 else f"x{j}"; L.append(u if p==1 else f"{u} sq" if p==2 else f"{u} cube" if p==3 else f"{u} abs log" if p==0 else f"{u} inv" if p==-1 else f"{u} abs {p!r} ^")
            o.append(" ".join(L+["*"]*(len(L)-1))+("" if s.keep.sum()==2 else f" {float(c)!r} *"))
        return " ".join(o+["+"]*(len(o)-1))
def signs(s,most=3,turns=5,good=()):
    """which quantities stand above the line and which below? -> the best few starts"""
    d=s.d; seen={}
    def ask(p):
        k=tuple(p)
        if k not in seen: seen[k]=s.begin(np.array(p,float),turns=turns)
        return seen[k][0]
    if not np.all(s.X>0): ask([1.]*d)
    elif d<4 and not good: [ask(p) for p in itertools.product((1.,-1.),repeat=d)]
    else:
        for p in list(good) or [[1.]*d,[-1.]*d]: # one after another turned over, as long as it gets better
            p=list(p); f=ask(p)
            for _ in range(d):
                C=[(ask(p[:j]+[-p[j]]+p[j+1:]),j) for j in range(d)]; g,j=min(C)
                if g>=f: break
                f=g; p=p[:j]+[-p[j]]+p[j+1:]
    return sorted((z for z in seen.values() if z[1] is not None),key=lambda z:z[0])[:most]
def measured(s):
    """is it the answer measured by one of the quantities (or by a power of it) that is behind a veil? One quantity after another is tried as its measure"""
    X,(y,sg)=s.X,s.raw; d=s.d; best=s
    for _ in range(d):
        C=[]; was=[list(np.where(best.p>=0,1.,-1.))]
        for j in range(d):
            for v in(-1.,1.): q=best.q.copy(); q[j]+=v; t=Veil(X,y,sg,7,q); C+=[(f,t,a,p) for f,a,p in signs(t,1,3,was if d>3 else ())]
        o=None
        for f,t,a,p in sorted(C,key=lambda z:z[0])[:4]:
            u=t.copy().settle(p,a,15); o=u if o is None or u.f<o.f else o
        if o is None or o.f>.7*best.f: break
        best=o
        if best.chi()<1.15: break
    return best
def veiled(X,y,sg,log=None):
    """is there something behind the answer of which the quantities make one plain sum of products? -> Veil"""
    s=Veil(X,y,sg); best=None
    for f,a,p in signs(s):
        t=s.copy().settle(p,a,25)
        if best is None or t.f<best.f: best=t
        if best.chi()<1.15: break
    if best is not None and best.chi()>1.3 and np.all(X>0): best=measured(best)
    if best is not None and best.chi()>1.15 and best.chi()<40: # a curve with more bends
        t=Veil(X,y,sg,12,best.q); f,a,p=t.begin(best.p)
        if a is not None: t.settle(p,a,25); best=t if t.f<.8*best.f else best
    if log and best: log(f"      behind a veil: chi {best.chi():.2f} {np.round(best.p,2)} measure {best.q} {best.turns()}")
    return best
def behind(X,Y,sg,W,K,log=None,most=None,enough=1.3):
    """a law in two steps: an inner quantity, and how the answer looks at it. The second step is a law of one quantity, and is asked for like any other law -> [(score, misses, formula, inner quantity)]"""
    from axiom import relate; from core import value
    from axiom import MOST; most=most or MOST; n,d=X.shape
    if d<2 or d>5: return []
    i=np.unique(np.linspace(0,n-1,min(n,most)).astype(int)); x,y=X[i],Y[i]; g=(np.broadcast_to(sg,(n,))[i]).astype(float); n=len(y); ln=price(n,d); sx=np.median(np.abs(x),0)+1e-300; sy=float(np.median(np.abs(y)))+1e-300; s=veiled(x/sx,y/sy,g/sy,log)
    if s is None or s.chi()>enough or s.turns(): return []
    s=s.thin(ln).plain(ln).thin(ln); o=[]
    if s.chi()>enough: return []
    z=s.said(sx)
    if log: log(f"      inner quantity: {z}  chi {s.chi():.2f}")
    v=value(x,z); v=v*(1 if np.median(v)>=0 else -1); z=z if np.median(value(x,z))>=0 else f"{z} -1.0 *"
    if not np.all(np.isfinite(v)): return []
    m=np.exp(np.log(np.abs(x)+1e-300)@s.q); R=relate(v[:,None],y*m,g*m,{**W,**{k:1 for k in('^0.5','^0.6666666666666666','^1.5','^0.3333333333333333')}},K,log); u="".join(f" x{j}"+{1.:"",2.:" sq",3.:" cube",-1.:" inv",-2.:" sq inv"}.get(-b,f" abs {float(-b)!r} ^")+" *" for j,b in enumerate(s.q) if b)
    for c,f,e,T in R[:3]: o.append((c+ln*(s.keep.sum()-2+sum(p not in PLAIN for p in s.p))+2*d+ln*np.sum(s.q!=0),f," ".join(f"{z}" if t=="x0" else t for t in e.split())+u,[T,z]))
    return o
