"""The eye: what is a relation made of? One smooth look at it, and its slopes say it all at once:
  units      stretch some quantities together and the answer only gets a factor: then everything is measured in a few of them
  stand-ins  when the rate at which two quantities can stand in for each other depends on these two alone, they act as one: u = a(x) + b(y)
What is left cannot be taken apart: a curve of one quantity, seldom a surface of two. Only that is worth looking for, knowing and keeping (store.py).
The relation may be a table, a law that a network learned inside a whole, or anything that can be asked: all that is needed are values and slopes."""
import sys,os,math,itertools,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path.append(H+"/../prototype2")
from scipy.linalg import cho_factor,cho_solve
from scipy.optimize import minimize
class Smooth:
    """a smooth curve through a table: what a network of endless width would learn, but at once. Every quantity has its own width"""
    def __init__(s,X,Y,log=False,n0=200,n1=1000,seed=0,its=40,floor=1e-10):
        r=np.random.default_rng(seed); s.log=log; U=s.U(X); s.m,s.s=U.mean(0),U.std(0)+1e-300; s.my,s.sy=Y.mean(),Y.std()+1e-300; Z=(U-s.m)/s.s; T=(Y-s.my)/s.sy; n,d=Z.shape; i=r.choice(n,min(n0,n),replace=False); z,t=Z[i],T[i]; m=len(t)
        def nll(p):
            l=np.exp(-p[:d]); a=np.exp(2*p[d]); q=np.exp(2*p[d+1])+floor*a; A=z*l; G=A@A.T; D=np.diag(G); K=a*np.exp(-.5*np.maximum(D[:,None]+D[None]-2*G,0)); C=K.copy(); C[np.diag_indices(m)]+=q
            try: c=np.linalg.cholesky(C)
            except np.linalg.LinAlgError: return 1e25,np.zeros_like(p)
            Ci=np.linalg.inv(c); Ci=Ci.T@Ci; al=Ci@t; W=np.outer(al,al)-Ci; WK=W*K; f=.5*t@al+np.log(np.diag(c)).sum(); w=WK.sum(1); g=np.empty(d+2); g[:d]=-((w@(A*A))-np.einsum("ij,ij->j",A,WK@A)); g[d]=-WK.sum(); g[d+1]=-np.trace(W)*np.exp(2*p[d+1]); return f+((p[:d]-1)**2).sum()/18,g+np.r_[(p[:d]-1)/9,0,0]
        o=minimize(nll,np.r_[np.full(d,.7),.5,-7.],jac=True,method="L-BFGS-B",bounds=[(-2.5,6)]*d+[(-3,6),(-11,0.)],options=dict(maxiter=its)); p=o.x; s.l=np.exp(-p[:d]); s.a=np.exp(2*p[d]); s.noise=math.exp(p[d+1])*s.sy; j=r.choice(n,min(n1,n),replace=False); s.Z=Z[j]*s.l; K=s.k(s.Z,s.Z); K[np.diag_indices(len(j))]+=np.exp(2*p[d+1])+floor*s.a; s.al=cho_solve(cho_factor(K,lower=True,overwrite_a=True),T[j])
    def U(s,X): return np.log(np.abs(X)+1e-300) if s.log else X
    def k(s,A,B): return s.a*np.exp(-.5*np.maximum((A*A).sum(1)[:,None]+(B*B).sum(1)[None]-2*A@B.T,0))
    def __call__(s,X): return s.k((s.U(X)-s.m)/s.s*s.l,s.Z)@s.al*s.sy+s.my
    def slopes(s,X): A=(s.U(X)-s.m)/s.s*s.l; K=s.k(A,s.Z)*s.al; g=(K@s.Z-A*K.sum(1)[:,None])*s.l/s.s*s.sy; return g/X if s.log else g
class Look:
    """the table seen by its values or by its sizes, whichever foretells hidden rows best"""
    def __init__(s,X,Y,XV,YV,enough=1e-9,**k):
        pos=np.all(X>0) and np.all(XV>0); one=np.all(Y>0) and np.all(YV>0) or np.all(Y<0) and np.all(YV<0); s.v=np.inf; vy=np.var(YV)+1e-300; sg=np.sign(Y[0])
        for lx,ly in ([(1,1)] if pos and one else [])+([(1,0)] if pos else [])+([(0,1)] if one else [])+[(0,0)]:
            F=Smooth(X,np.log(np.abs(Y)) if ly else Y,bool(lx),**k); p=F(XV); p=sg*np.exp(np.clip(p,-700,700)) if ly else p; v=float(np.mean((p-YV)**2)/vy)
            if v<s.v: s.v,s.F,s.ly,s.sg=v,F,ly,sg
            if v<enough: break
    def __call__(s,X): p=s.F(X); return s.sg*np.exp(p) if s.ly else p
    def slopes(s,X): g=s.F.slopes(X); return g*s(X)[:,None] if s.ly else g
# ---------------------------------------------------------------- plain numbers and products of powers
def simple(v,tol,top=4):
    for q in range(1,top+1):
        n=round(v*q)
        if abs(v-n/q)<=tol: return n/q
    return None
def prod(U,b): return np.prod(np.sign(U)**(np.abs(b)%2==1)*np.abs(U)**b,1)
def pw(e,v): a=float(abs(v)); e=e if a==1 else f"{e} sq" if a==2 else f"{e} cube" if a==3 else f"{e} sqrt" if a==.5 else f"{e} {a!r} ^"; return e+" inv" if v<0 else e
def times(b,V):
    o=None
    for k,v in sorted([(k,v) for k,v in enumerate(b) if v],key=lambda z:-z[1]): o=pw(V[k],v) if o is None else f"{o} {pw(V[k],v)} *" if v>0 else f"{o} {pw(V[k],-v)} /"
    return o or "1.0"
def plain(N,d,tol):
    """a basis of the null directions in plain numbers: some quantities serve as units, all others are measured in them"""
    m=len(N); best=None
    for piv in itertools.combinations(range(d),m):
        B=N[:,piv]
        if abs(np.linalg.det(B))<1e-4: continue
        E=np.linalg.solve(B,N); e=np.array([[simple(v,min(tol*(1+abs(v)),.1)) if abs(v)<6.2 else None for v in r] for r in E],object)
        if any(v is None for v in e.ravel()): continue
        e=e.astype(float); c=np.abs(e).sum()+2*(np.abs(e-np.round(e))>1e-9).sum()+.3*(e<0).sum()+20*np.abs(E-e).max()
        if best is None or c<best[0]: best=(c,piv,e)
    return best
def pattern(e):
    """which quantities stretch together, said without choosing units: the projection on the stretches. The same law with its quantities renamed or measured otherwise has the same pattern -> (key, matrix)"""
    P=e.T@np.linalg.solve(e@e.T,e); r=np.round(P,4)+0.; rows=sorted(tuple([r[i,i]]+sorted(r[i])) for i in range(len(r)-1)); return f"{e.shape[1]-1}:{len(e)}:"+";".join(",".join(f"{v:g}" for v in w) for w in rows)+"|"+",".join(f"{v:g}" for v in np.sort(r[-1])),r
def matches(P,Q,most=8):
    """renamings of quantities that carry pattern P into pattern Q"""
    d=len(P)-1; sig=lambda M,i:(M[i,i],M[i,-1])+tuple(np.sort(M[i])); a=[sig(P,i) for i in range(d)]; b=[sig(Q,i) for i in range(d)]; out=[]
    def go(m):
        if len(out)>=most: return
        i=len(m)
        if i==d: out.append(tuple(m)); return
        for j in range(d):
            if j not in m and np.allclose(a[i],b[j],atol=1e-3) and all(abs(P[i,k]-Q[j,m[k]])<1e-3 for k in range(i)): go(m+[j])
    go([]); return out
# ---------------------------------------------------------------- a relation on its way to its pieces
class Node:
    """quantities as formulas of the first ones (V), their values in all rows (U) and the answer there (A); u, a, g: places where the slopes are known, the answer and its slopes; wrap: how the whole answer is made from this one"""
    def __init__(s,V,U,A,u,a,g,wrap,how=()): s.V,s.U,s.A,s.u,s.a,s.g,s.wrap,s.how=V,U,A,u,a,g,wrap,list(how)
    d=property(lambda s:s.u.shape[1])
def stretches(N):
    A=np.c_[N.u*N.g,-N.a]; n=np.sqrt((A**2).sum(1)); A=A/(n+.02*np.sqrt(np.mean(n**2)))[:,None]; _,s,v=np.linalg.svd(A/np.sqrt(len(A)),full_matrices=False); return s,v
def units(N,tol):
    """-> smaller nodes, the one with most units first"""
    d=N.d; s,W=stretches(N); n=len(s); out=[]
    for m in range(min(d,n),0,-1):
        if s[n-m]>tol or np.any(N.a==0): continue
        b=plain(W[n-m:],d,max(.02,min(6*s[n-m]/max(s[n-m-1],1e-9),.1)) if m<n else .05)
        if b is None: continue
        _,piv,e=b; rest=[j for j in range(d) if j not in piv]; P=np.zeros((d,d+1)); P[list(piv)]=e
        if any(np.any(N.U[:,p]==0) for p in piv): continue
        q=lambda U:np.stack([U[:,j]/prod(U,P[:,j]) for j in rest],1) if rest else np.zeros((len(U),0)); fr=lambda U:prod(U,P[:,d]); pre=times(P[:,d],N.V); F=fr(N.u); w0=N.wrap
        out.append(Node([times(np.eye(d)[j]-P[:,j],N.V) for j in rest],q(N.U),N.A/fr(N.U),q(N.u),N.a/F,np.stack([N.g[:,j]*prod(N.u,P[:,j])/F for j in rest],1) if rest else np.zeros((len(N.u),0)),w0 if pre=="1.0" else (lambda e,pre=pre,w0=w0:w0(f"{e} {pre} *")),N.how+[("units",m,float(s[n-m]),float(s[n-m-1]) if m<n else 1.)])); out[-1].lat=e; out[-1].rest=rest
    return out
class Basis:
    """a few smooth shapes over one quantity (over its size where it has one sign), made independent on the places at hand"""
    def __init__(s,q,K=7): s.log=bool(np.all(q>0) and q.max()/q.min()>1.5); z=np.log(q) if s.log else q; s.lo,s.hi=z.min(),z.max()+1e-300; s.K=K; Q,s.R=np.linalg.qr(s.raw(q)); s.Q=Q*np.sqrt(len(q)); s.R=s.R/np.sqrt(len(q))
    def raw(s,q): z=np.log(np.abs(q)+1e-300) if s.log else q; return np.polynomial.chebyshev.chebvander(np.clip(2*(z-s.lo)/(s.hi-s.lo)-1,-1.3,1.3),s.K-1)
    def __call__(s,q): return np.linalg.solve(s.R.T,s.raw(q).T).T
class Curve1:
    """a curve that has no name yet: a sum of shapes, and the area under it"""
    def __init__(s,B,c,lo,hi): 
        s.x=np.geomspace(lo,hi,400) if B.log else np.linspace(lo,hi,400); y=B(s.x)@c; from scipy.interpolate import CubicSpline; s.f=CubicSpline(s.x,y); s.F=s.f.antiderivative(); s.k=1/(np.std(s.F(s.x))+1e-300)
    def __call__(s,q): return s.F(np.clip(q,s.x[0],s.x[-1]))+s.f(np.clip(q,s.x[0],s.x[-1]))*(q-np.clip(q,s.x[0],s.x[-1]))
def standins(N,tol,K=7):
    """-> smaller nodes: two quantities that act only through a(x) + b(y). a' and b' solve g_x b'(y) = g_y a'(x), which is linear in both"""
    d=N.d; out=[]; B=[Basis(N.u[:,j],K) for j in range(d)]; sc=[np.std(N.u[:,j])+1e-300 for j in range(d)]
    for i,j in itertools.combinations(range(d),2):
        gi,gj=N.g[:,i]*sc[i],N.g[:,j]*sc[j]; w=1/(np.sqrt(gi**2+gj**2)+.03*np.sqrt(np.mean(gi**2+gj**2))); M=np.c_[(gi*w)[:,None]*B[j].Q,-(gj*w)[:,None]*B[i].Q]; _,s,v=np.linalg.svd(M/np.sqrt(len(M)),full_matrices=False)
        if s[-1]>tol*s[0] or s[-1]>.2*s[-2]: continue
        cj,ci=v[-1][:K],v[-1][K:]; Pj,Pi=B[j].Q@cj/sc[j],B[i].Q@ci/sc[i]; out.append((float(s[-1]/s[0]),float(s[-1]/s[-2]),i,j,ci/sc[i],cj/sc[j],Pi,Pj,B[i],B[j]))
    return sorted(out,key=lambda o:o[0]*(1+0*o[1]))
def aspower(q,P):
    """is this slope c q^p with a plain p? -> (p,c,miss)"""
    if not(np.all(q>0) or np.all(q<0)) or not(np.all(P>0) or np.all(P<0)): 
        for p in(0,1,2,3): 
            c=(P@q**p)/((q**p)@(q**p)); m=np.sqrt(np.mean((P-c*q**p)**2)/np.mean(P**2))
            if m<.02: return p,c,m
        return None
    x,y=np.log(np.abs(q)),np.log(np.abs(P)); A=np.c_[np.ones(len(x)),x]; b=np.linalg.lstsq(A,y,rcond=None)[0]; m=np.sqrt(np.mean((A@b-y)**2)); p=simple(b[1],max(3*m,.01),3)
    if p is None or m>.02: return None
    c=np.exp(np.mean(y-p*x))*np.sign(P[0]*(np.sign(q[0])**p if float(p).is_integer() else 1)); return p,c,m
def join(N,o):
    """act on a stand-in: the two become one. Where the pieces are powers they get their name at once; else they stay curves without a name, to be read later"""
    bad,gap,i,j,ci,cj,Pi,Pj,Bi,Bj=o; rest=[l for l in range(N.d) if l not in(i,j)]; ui,uj=N.u[:,i],N.u[:,j]; a,b=aspower(ui,Pi),aspower(uj,Pj)
    if a and b: # c_i q_i^p dq_i + c_j q_j^r dq_j
        (p,c1,m1),(r,c2,m2)=a,b; k=c2/c1; t=3*max(m1,m2,bad)+1e-9; q=simple(abs(k),t*abs(k)); k=float(math.copysign(q,k)) if q else k
        if p==-1 and r==-1 and float(k).is_integer(): e=np.zeros(N.d); e[i],e[j]=1,k; f=lambda U:prod(U,e); V=times(e,N.V); gu=N.g[:,i]*ui/f(N.u)
        else:
            z=lambda x,p:np.log(np.abs(x)) if p==-1 else (np.sign(x)**(p+1) if float(p).is_integer() else 1)*np.abs(x)**(p+1)/(p+1); s=lambda e,p:f"{e} abs log" if p==-1 else e if p==0 else f"{pw(e,p+1)} {float(1/(p+1))!r} *"
            f=lambda U:z(U[:,i],p)+k*z(U[:,j],r); V=f"{s(N.V[i],p)} {s(N.V[j],r)} {float(k)!r} * +"; gu=N.g[:,i]/((np.sign(ui)**p if float(p).is_integer() else 1)*np.abs(ui)**p)
        return Node([N.V[l] for l in rest]+[V],np.c_[N.U[:,rest],f(N.U)],N.A,np.c_[N.u[:,rest],f(N.u)],N.a,np.c_[N.g[:,rest],gu],N.wrap,N.how+[("stand-in",bad,(N.V[i],N.V[j]))])
    fi,fj=Curve1(Bi,ci,ui.min(),ui.max()),Curve1(Bj,cj,uj.min(),uj.max()); f=lambda U:fi(U[:,i])+fj(U[:,j]); w=np.abs(N.g[:,i])*np.std(ui)>np.abs(N.g[:,j])*np.std(uj); gu=np.where(w,N.g[:,i]/np.where(w,Pi,1),N.g[:,j]/np.where(w,1,Pj)); return Node([N.V[l] for l in rest]+[("curves",N.V[i],fi,N.U[:,i],N.V[j],fj,N.U[:,j])],np.c_[N.U[:,rest],f(N.U)],N.A,np.c_[N.u[:,rest],f(N.u)],N.a,np.c_[N.g[:,rest],gu],N.wrap,N.how+[("stand-in by curves",bad,(N.V[i],N.V[j]))])
def peel(N,tol):
    """a term that can be taken off: when the slope by one quantity is a product of powers, so is the term it comes from, and what remains does not know that quantity -> smaller nodes"""
    d=N.d; out=[]
    if d<2 or not np.all(N.U!=0): return out
    L=np.log(np.abs(N.u)); keep=np.ones(len(L),bool)
    for i in range(d):
        g=N.g[:,i]; k=np.abs(g)>1e-3*np.median(np.abs(g)); sg=np.sign(g[k])*np.prod([1.]) 
        if k.sum()<.9*len(g): continue
        y=np.log(np.abs(g[k])); A=np.c_[np.ones(k.sum()),L[k]]; b=np.linalg.lstsq(A,y,rcond=None)[0]; m=np.median(np.abs(A@b-y))
        if m>10*tol: continue
        e=[simple(v,max(5*m,.004),3) for v in b[1:]]
        if any(v is None or abs(v)>6 for v in e) or e[i]==-1: continue
        e=np.array(e,float); c=np.exp(np.median(y-L[k]@e)); s=np.sign(g[k])*np.sign(prod(N.u[k],e))
        if abs(np.mean(s))<.99: continue
        c=float(c*np.sign(np.mean(s))/(e[i]+1)); q=simple(c,5*m*abs(c)+1e-7) ; c=float(q) if q else c; b=e.copy(); b[i]+=1; T=lambda U:c*prod(U,b); t=times(b,N.V); w0=N.wrap; rest=[j for j in range(d) if j!=i]; a=N.a-T(N.u)
        if np.std(a)<1e-9*np.std(N.a): continue
        g2=np.stack([N.g[:,j]-T(N.u)*b[j]/N.u[:,j] for j in rest],1); out.append((m,Node([N.V[j] for j in rest],N.U[:,rest],N.A-T(N.U),N.u[:,rest],a,g2,(lambda e_,t=t,c=c,w0=w0:w0(f"{e_} {t} {c!r} * +")),N.how+[("peel",float(m),t)])))
    return [n for _,n in sorted(out,key=lambda o:o[0])]
# ---------------------------------------------------------------- the shape that was seen, learned as a small network of curves
class Web:
    """A = h(a(x)+b(y)), a and b may again be such: every curve a few numbers, all adjusted together on the table itself. If it foretells hidden rows worse than the first look, the shape was wrong; if not, its curves are now exact enough to be read"""
    def __init__(s,N,tr,hi,K=13,its=30):
        s.c=[]; s.N=N; cols=[]
        def add(V):
            if isinstance(V,str): j=next(k for k,(v,_) in enumerate(cols) if v is V) if any(v is V for v,_ in cols) else -1; return j
            return None
        s.cols=cols; s.K=K; s.root=s.plant(N.V[0],N.U[:,0]); u=s.val(s.root,tr); s.h=s.curve(u,None,N.A[tr],False); s.tr,s.hi=tr,hi; s.fit(its)
    def curve(s,x,of,y,log=None):
        log=bool(np.all(x>0) and x.max()/x.min()>1.5) if log is None else log; z=np.log(x) if log else x; m=.03*(z.max()-z.min())+1e-300; c=dict(log=log,lo=z.min()-m,hi=z.max()+m,of=of); B=s.B(c,x); c["w"]=np.linalg.lstsq(B,y,rcond=None)[0]; s.c.append(c); return c
    def z(s,c,x): return np.clip(2*((np.log(np.maximum(x,1e-300)) if c["log"] else x)-c["lo"])/(c["hi"]-c["lo"])-1,-1.02,1.02)
    def B(s,c,x): return np.polynomial.chebyshev.chebvander(s.z(c,x),s.K-1)
    def dB(s,c,x): z=s.z(c,x); D=np.stack([np.polynomial.chebyshev.chebval(z,np.polynomial.chebyshev.chebder(np.eye(s.K)[k])) if k else 0*z for k in range(s.K)],1); return D*2/(c["hi"]-c["lo"])/(x if c["log"] else 1)[:,None] if c["log"] else D*2/(c["hi"]-c["lo"])
    def plant(s,V,U):
        """-> a sum of two curves over quantities or over other sums"""
        _,Vi,fi,Ui,Vj,fj,Uj=V; o=[]; k=1/(np.std(fi(Ui)+fj(Uj))+1e-300)
        for W,f,X in((Vi,fi,Ui),(Vj,fj,Uj)):
            sub=None if isinstance(W,str) else s.plant(W,X); x=X if sub is None else s.val(sub,slice(None))*sub["back"][0]+sub["back"][1]; c=s.curve(X if sub is None else s.val(sub,slice(None)),(W,X) if sub is None else sub,f(X)*k); o.append(c)
        n=dict(parts=o,V=V); v=s.val(n,slice(None)); A=np.c_[v,np.ones(len(v))]; n["back"]=np.linalg.lstsq(A,U,rcond=None)[0]; return n
    def arg(s,c,i): return c["of"][1][i] if isinstance(c["of"],tuple) else s.val(c["of"],i)
    def val(s,n,i): return sum(s.B(c,s.arg(c,i))@c["w"] for c in n["parts"])
    def __call__(s,i): return s.B(s.h,s.val(s.root,i))@s.h["w"]
    def jac(s,i):
        u=s.val(s.root,i); Bh=s.B(s.h,u); J=[Bh]; own=[s.h]
        def down(n,g):
            for c in n["parts"]:
                x=s.arg(c,i); J.append(s.B(c,x)*g[:,None]); own.append(c)
                if not isinstance(c["of"],tuple): down(c["of"],g*(s.dB(c,x)@c["w"]))
        down(s.root,s.dB(s.h,u)@s.h["w"]); return Bh@s.h["w"],np.concatenate(J,1),own
    def fit(s,its):
        i,A=s.tr,s.N.A[s.tr]; sc=np.std(A)+1e-300; mu=1e-3; p,J,own=s.jac(i); r=(A-p)/sc; f=np.mean(r*r)
        for _ in range(its):
            G=J.T@J/sc**2/len(r); b=J.T@r/sc/len(r); ok=False; old=[c["w"].copy() for c in own]
            for _ in range(6):
                st=np.linalg.solve(G+(mu*np.diag(np.diag(G))+1e-13*np.trace(G)/len(G)*np.eye(len(G))),b); k=0
                for c,o in zip(own,old): c["w"]=o+st[k:k+s.K]; k+=s.K
                p2=s(i); f2=np.mean(((A-p2)/sc)**2)
                if np.isfinite(f2) and f2<f: ok=True; break
                mu*=8
            if not ok:
                for c,o in zip(own,old): c["w"]=o
                break
            mu=max(mu/10,1e-14); go=f2>.98*f or f2<1e-20; p,J,own=s.jac(i); r=(A-p)/sc; f=f2; u=s.val(s.root,i); 
            if u.min()<s.h["lo"] or u.max()>s.h["hi"]: s.c.remove(s.h) if s.h in s.c else None; s.h=s.curve(u,None,A,False); p,J,own=s.jac(i); r=(A-p)/sc; f=np.mean(r*r)
            if go: break
        s.v=float(np.mean((s(s.hi)-s.N.A[s.hi])**2)/(np.var(s.N.A[s.hi])+1e-300))
