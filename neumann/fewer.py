"""Does a law really depend on that many quantities? If some can be stretched together, each by its own power, and the answer only follows by a power as well, then they stand in the law only as a product: a symmetry, and what it leaves unchanged is the quantity that counts. Nobody gives units. It is read off the rows: how many per cent the answer moves with a per cent of each quantity, everywhere; these movements lie in as many directions as there are quantities that count. All other directions are left out of the problem itself, not out of the search: what remains is a smaller problem of the same kind, and is solved as any other."""
import math,itertools,numpy as np
PLAIN=(0.,1.,-1.,2.,-2.,.5,-.5,3.,-3.,1.5,-1.5,4.,-4.,1/3,-1/3,2/3,-2/3,.25,-.25)
def steep(X,y,sg,deg=3):
    """how steep the logarithm of the answer is in the logarithm of each quantity, at every row, and how sure that is"""
    L=np.log(X); s=L.std(0)+1e-9; m=L.mean(0); U=(L-m)/s; n,d=X.shape
    while deg>1 and math.comb(d+deg,deg)>.4*n: deg-=1
    M=[c for k in range(deg+1) for c in itertools.combinations_with_replacement(range(d),k)]; A=np.stack([np.prod(U[:,list(c)],1) if c else np.ones(n) for c in M],1); w=y/sg; w=np.minimum(w,20*np.median(w)); z=np.log(y); Q=A*w[:,None]; H=Q.T@Q; H=H+1e-7*np.trace(H)*np.eye(len(H)); c=np.linalg.solve(H,Q.T@(z*w)); E=np.zeros((n,d))
    for j in range(d):
        for a,C in zip(c,M):
            k=C.count(j)
            if k: r=list(C); r.remove(j); E[:,j]+=a*k*(np.prod(U[:,r],1) if r else 1.)
    return E/s,float(np.mean(((z-A@c)*w)**2))
near=lambda v:min(PLAIN,key=lambda g:abs(g-v))
def fewer(X,y,sg,log=None,far=.13):
    """-> the ways to say it with fewer quantities: [(exponents of the products that count, one row each; exponents of what the answer is measured by)], the fewest first"""
    if np.any(X<=0) or X.shape[1]<2 or not(np.all(y>0) or np.all(y<0)): return []
    y=np.abs(y); d=X.shape[1]; E,chi=steep(X,y,np.broadcast_to(sg,y.shape)); m=E.mean(0); e=E-m; v,V=np.linalg.eigh(e.T@e/len(e)); v=np.sqrt(np.maximum(v[::-1],0)); V=V[:,::-1]; o=[]
    if log: log(f"      movements {np.round(v,3)} (misses of the smooth look {chi:.2f})")
    for r in range(0,d):
        if v[r]>.05 and (r==0 or v[r]>.35*v[0]): continue # that direction moves the answer
        if r and v[r-1]<.004: break
        B=V[:,:r].T; best=None
        for piv in itertools.combinations(range(d),r):
            try: R=np.linalg.solve(B[:,piv],B) if r else np.zeros((0,d))
            except Exception: continue
            if r and np.abs(R).max()>4.5: continue
            q=m-(m[list(piv)]@R if r else 0.); G=np.array([[near(a) for a in w] for w in R]).reshape(r,d); h=np.array([near(a) for a in q]); u=np.abs(R-G); off=float((u**2).sum()+(np.abs(q-h)**2).sum()); k=int((G!=0).sum()+(h!=0).sum()); z=(off*30+.3*k+.5*sum(abs(a)not in(0,1) for a in [*G.ravel(),*h]),piv,np.where(u<far,G,R),np.where(np.abs(q-h)<far,h,q))
            if best is None or z[0]<best[0]: best=z
        if best: o.append((best[2],best[3]))
    return o
def product(p,sx=None):
    """a product of powers as words, or nothing"""
    L=[]
    for j,a in enumerate(p):
        if a==0: continue
        u=f"x{j}"; L.append(u if a==1 else f"{u} sq" if a==2 else f"{u} cube" if a==3 else f"{u} inv" if a==-1 else f"{u} abs sqrt" if a==.5 else f"{u} abs {float(a)!r} ^")
    return " ".join(L+["*"]*(len(L)-1))
def lesser(X,Y,sg,solve,log=None,enough=1.5):
    """the law as one of fewer quantities, where there is a symmetry. solve: how a table is asked for -> [(score, misses, formula, what counts)]"""
    from axiom import MOST; from one import price; o=[]; n=len(Y); sg=np.broadcast_to(sg,(n,)).astype(float); ln=price(min(n,MOST),X.shape[1])
    for P,q in fewer(X,Y,sg,log):
        r=len(P); m=np.exp(np.log(X)@q); k=np.median(m)
        if log: log(f"      {r} of {X.shape[1]} count: {[product(p) for p in P]}, the answer measured by {product(q) or 1}")
        if r==0: R=[(0.,float(np.mean(((Y/m-np.sum(Y*m/sg**2)/np.sum((m/sg)**2))*m/sg)**2)),f"{float(np.sum(Y*m/sg**2)/np.sum((m/sg)**2))!r}",None)]; R[0]=(.5*min(n,MOST)*R[0][1],*R[0][1:])
        else: R=solve(np.exp(np.log(X)@P.T),Y/m*k,sg/m*k,log)
        for c,f,e,T in R[:2]:
            if f>enough: continue
            names=[product(p) for p in P]; e=" ".join(names[int(t[1:])] if t[0]=="x" and t[1:].isdigit() else t for t in e.split()); z=product(q); e=f"{e} {float(1/k) if r else 1.0!r} *"+(f" {z} *" if z else ""); o.append((c+ln*sum(a not in PLAIN for a in [*P.ravel(),*q])+.5*int((P!=0).sum()-r+(q!=0).sum()),f,e,[z for z in names]))
        if o: break
    return o
def counts(e,span,seed=0,n=60,h=1e-4):
    """of a law that is known: how many quantities count in it? An invariant of that law, no supposition -> (how many, of how many) or None"""
    from core import value
    if any(l<=0 for l,_ in span) or len(span)<2: return None
    g=np.random.default_rng(seed); lo,hi=np.log(np.array(span,float)).T; L=lo+(hi-lo)*g.random((n,len(span))); f=lambda L:np.log(np.abs(value(np.exp(L),e))+1e-300)
    E=np.stack([(f(L+h*i)-f(L-h*i))/(2*h) for i in np.eye(len(span))],1); E=E[np.all(np.isfinite(E),1)&np.all(np.abs(E)<50,1)]
    if len(E)<20: return None
    return int((np.linalg.svd(E-E.mean(0),compute_uv=False)/math.sqrt(len(E))>1e-5).sum()),len(span)
