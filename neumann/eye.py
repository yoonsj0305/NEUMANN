"""The eye: what is a relation made of? One smooth look at it, and its slopes say it all at once:
  units      stretch some quantities together and the answer only gets a factor: then everything is measured in a few of them
  stand-ins  when the rate at which two quantities can stand in for each other depends on these two alone, they act as one: u = a(x) + b(y)
What is left cannot be taken apart: a curve of one quantity, seldom a surface of two. Only that is worth looking for, knowing and keeping (store.py).
The relation may be a table, a law that a network learned inside a whole, or anything that can be asked: all that is needed are values and slopes."""
import sys,os,math,itertools,time; [os.environ.setdefault(k,"1") for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS")]; import numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H] if H not in sys.path else []
from scipy.linalg import cho_factor,cho_solve
from scipy.optimize import minimize
class Smooth:
    """a smooth curve through a table: what a network of endless width would learn, but at once. Every quantity has its own width"""
    def __init__(s,X,Y,log=False,n0=200,n1=1000,seed=0,its=40,floor=1e-10,p0=None):
        r=np.random.default_rng(seed); s.log=np.broadcast_to(np.asarray(log,bool),(X.shape[1],)); U=s.U(X); s.m,s.s=U.mean(0),U.std(0)+1e-300; s.my,s.sy=Y.mean(),Y.std()+1e-300; Z=(U-s.m)/s.s; T=(Y-s.my)/s.sy; n,d=Z.shape; i=r.choice(n,min(n0,n),replace=False); z,t=Z[i],T[i]; m=len(t)
        def nll(p):
            l=np.exp(-p[:d]); a=np.exp(2*p[d]); q=np.exp(2*p[d+1])+floor*a; A=z*l; G=A@A.T; D=np.diag(G); K=a*np.exp(-.5*np.maximum(D[:,None]+D[None]-2*G,0)); C=K.copy(); C[np.diag_indices(m)]+=q
            try: c=np.linalg.cholesky(C)
            except np.linalg.LinAlgError: return 1e25,np.zeros_like(p)
            Ci=np.linalg.inv(c); Ci=Ci.T@Ci; al=Ci@t; W=np.outer(al,al)-Ci; WK=W*K; f=.5*t@al+np.log(np.diag(c)).sum(); w=WK.sum(1); g=np.empty(d+2); g[:d]=-((w@(A*A))-np.einsum("ij,ij->j",A,WK@A)); g[d]=-WK.sum(); g[d+1]=-np.trace(W)*np.exp(2*p[d+1]); return f+((p[:d]-1)**2).sum()/18,g+np.r_[(p[:d]-1)/9,0,0]
        o=minimize(nll,np.r_[np.full(d,.7),.5,-7.] if p0 is None else p0,jac=True,method="L-BFGS-B",bounds=[(-2.5,6)]*d+[(-3,6),(-11,0.)],options=dict(maxiter=its)); p=o.x; s.p=p; s.l=np.exp(-p[:d]); s.a=np.exp(2*p[d]); s.noise=math.exp(p[d+1])*s.sy; j=r.choice(n,min(n1,n),replace=False); s.Z=Z[j]*s.l; K=s.k(s.Z,s.Z); K[np.diag_indices(len(j))]+=np.exp(2*p[d+1])+floor*s.a; s.al=cho_solve(cho_factor(K,lower=True,overwrite_a=True),T[j])
    def U(s,X): return np.where(s.log,np.log(np.abs(X)+1e-300),X) if s.log.any() else X
    def k(s,A,B): return s.a*np.exp(-.5*np.maximum((A*A).sum(1)[:,None]+(B*B).sum(1)[None]-2*A@B.T,0))
    def __call__(s,X): return s.k((s.U(X)-s.m)/s.s*s.l,s.Z)@s.al*s.sy+s.my
    def slopes(s,X): A=(s.U(X)-s.m)/s.s*s.l; K=s.k(A,s.Z)*s.al; g=(K@s.Z-A*K.sum(1)[:,None])*s.l/s.s*s.sy; return g/np.where(s.log,X,1.)
class Look:
    """the table drawn by values or by sizes, whichever foretells hidden rows best: a glance at every way, then a careful look at the best"""
    def __init__(s,X,Y,XV,YV,mixed=False,seed=0):
        d=X.shape[1]; k_=np.sort(np.abs(YV-np.median(YV))); vy=np.mean(k_[:max(2,int(.95*len(k_)))]**2)+1e-300; one=np.all(Y>0) and np.all(YV>0) or np.all(Y<0) and np.all(YV<0); s.sg=np.sign(Y[0]); pos=[j for j in range(d) if X[:,j].min()>0 and XV[:,j].min()>0]; full=lambda c:np.isin(np.arange(d),c); s.m0=m0=float(np.median(np.abs(Y)))+1e-300; there=lambda y,k:np.arcsinh(y/m0) if k==9 else np.log(np.abs(y)) if k==1 else np.abs(y)**k if k else y; back=lambda p,k:np.sinh(np.clip(p,-600,600))*m0 if k==9 else s.sg*np.exp(np.clip(p,-700,700)) if k==1 else np.where(p>0,s.sg*np.abs(p)**(1/k),np.nan) if k else p
        def miss(F,k):
            with np.errstate(all="ignore"): p=back(F(XV),k); g=np.isfinite(p); q=np.sort((p[g]-YV[g])**2); return float(np.mean(q[:max(1,int(.95*len(q)))])/vy) if g.mean()>.98 else np.inf # a few peaks do not decide
        seen=[]
        def glance(l,k):
            if any(np.array_equal(l,a) and k==b for _,a,b,_ in seen): return
            F=Smooth(X,there(Y,k),l,n0=130,n1=450,its=22,seed=seed); seen.append((miss(F,k),l,k,F.p))
        for l,k in ([(pos,1)] if pos and one else [])+([(pos,0)] if pos else [])+([((),1)] if one else [])+[((),0)]: 
            glance(full(list(l)),k)
            if seen[-1][0]<1e-8: break
        best=lambda:min(seen,key=lambda z:z[0])
        if mixed and best()[0]>1e-8 and 1<=len(pos)<=3: # some by value, some by size
            for m in range(1,len(pos)): [glance(full(list(c)),best()[2]) for c in itertools.combinations(pos,m)]
        if not one and best()[0]>1e-6: [glance(l,9) for l in {tuple(z[1]):z[1] for z in seen}.values()] # both signs and many sizes
        if one and best()[0]>1e-6: [glance(best()[1],k) for k in(-1.,-2.,2.)] # the answer turned over, or its square, may be the plainer thing
        v,l,s.ly,p=best(); s.F=Smooth(X,there(Y,s.ly),l,p0=p,n0=220,its=45,seed=seed); s.v=miss(s.F,s.ly)
        if 1.5*v<s.v: s.F=Smooth(X,there(Y,s.ly),l,n0=130,n1=1000,its=22,seed=seed); s.v=miss(s.F,s.ly)
        p=s(XV); s.off=1.5*float(np.nanmedian(np.abs(p-YV))); s.rel=1.5*float(np.nanmedian(np.abs(p-YV)/(np.abs(YV)+1e-300))) # how far off it is, usually
    def __call__(s,X): p=s.F(X); return np.sinh(np.clip(p,-600,600))*s.m0 if s.ly==9 else s.sg*np.exp(np.clip(p,-700,700)) if s.ly==1 else s.sg*np.abs(p)**(1/s.ly) if s.ly else p
    def slopes(s,X): g=s.F.slopes(X); return g*(np.cosh(np.clip(s.F(X),-600,600))*s.m0)[:,None] if s.ly==9 else g*s(X)[:,None] if s.ly==1 else g*(s(X)/(s.ly*s.F(X)))[:,None] if s.ly else g
class Turned:
    """when there are many quantities and the first look is rough: the same smooth curve, but it may choose the few products of powers that matter (a linear layer in front, learned with it), and a product of powers stands before the whole"""
    def __init__(s,X,Y,g,m,n0=200,n1=1000,its=300,seed=0,floor=1e-10):
        r=np.random.default_rng(seed); n,d=X.shape; s.pos=X.min(0)>0; s.sg=np.sign(Y[0]); U=s.U(X); s.m,s.s=U.mean(0),U.std(0)+1e-300; Z=(U-s.m)/s.s; T=np.log(np.abs(Y)); B=np.c_[np.ones(n),Z]; s.b=np.linalg.lstsq(B,T,rcond=None)[0]; T=T-B@s.b; s.sy=T.std()+1e-300; T=T/s.sy
        G=g*np.where(s.pos,X[:len(g)],1.)/Y[:len(g)][:,None]*s.s; G=G-np.median(G,0); G/=np.sqrt((G**2).sum(1,keepdims=True)+np.median((G**2).sum(1))); _,_,V=np.linalg.svd(G,full_matrices=False); i=r.choice(n,min(n0,n),replace=False); z,t=Z[i],T[i]; k=len(i)
        def nll(p):
            W=p[:d*m].reshape(d,m); a=np.exp(2*p[-2]); q=np.exp(2*p[-1])+floor*a; A=z@W; K2=A@A.T; D=np.diag(K2); K=a*np.exp(-.5*np.maximum(D[:,None]+D[None]-2*K2,0)); C=K.copy(); C[np.diag_indices(k)]+=q
            try: c=np.linalg.cholesky(C)
            except np.linalg.LinAlgError: return 1e25,np.zeros_like(p)
            Ci=np.linalg.inv(c); Ci=Ci.T@Ci; al=Ci@t; S=np.outer(al,al)-Ci; SK=S*K; f=.5*t@al+np.log(np.diag(c)).sum(); P=(z*SK.sum(1)[:,None]).T@z-z.T@(SK@z); return f+.5*(W**2).sum()/25,np.r_[(P@W+W/25).ravel(),-SK.sum(),-np.trace(S)*np.exp(2*p[-1])]
        o=min((minimize(nll,np.r_[(V[:m].T*c).ravel(),.5,-4.],jac=True,method="L-BFGS-B",bounds=[(None,None)]*(d*m)+[(-3,6),(-11,0.)],options=dict(maxiter=its)) for c in(.5,)),key=lambda o:o.fun); s.W=o.x[:d*m].reshape(d,m); s.a=np.exp(2*o.x[-2]); j=r.choice(n,min(n1,n),replace=False); s.Z=Z[j]@s.W; K=s.k(s.Z,s.Z); K[np.diag_indices(len(j))]+=np.exp(2*o.x[-1])+floor*s.a; s.al=cho_solve(cho_factor(K,lower=True,overwrite_a=True),T[j])
    U=lambda s,X:np.where(s.pos,np.log(np.maximum(X,1e-300)),X)
    k=Smooth.k
    def __call__(s,X): Z=(s.U(X)-s.m)/s.s; return s.sg*np.exp(np.clip(s.k(Z@s.W,s.Z)@s.al*s.sy+s.b[0]+Z@s.b[1:],-600,600))
    def slopes(s,X): Z=(s.U(X)-s.m)/s.s; A=Z@s.W; K=s.k(A,s.Z)*s.al; g=((K@s.Z-A*K.sum(1)[:,None])@s.W.T*s.sy+s.b[1:])/s.s; return g/np.where(s.pos,X,1.)*s(X)[:,None]
def turned(F,X,Y,XV,YV,seed=0,log=None):
    """-> a better look, or the same"""
    d=X.shape[1]
    if d<3 or not(np.all(Y>0) and np.all(YV>0) or np.all(Y<0) and np.all(YV<0)): return F
    e=lambda G:float((np.median(np.abs(np.log(np.abs(G(XV)/YV)+1e-300)))/(np.std(np.log(np.abs(YV)))+1e-300))**2); best,G0=e(F),F; g=F.slopes(X[:600])
    m=min(d-1,3)
    for r in range(3): # again from what was just seen, with other rows, as long as it is rough and helps
        try: G=Turned(X,Y,g,m,seed=seed+r,n0=200+60*r)
        except np.linalg.LinAlgError: continue
        v=e(G); log(f"    turned, {m} products of powers matter: {v:.0e} against {best:.0e}") if log else None
        if v<.5*best: G.v=float(np.mean((G(XV)-YV)**2)/np.var(YV)); G.e=v**.5; best,G0=v,G; g=G.slopes(X[:600])
        if best<1e-6 or v>1.5*best and r: break
    return G0
# ---------------------------------------------------------------- plain numbers and products of powers
def simple(v,tol,top=4):
    for q in range(1,top+1): # the less plain, the closer it has to be
        n=round(v*q)
        if abs(v-n/q)<=tol/q**1.5: return n/q if tol<=.2 else None # a plain number that anything would be close to says nothing
    return None
def prod(U,b): return np.prod(np.sign(U)**(np.abs(b)%2==1)*np.abs(U)**b,1)
def pw(e,v): a=float(abs(v)); e=e if a==1 else f"{e} sq" if a==2 else f"{e} cube" if a==3 else f"{e} sqrt" if a==.5 else f"{e} {a!r} ^"; return e+" inv" if v<0 else e
def times(b,V):
    o=None
    for k,v in sorted([(k,v) for k,v in enumerate(b) if v],key=lambda z:-z[1]): o=pw(V[k],v) if o is None else f"{o} {pw(V[k],v)} *" if v>0 else f"{o} {pw(V[k],-v)} /"
    return o or "1.0"
def plain(N,d,tol,poor=None):
    """a basis of the null directions in plain numbers: some quantities serve as units, all others are measured in them"""
    m=len(N); best=None
    for piv in itertools.combinations(range(d),m):
        B=N[:,piv]
        if abs(np.linalg.det(B))<1e-4: continue
        E=np.linalg.solve(B,N); e=np.array([[simple(v,min(tol*(1+abs(v)),.1)) if abs(v)<6.2 else None for v in r] for r in E],object)
        if any(v is None for v in e.ravel()): continue
        e=e.astype(float); c=np.abs(e).sum()+2*(np.abs(e-np.round(e))>1e-9).sum()+.3*(e<0).sum()+20*np.abs(E-e).max()+(sum(poor[j] for j in piv) if poor is not None else 0)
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
    def __init__(s,V,U,A,u,a,g,wrap,how=()): s.V,s.U,s.A,s.u,s.a,s.g,s.wrap,s.how=V,U,A,u,a,g,wrap,list(how); s.look=None; s.sized=False
    d=property(lambda s:s.U.shape[1])
def stretches(N):
    A=np.c_[N.u*N.g,-N.a]; n=np.sqrt((A**2).sum(1)); A=A/(n+.02*np.sqrt(np.mean(n**2)))[:,None]; _,s,v=np.linalg.svd(A/np.sqrt(len(A)),full_matrices=False); return s,v
def units(N,tol):
    """-> smaller nodes, the one with most units first"""
    d=N.d; s,W=stretches(N); n=len(s); out=[]; poor=[4. if N.U[:,j].min()*N.U[:,j].max()<=0 else .15*math.log(np.abs(N.U[:,j]).max()/np.abs(N.U[:,j]).min()) for j in range(d)]
    for m in range(min(d,n),0,-1):
        if s[n-m]>tol or np.any(N.a==0): continue
        b=plain(W[n-m:],d,max(.02,min(6*s[n-m]/max(s[n-m-1],1e-9),.1)) if m<n else .05,poor)
        if b is None: continue
        _,piv,e=b; rest=[j for j in range(d) if j not in piv]; P=np.zeros((d,d+1)); P[list(piv)]=e
        if any(np.any(N.U[:,p]==0) for p in piv): continue
        q=lambda U:np.stack([U[:,j]/prod(U,P[:,j]) for j in rest],1) if rest else np.zeros((len(U),0)); fr=lambda U:prod(U,P[:,d]); pre=times(P[:,d],N.V); F=fr(N.u); w0=N.wrap
        out.append(Node([times(np.eye(d)[j]-P[:,j],N.V) for j in rest],q(N.U),N.A/fr(N.U),q(N.u),N.a/F,np.stack([N.g[:,j]*prod(N.u,P[:,j])/F for j in rest],1) if rest else np.zeros((len(N.u),0)),w0 if pre=="1.0" else (lambda e,pre=pre,w0=w0:w0(f"{e} {pre} *")),N.how+[("units",m,float(s[n-m]),float(s[n-m-1]) if m<n else 1.)])); out[-1].lat=e; out[-1].rest=rest
    return out
def idle(N,tol):
    """quantities on which nothing depends -> [smaller node]"""
    r=np.median(np.abs(N.g),0)*(np.quantile(N.u,.9,0)-np.quantile(N.u,.1,0)); k=[j for j in range(N.d) if r[j]>tol*r.max()]
    return [Node([N.V[j] for j in k],N.U[:,k],N.A,N.u[:,k],N.a,N.g[:,k],N.wrap,N.how+[("idle",[N.V[j] for j in range(N.d) if j not in k])])] if 0<len(k)<N.d else []
def pairs(N,tol):
    """for a rough look: two quantities at a time. If the answer's growth rates by x and by y always differ by plain numbers, the two act as one product, or one of them only stands in front -> [smaller node]"""
    if np.any(N.u==0) or np.any(N.a==0): return []
    d=N.d; E=np.eye(d); L=N.u*N.g/N.a[:,None]; L=L[np.isfinite(L).all(1)]; L=L[np.argsort((L**2).sum(1))[:int(.95*len(L))]]; Q=[(E[j],L[:,j]) for j in range(d)]; front=np.zeros(d); did=[]; big=np.sqrt(np.mean(L**2)); near=lambda z,t:simple(z,t) if abs(z)<6.2 else None
    while len(Q)>1:
        c=[]
        for i,(e,l) in enumerate(Q):
            m=np.median(l); s=1.5*np.median(np.abs(l-m)); k=near(m,max(4*s,.02))
            if s<tol*big and k is not None: c.append((s/big,i,None,0.,k))
        for i,j in itertools.permutations(range(len(Q)),2):
            a,b=Q[i][1],Q[j][1]; sa,sb=np.std(a),np.std(b)
            if sb<5*tol*big or sa<5*tol*big: continue
            w=np.ones(len(a)); M=np.c_[b,np.ones(len(b))]
            for _ in range(6): z=np.linalg.lstsq(M*w[:,None],a*w,rcond=None)[0]; r=a-M@z; w=1/np.sqrt(1+(r/(2*np.median(np.abs(r))+1e-300))**2)
            s=1.5*np.median(np.abs(r))/sa; rho=near(z[0],max(4*s,.03)); 
            if s>tol*4 or not rho: continue
            m=np.median(a-rho*b); k=near(m,max(4*s*sa,.03)); s=1.5*np.median(np.abs(a-rho*b-(k or 0)))/sa
            if k is not None and s<tol*4: c.append((s+.02*tol*(abs(rho)!=1)+.02*tol*(k!=0),i,j,rho,k))
        if not c: break
        s,i,j,rho,k=min(c); front+=k*Q[i][0]; did.append((round(float(s),4),i,j,rho,k))
        if j is not None: Q[j]=(Q[j][0]+rho*Q[i][0],(Q[j][1]+rho*(Q[i][1]-k))/(1+rho*rho))
        Q.pop(i)
    if not did or any(np.any(N.U[:,j]==0) and any(e[j]<0 for e in [e_ for e_,_ in Q]+[-front]) for j in range(d)): return []
    q=lambda U:np.stack([prod(U,e) for e,_ in Q],1); pre=times(front,N.V); w0=N.wrap; u=q(N.u); F=prod(N.u,front); a=N.a/F; G=np.stack([(N.u*N.g/N.a[:,None]@e-front@e)/(e@e) for e,_ in Q],1)*a[:,None]/u
    M=Node([times(e,N.V) for e,_ in Q],q(N.U),N.A/prod(N.U,front),u,a,G,w0 if pre=="1.0" else (lambda e,pre=pre,w0=w0:w0(f"{e} {pre} *")),N.how+[("pairs",len(did),did)]); return [M]
def shifts(N,tol):
    """two quantities moved together only move the answer: then only their difference matters (scales with a zero of their own choosing) -> smaller nodes"""
    d=N.d; out=[]; sc=np.std(N.u,0)+1e-300; sy=np.std(N.a)+1e-300; G=N.g*sc/sy; w=1/(np.sqrt((G**2).sum(1)+1e-3*np.mean((G**2).sum(1))))
    for i,j in itertools.permutations(range(d),2): # x_i -> x_i + t, x_j -> x_j + k t, answer -> answer + c t
        if i>j: continue
        M=np.c_[G[:,[i,j]],-np.ones(len(G))]*w[:,None]; _,s,v=np.linalg.svd(M/np.sqrt(len(M)),full_matrices=False)
        if s[-1]>tol*s[0] or s[-1]>.05*s[-2]: continue
        b=v[-1]*np.r_[sc[[i,j]],sy]; m=np.abs(v[-1])
        if m[0]<1e-2 or m[2]<1e-2 or m[1]<1e-2: continue
        k,c=b[1]/b[0],b[2]/b[0]; t=max(4*s[-1]/s[-2]+1e-7,min(.05,15*getattr(N,'err',0.))); p_=[simple(z,t*max(abs(z),1)) for z in(k,c)]; k,c=[float(y or z) for y,z in zip(p_,(k,c))]; w0=N.wrap; rest=[l for l in range(d) if l!=i]; Ui=lambda U:U[:,i]; V=[N.V[l] if l!=j else f"{N.V[j]} {N.V[i]} {-k!r} * +" for l in rest]; q=lambda U:np.stack([U[:,l]-(k*U[:,i] if l==j else 0) for l in rest],1)
        out.append((float(s[-1]/s[0]),Node(V,q(N.U),N.A-c*N.U[:,i],q(N.u),N.a-c*N.u[:,i],N.g[:,rest],(lambda e,c=c,x=N.V[i],w0=w0:w0(f"{e} {x} {c!r} * +")),N.how+[("shift" if all(p_) else "shift~",float(s[-1]/s[0]),(N.V[i],N.V[j]))])))
    return [n for _,n in sorted(out,key=lambda o:o[0])]
class Basis:
    """a few smooth shapes over one quantity (over its size where it has one sign), made independent on the places at hand"""
    def __init__(s,q,K=7): s.log=bool(np.all(q>0) and q.max()/q.min()>1.5); z=np.log(q) if s.log else q; s.lo,s.hi=z.min(),z.max()+1e-300; s.K=min(K,max(2,len(np.unique(q))-1)); Q,s.R=np.linalg.qr(s.raw(q)); s.Q=Q*np.sqrt(len(q)); s.R=s.R/np.sqrt(len(q))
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
        k=B[j].Q.shape[1]; cj,ci=v[-1][:k],v[-1][k:]; Pj,Pi=B[j].Q@cj/sc[j],B[i].Q@ci/sc[i]; out.append((float(s[-1]/s[0]),float(s[-1]/s[-2]),i,j,ci/sc[i],cj/sc[j],Pi,Pj,B[i],B[j]))
    return sorted(out,key=lambda o:o[0]*(1+0*o[1]))
def joins(N,O):
    """each stand-in; where its pieces are only roughly powers, first as the curves they are"""
    out=[]
    for o in O:
        a,b=aspower(N.u[:,o[2]],o[6]),aspower(N.u[:,o[3]],o[7]); out+=[join(N,o,True)] if a and b and max(a[2],b[2])>8*o[0]+1e-6 else []; out.append(join(N,o))
    return out
def differences(N,tol):
    """stand-ins of the plainest kind: only the sum or the difference of two quantities matters. Over a narrow range a power cannot be told from a line, so the line is asked for first"""
    o_=[]
    for o in standins(N,5*tol):
        a,b=o[6],o[7]; ma,mb=a.mean(),b.mean(); t=max(4*o[0],tol)
        if o[1]<.1 and np.std(a)<t*abs(ma) and np.std(b)<t*abs(mb) and abs(abs(mb/ma)-1)<t: o_.append((*o[:6],np.ones(len(a)),np.full(len(b),float(np.sign(mb/ma))),*o[8:]))
    return o_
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
def join(N,o,curves=False):
    """act on a stand-in: the two become one. Where the pieces are powers they get their name at once; else they stay curves without a name, to be read later"""
    bad,gap,i,j,ci,cj,Pi,Pj,Bi,Bj=o; rest=[l for l in range(N.d) if l not in(i,j)]; ui,uj=N.u[:,i],N.u[:,j]; a,b=aspower(ui,Pi),aspower(uj,Pj)
    if a and b and not curves: # c_i q_i^p dq_i + c_j q_j^r dq_j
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
        c=float(c*np.sign(np.mean(s))/(e[i]+1)); q=simple(c,5*m*abs(c)+1e-7) ; c=c0=float(q) if q else c; b=e.copy(); b[i]+=1; T=lambda U:c*prod(U,b); t=times(b,N.V); w0=N.wrap; rest=[j for j in range(d) if j!=i]; 
        if d==2 and not q: # what remains is a curve of one quantity: then the whole table says how much of the term there is
            j=rest[0]; z=N.U[:600,j]; z=np.log(z) if z.min()>0 and z.max()/z.min()>1.5 else z; B=np.c_[prod(N.U[:600],b),np.polynomial.chebyshev.chebvander(2*(z-z.min())/np.ptp(z)-1,18)]; w,r=np.linalg.lstsq(B,N.A[:600],rcond=None)[:2]; c=float(w[0]) if len(r) and r[0]<1e-14*600*np.var(N.A) else c
        a=N.a-T(N.u)
        if np.std(a)<1e-9*np.std(N.a): continue
        g2=np.stack([N.g[:,j]-T(N.u)*b[j]/N.u[:,j] for j in rest],1); out.append((m,Node([N.V[j] for j in rest],N.U[:,rest],N.A-T(N.U),N.u[:,rest],a,g2,(lambda e_,t=t,c=c,w0=w0:w0(f"{e_} {t} {c!r} * +")),N.how+[("peel" if q or c!=c0 else "peel~",float(m),t)])))
    return [n for _,n in sorted(out,key=lambda o:o[0])]
def undress(N,tol,gap=2e-4):
    """a plain power of one quantity in front of everything: with it taken off, two quantities may turn out to act only through one stand-in. Only what stands out by itself counts, and only if nothing did without it -> smaller nodes"""
    out=[]
    if any(o[1]<10*gap for o in standins(N,tol)[:1]): return out
    for i in range(N.d):
        if N.U[:,i].min()*N.U[:,i].max()<=0: continue
        for p in (1.,-1.,2.,-2.,.5,-.5):
            f=np.abs(N.u[:,i])**-p; a=N.a*f; g=N.g*f[:,None]; g[:,i]-=p*a/N.u[:,i]; w0=N.wrap; M=Node(N.V,N.U,N.A*np.abs(N.U[:,i])**-p,N.u,a,g,(lambda e,v=N.V[i],p=p,w0=w0:w0(f"{e} {v} {p!r} ^ *")),N.how+[("size in front",i,p)])
            for o in standins(M,tol)[:1]: out+=[(o[0],M,o)] if o[1]<gap else []
    return [z for _,M,o in sorted(out,key=lambda o:o[0])[:2] for z in joins(M,[o])]
# ---------------------------------------------------------------- the shape that was seen, learned as a small network of curves
class Web:
    """A = h(a(x)+b(y)), a and b may again be such: every curve a few numbers, all adjusted together on the table itself. If it foretells hidden rows worse than the first look, the shape was wrong; if not, its curves are now exact enough to be read"""
    def __init__(s,N,tr,hi,K=19,its=60):
        s.N=N; s.K=K; s.tr,s.hi=tr,hi; s.root=s.plant(N.V[0],N.U[:,0]); own=s.curves(s.root); w0=[c["w"].copy() for c in own]; best=None
        for d in(None,(1,3e-3),(-1,3e-3),(1,1e-4),(-1,1e-4)): # the last curve may hurry at one of its ends
            [c.update(w=w.copy()) for c,w in zip(own,w0)]; u=s.val(s.root,tr); r=np.ptp(u); s.h=s.frame(u,None if d is None else (d[0],(u.min()-r*d[1]) if d[0]>0 else u.max()+r*d[1])); s.h["w"]=np.linalg.lstsq(s.B(s.h,u),N.A[tr],rcond=None)[0]; s.fit(its)
            if best is None or s.f<best[0]: best=(s.f,s.v,dict(s.h),[c["w"].copy() for c in own])
            if s.f<1e-15: break
        s.f,s.v,s.h=best[:3]; s.__dict__.pop("cov",None); [c.update(w=w) for c,w in zip(own,best[3])]
    def doubt(s,c,k):
        """how far off this curve may be at rows k, given how exactly the whole table is met (what only moves or stretches all curves together does not count)"""
        if not hasattr(s,"cov"): p,J,s.own=s.jac(s.tr); l,V=np.linalg.eigh(J.T@J); g=l>1e-13*l[-1]; s.cov=(V[:,g]/l[g])@V[:,g].T*(max(s.f,s.v)*np.var(s.N.A[s.tr])+1e-300)
        i=next(i for i,o in enumerate(s.own) if o is c); B=s.B(c,s.arg(c,k)); B=B-B.mean(0); C=s.cov[i*s.K:(i+1)*s.K,i*s.K:(i+1)*s.K]; return float(np.mean(np.einsum("ij,jk,ik->i",B,C,B)))
    def curves(s,n): return [q for c in n["parts"] for q in [c]+([] if isinstance(c["of"],tuple) else s.curves(c["of"]))]
    # a curve: numbers w for a few smooth shapes over z, where z is x itself or the logarithm of its distance from some place
    def frame(s,x,m): z=x if m is None else np.log(m[0]*(x-m[1])); d=.03*(z.max()-z.min())+1e-300; return dict(m=m,lo=z.min()-d,hi=z.max()+d)
    def z(s,c,x): return np.clip(2*((x if c["m"] is None else np.log(np.maximum(c["m"][0]*(x-c["m"][1]),1e-300)))-c["lo"])/(c["hi"]-c["lo"])-1,-1.02,1.02)
    def B(s,c,x): return np.polynomial.chebyshev.chebvander(s.z(c,x),s.K-1)
    def dB(s,c,x): T=s.B(c,x); D=np.zeros_like(T); D[:,1]=1; z=s.z(c,x); [D.__setitem__((slice(None),k),2*T[:,k-1]+2*z*D[:,k-1]-D[:,k-2]) for k in range(2,s.K)]; return D*2/(c["hi"]-c["lo"])*(1 if c["m"] is None else 1/(x-c["m"][1])[:,None])
    def curve(s,x,of,y): c=s.frame(x,(1,0.) if np.all(x>0) and x.max()/x.min()>1.5 else None); c["of"]=of; c["w"]=np.linalg.lstsq(s.B(c,x),y,rcond=None)[0]; return c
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
        i,A=s.tr,s.N.A[s.tr]; sc=np.std(A)+1e-300; mu=1e-3; slow=0; p,J,own=s.jac(i); r=(A-p)/sc; f=np.mean(r*r)
        for _ in range(its):
            G=J.T@J/sc**2/len(r); b=J.T@r/sc/len(r); ok=False; old=[c["w"].copy() for c in own]; dg=np.diag(np.diag(G)+1e-9*np.trace(G)/len(G)); ey=1e-14*np.trace(G)/len(G)*np.eye(len(G))
            for _ in range(8):
                st=np.linalg.solve(G+mu*dg+ey,b); k=0
                for c,o in zip(own,old): c["w"]=o+st[k:k+s.K]; k+=s.K
                u=s.val(s.root,i); z=u if s.h["m"] is None else s.h["m"][0]*(u-s.h["m"][1]); c=s.h if np.all(z>0) or s.h["m"] is None else None; c=c if c is None or np.all(np.abs(2*((z if s.h["m"] is None else np.log(z))-c["lo"])/(c["hi"]-c["lo"])-1)<=1) else s.frame(u,s.h["m"]); c=c or s.frame(u,None); B=s.B(c,u); w=np.linalg.lstsq(B,A,rcond=None)[0]; f2=np.mean(((A-B@w)/sc)**2) # the outer curve follows at once
                if np.isfinite(f2) and f2<f: ok=True; s.h.update(c); s.h["w"]=w; break
                mu=mu*6+1e-15
            if not ok:
                for c,o in zip(own,old): c["w"]=o
                break
            mu=max(mu/8,1e-15); slow=slow+1 if f2>.9*f else 0; f=f2; p,J,own=s.jac(i); r=(A-p)/sc
            if slow>5 or f<1e-22: break
        s.f=f; e=np.abs(s(s.hi)-s.N.A[s.hi]); s.v=float((1.5*np.median(e))**2/(np.var(s.N.A[s.hi])+1e-300))
def settle(X,A,e,value,numbers_,design,its=25,good=1e-20):
    """a formula whose numbers are only roughly known: adjust them until the answer can be had from it linearly in the shapes that design(q) gives, whatever their weights may be -> (formula, how far off it stays, weights, which design)"""
    t=e.split(); ks=numbers_(t); vy=np.var(A)+1e-300; best=None
    def res(th,d):
        u=t[:]; [u.__setitem__(k,repr(float(v))) for k,v in zip(ks,th)]; q=value(X," ".join(u))
        if not np.all(np.isfinite(q)) or np.ptp(q)==0: return None,None
        B=d(q); w=np.linalg.lstsq(B,A,rcond=None)[0]; return A-B@w,w
    th=np.array([float(t[k]) for k in ks]); c=[(np.mean(r*r)/vy,i) for i,(r,_) in enumerate(res(th,d) for d in design) if r is not None]
    for f0,i in sorted(c)[:2]:
        d=design[i]; p=th.copy(); r,w=res(p,d); f=np.mean(r*r)/vy; mu=1e-3
        for n in range(its):
            J=[]
            for k in range(len(p)): q=p.copy(); h_=1e-6*max(abs(p[k]),1e-3); q[k]+=h_; z,_=res(q,d); J.append((z-r)/h_ if z is not None else 0*r)
            if not J: break
            S=np.maximum(np.abs(p),1e-3); J=np.stack(J,1)*S; G=J.T@J; ok=False
            for _ in range(6):
                try: st=np.linalg.solve(G+mu*np.diag(np.diag(G)+1e-300)+1e-13*np.trace(G)*np.eye(len(p)),-J.T@r)*S
                except np.linalg.LinAlgError: break
                z,w2=res(p+st,d); f2=np.mean(z*z)/vy if z is not None else 9
                if f2<f: ok=True; break
                mu*=10
            if not ok: break
            p=p+st; slow=f2>.5*f; r,f,w=z,f2,w2; mu=max(mu/10,1e-14)
            if f<good or slow and n>5: break
        if best is None or f<best[0]: best=(f,p,w,d)
        if f<1e-18: break
    if best is None: return e,9.,None,None
    u=t[:]; [u.__setitem__(k,repr(float(v))) for k,v in zip(ks,best[1])]; return " ".join(u),float(best[0]),best[2],best[3]
def anycurve(K=17):
    """designs for: the answer is some curve of q"""
    C=np.polynomial.chebyshev.chebvander
    def make(d):
        def f(q): r=np.ptp(q); z=(q-q.min())/r if d is None else np.log(q-q.min()+r*d[1]) if d[0]>0 else np.log(q.max()-q+r*d[1]); return C((z-z.min())/np.ptp(z)*2-1,K)
        return f
    return [make(d) for d in(None,(1,3e-3),(-1,3e-3),(1,3e-2),(-1,3e-2),(1,1e-4),(-1,1e-4))]
def anyfactor(y,offset,K=15):
    """design for: the answer is q times some curve of y, plus perhaps some other curve of y"""
    s=np.log(y) if y.min()>0 and y.max()/y.min()>1.5 else y; T=np.polynomial.chebyshev.chebvander(2*(s-s.min())/np.ptp(s)-1,K); return [lambda q:np.c_[T*q[:,None],T] if offset else T*q[:,None]],T
