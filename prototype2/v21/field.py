"""What does the answer not depend on? A network learns the whole table as one smooth field; its slopes say in which directions the answer stands still. Every such direction is an invariant, and one variable fewer.
  scale     the answer only changes by a factor when some variables are stretched together: then products of powers are the real variables (dimensions, found without units)
  pair      two variables act only through one combination of them, a(x) + b(y): sums, differences, sums of squares, reciprocals ...
Nothing is believed from slopes alone: the field is learned again on the fewer variables and must do as well on rows it did not see."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"); os.environ.setdefault("JAX_PLATFORMS","cpu")
import jax,jax.numpy as jnp,numpy as np,optax,functools,itertools,math,time
jax.config.update("jax_compilation_cache_dir",os.path.expanduser("~/.cache/neumann_jax")); jax.config.update("jax_persistent_cache_min_compile_time_secs",0.3)
jax.config.update("jax_enable_x64",False)
def mlp0(key,d,W,D):
    k=jax.random.split(key,D+1); s=[d]+[W]*D+[1]; return [(jax.random.normal(k[i],(s[i],s[i+1]))/np.sqrt(s[i]),jnp.zeros(s[i+1])) for i in range(D+1)]
def mlp(P,x):
    for i,(w,b) in enumerate(P[:-1]): y=jnp.tanh(x@w+b); x=y+x if i else y
    w,b=P[-1]; return (x@w+b)[...,0]
@functools.partial(jax.jit,static_argnames=("W","D","steps","batch"))
def fit_(key,X,Y,Xv,Yv,wd,W,D,steps,batch):
    P=mlp0(key,X.shape[1],W,D); lr=optax.warmup_cosine_decay_schedule(1e-4,4e-3,steps//20,steps,1e-6); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adamw(lr,weight_decay=wd)); S=opt.init(P); n=X.shape[0]
    def step(c,t): P,S=c; i=jax.random.randint(jax.random.fold_in(key,t),(batch,),0,n); g=jax.grad(lambda P:jnp.mean((mlp(P,X[i])-Y[i])**2))(P); u,S=opt.update(g,S,P); return (optax.apply_updates(P,u),S),None
    def part(c,ts): c,_=jax.lax.scan(step,c,ts); return c,(c[0],jnp.mean((mlp(c[0],Xv)-Yv)**2))
    _,(H,v)=jax.lax.scan(part,(P,S),jnp.arange(steps//10*10).reshape(10,-1)); j=jnp.argmin(v); return jax.tree.map(lambda a:a[j],H),v[j] # with noise the best moment is not the last
class Field:
    def __init__(s,X,Y,Xv,Yv,W=96,D=3,steps=8000,seed=0,starts=1,wd=1e-4,log=False):
        """log: the variables are seen by their size (powers become straight lines); so is the answer, where it has one sign"""
        s.log=log; s.ylog=log=="both"
        if s.ylog: s.sg=np.sign(Y[0]); yv=Yv; Y,Yv=np.log(np.abs(Y)),np.log(np.abs(Yv))
        if log: X,Xv=np.log(X),np.log(Xv)
        s.m,s.s=X.mean(0),X.std(0)+1e-12; s.my,s.sy=Y.mean(),Y.std()+1e-12; f=lambda X:jnp.asarray((X-s.m)/s.s,jnp.float32); b=min(256,len(Y)); R=[fit_(jax.random.PRNGKey(seed*10+i),f(X),jnp.asarray((Y-s.my)/s.sy,jnp.float32),f(Xv),jnp.asarray((Yv-s.my)/s.sy,jnp.float32),wd,W,D,steps,b) for i in range(starts)]; R.sort(key=lambda r:float(r[1])); s.P=[r[0] for r in R]; s.v=float(R[0][1])*s.sy**2; s.f=(lambda X:f(np.log(X))) if log else f; s.f0=f
        if s.ylog: s.v=float(np.mean((s.sg*np.exp(np.mean([np.asarray(mlp(P,f(Xv))) for P in s.P],0)*s.sy+s.my)-yv)**2))
    def __call__(s,X): z=np.mean([np.asarray(mlp(P,s.f(X))) for P in s.P],0)*s.sy+s.my; return s.sg*np.exp(z) if s.ylog else z
    def slopes(s,X):
        x=s.f(X); g=np.mean([np.asarray(jax.vmap(jax.grad(lambda u:mlp(P,u[None])[0]))(x)) for P in s.P],0)*s.sy/s.s
        if s.log: g=g/X
        return g*s(X)[:,None] if s.ylog else g
    def bends(s,X): x=s.f(X); return np.mean([np.asarray(jax.vmap(jax.hessian(lambda u:mlp(P,u[None])[0]))(x)) for P in s.P],0)*s.sy/s.s[:,None]/s.s[None]
def best_field(X,Y,Xv,Yv,**k):
    """the same table seen by its values or by its sizes: whichever is learned better"""
    F=[Field(X,Y,Xv,Yv,**k)]
    if np.all(X>0) and np.all(Xv>0) and F[0].v>1e-7:
        one=(np.all(Y>0) and np.all(Yv>0)) or (np.all(Y<0) and np.all(Yv<0)); F.append(Field(X,Y,Xv,Yv,log="both" if one else True,**k))
    return min(F,key=lambda f:f.v if np.isfinite(f.v) else 1e9)
def simple(d,most=2,terms=5):
    """products of powers, the plain ones first"""
    V=[-2,-1,1,2] if d>4 else [-2,-1,-.5,.5,1,2]; o=[]
    for k in range(1,min(d,terms)+1):
        for at in itertools.combinations(range(d),k):
            for v in itertools.product(V if k<=3 else [-1,1],repeat=k):
                b=np.zeros(d); b[list(at)]=v
                if v[0]<0 or (all(abs(z)==2 for z in v)) or (k==1 and v[0]!=1): continue # c and 1/c, c and c^2 say the same
                o.append(b)
    return sorted(o,key=lambda b:(np.abs(b).sum()+.5*(b<0).sum()+(np.abs(b)==.5).sum(),))
def scales(F,X,log=None):
    """stretches a with f(stretched x) = stretch^k f(x) -> (a's, k's, how badly each fails)"""
    if np.any(X<=0): return None
    f=F(X); g=F.slopes(X)*X; keep=np.abs(f)>np.quantile(np.abs(f),.1); A=np.c_[g[keep]/f[keep][:,None],-np.ones(keep.sum())] if np.all(f[keep]>0) or np.all(f[keep]<0) else None; out=[]
    for A,kind in((A,"up to a factor"),(np.c_[g,0*f],"exactly")):
        if A is None: continue
        w=1/np.sqrt((A[:,:-1]**2).sum(1)+1e-12); A=A[np.isfinite(w)]*w[np.isfinite(w)][:,None]; c=np.linalg.norm(A[:,:-1],axis=0); u,s,v=np.linalg.svd(A/np.sqrt(len(A)),full_matrices=False); out.append((kind,s,v))
    return out
def rescaled(F,X,tol):
    """-> (powers of the factor in front, list of invariants as powers), the plainest that fit"""
    R=scales(F,X); d=X.shape[1]
    if not R: return []
    C=simple(d); out=[]
    for kind,s,v in R:
        for m in range(1,d+1): # m stretches at once: d-m invariants remain
            i=np.argsort(s)[:m+(1 if kind=="exactly" else 0)]
            if s[i[-1]]>tol: break
            N=v[i][:, :d] if kind!="exactly" else v[i][:, :d]; K=v[i][:,d]
            if kind=="exactly": # the added column is free there: take it out
                q=np.linalg.svd(N,full_matrices=False); N=q[2][:m]; K=np.zeros(m)
            n=np.linalg.norm(N,axis=1,keepdims=True)
            if np.any(n<.2): continue
            N,K=N/n,K/n[:,0]; inv=[]
            for b in C:
                if len(inv)==d-m: break
                if np.linalg.norm(N@b)/np.linalg.norm(b)<max(.06,3*tol) and (not inv or np.linalg.matrix_rank(np.array(inv+[b]))>len(inv)): inv.append(b)
            if len(inv)<d-m: continue
            pre=next((p for p in [np.zeros(d)]+[z for b in C for z in(b,-b)] if np.linalg.norm(N@p-K)<max(.06,3*tol)*(1+np.linalg.norm(p))),None) if kind!="exactly" else np.zeros(d)
            if pre is None: continue
            out.append(dict(kind="scale",pre=pre,inv=inv,bad=float(s[i[-1]]),gain=m))
    return out
PW=[0,1,-1,.5,2] # the slope of a part: x, log x, x^2, sqrt x... : dx/x^p
def part(x,p): return x if p==0 else np.log(x) if p==1 else x**(1-p)
def pairs(F,X,tol,most=6):
    """two variables that act only through a(x)+b(y): the ratio of the slopes, each weighed by its own power, is one number"""
    g=F.slopes(X); d=X.shape[1]; out=[]; pos=[np.all(X[:,j]>0) for j in range(d)]
    for i in range(d):
        for j in range(i+1,d):
            best=None
            for p in PW:
                for q in PW:
                    if (p in(1,.5) or p<0 or p>1) and not pos[i] and p!=-1: continue
                    if (q in(1,.5) or q<0 or q>1) and not pos[j] and q!=-1: continue
                    u=g[:,i]*np.sign(X[:,i])**(p%2)*np.abs(X[:,i])**p; w=g[:,j]*np.sign(X[:,j])**(q%2)*np.abs(X[:,j])**q; u=u/(abs(1-p) if p!=1 else 1)*np.sign(1-p if p!=1 else 1); w=w/(abs(1-q) if q!=1 else 1)*np.sign(1-q if q!=1 else 1)
                    n=np.sqrt(u*u/np.mean(u*u)+w*w/np.mean(w*w))+1e-9; A=np.c_[u/np.sqrt(np.mean(u*u)),w/np.sqrt(np.mean(w*w))]/n[:,None]; e,v=np.linalg.eigh(A.T@A/len(A)); bad=math.sqrt(max(e[0],0)/max(e[1],1e-12)); r=np.median(w/np.where(np.abs(u)<1e-12,1e-12,u))
                    if best is None or bad+.004*(abs(p)+abs(q))<best[0]: best=(bad+.004*(abs(p)+abs(q)),p,q,float(r))
            if best and best[0]<tol and np.isfinite(best[3]) and best[3]!=0: out.append(dict(kind="pair",i=i,j=j,p=best[1],q=best[2],r=best[3],bad=best[0],gain=1))
    return sorted(out,key=lambda z:z["bad"])[:most]
