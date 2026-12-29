"""The network's own concept of what the conditions have in common: ONE curve, and what has to be done to it to get each condition.
A condition may make the curve taller (height), run it faster (pace), move it along (shift) or lift it (offset). Which of these are needed is found by leaving rows out.
If the curves of all conditions fall onto one, then that one curve is seen with the rows of all conditions together, and the exact side has to read only that.
Where two ways of overlaying do equally well, the observations do not tell them apart, and that is said."""
import os; os.environ.setdefault("JAX_PLATFORMS","cpu"); os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import jax,jax.numpy as jnp,numpy as np,optax; from functools import partial
jax.config.update("jax_compilation_cache_dir",os.path.expanduser("~/.cache/neumann_jax")); jax.config.update("jax_persistent_cache_min_compile_time_secs",.3)
W=24; ACTS=["height","pace","shift","offset"]
def init(k,d,G): k=jax.random.split(k,4); g=lambda k,a,b:jax.random.normal(k,(a,b))/np.sqrt(a); return dict(A=g(k[0],d,W)*1.8,a=jax.random.normal(k[1],(W,))*1.2,B=g(k[2],W,W),b=jnp.zeros(W),C=g(k[3],W,1)*.5,c=jnp.zeros(1),g=jnp.zeros((G,4)))
def view(u,z,S): # u: the first column after the condition's own change; z: other columns
    lo=jnp.log(jnp.maximum(u,0)+S["h"]); F=[(u-S["m"])/S["s"]]+([(lo-S["ml"])/S["sl"]] if S["log"] else []); return jnp.concatenate([jnp.stack(F,-1),z],-1)
def curve(P,F): h=jnp.tanh(F@P["A"]+P["a"]); h=jnp.tanh(h@P["B"]+P["b"])+h; return (h@P["C"]+P["c"])[...,0]
def moved(P,x,c,mask,S): g=P["g"][c]*mask; return x*jnp.exp(g[:,1])+g[:,2]*S["s"]
def net(P,x,z,c,mask,S): g=P["g"][c]*mask; return (curve(P,view(moved(P,x,c,mask,S),z,S))+S["y0"])*jnp.exp(g[:,0])+g[:,3]
@partial(jax.jit,static_argnums=(8,9,10))
def train(keys,masks,x,z,y,c,w,wh,G,steps,log,S=None):
    S=dict(S,log=log); opt=optax.adam(optax.cosine_decay_schedule(1e-2,steps,.02))
    def one(key,mask,w,wh):
        P=init(key,1+int(log)+z.shape[1],G); O=opt.init(P)
        def loss(P): return jnp.sum(w*(net(P,x,z,c,mask,S)-y)**2)/jnp.sum(w)+1e-5*sum(jnp.sum(P[k]**2) for k in "ABC")+1e-3*jnp.mean(jnp.sum((P["g"]*mask)**2,1))
        def step(s,_): P,O=s; g=jax.grad(loss)(P); u,O=opt.update(g,O); return (optax.apply_updates(P,u),O),None
        def part(s,_): s,_=jax.lax.scan(step,s,None,length=steps//10); p=net(s[0],x,z,c,mask,S); return s,(s[0],p,jnp.sum(wh*(p-y)**2)/(jnp.sum(wh)+1e-9))
        _,(H,p,v)=jax.lax.scan(part,(P,O),None,length=10); j=jnp.argmin(v); return jax.tree.map(lambda a:a[j],H),p[j],v[j]
    return jax.vmap(one)(keys,masks,w,wh)
class Collapse:
    """Z, T, c: rows in units of the table's own size. F: hidden rows per part. most: how many changes at once"""
    def __init__(s,Z,T,c,G,F,seed=0,steps=2000,most=3,only=None,rw=None):
        s.G=G; s.x=Z[:,0]; s.z=Z[:,1:]; pos=bool(np.all(s.x>=0)); s.pos=pos; h=.02*float(np.sqrt((s.x**2).mean())); lo=np.log(np.maximum(s.x,0)+h); s.zm,s.zs=s.z.mean(0),s.z.std(0)+1e-9; s.my,s.sy=0.,float(T.std()+1e-12); s.S=dict(h=h,m=float(s.x.mean()),s=float(s.x.std()+1e-9),ml=float(lo.mean()),sl=float(lo.std()+1e-9),y0=float(T.mean()/s.sy))
        M=[m for m in range(16) if bin(m).count("1")<=most] if G>1 else [0]; M=M if only is None else [only]; s.M=M; s.F=F; ks=[(m,f) for m in M for f in range(len(F))]; masks=np.array([[m>>k&1 for k in range(4)] for m,f in ks],np.float32); wh=np.array([F[f] for m,f in ks],np.float32); s.y=T; s.c=c; s.masks=masks; r2=np.ones(len(T)) if rw is None else rw**2; s.rw=np.sqrt(r2); a=lambda v:jnp.asarray(v,jnp.float32)
        s.P,p,v=train(jax.random.split(jax.random.PRNGKey(seed),len(ks)),a(masks),a(s.x),a((s.z-s.zm)/s.zs),a(T/s.sy),jnp.asarray(c),a((1-wh)*r2),a(wh*r2),G,steps,pos,{k:a(v) for k,v in s.S.items()}); s.ks=ks
        p=np.asarray(p,float).reshape(len(M),len(F),-1)*s.sy; s.raw=[(p[0,f]-T)[F[f]] for f in range(len(F))]; s.e=np.stack([np.concatenate([((p[i,f]-T)*s.rw)[F[f]]**2 for f in range(len(F))]) for i in range(len(M))]) # squared error of every hidden row, for every way of overlaying
        rng=np.random.default_rng(seed); n=s.e.shape[1]; B=np.array([s.e[:,rng.integers(n,size=n)].mean(1) for _ in range(300)]); s.err=s.e.mean(1); b=int(np.argmin(s.err)); s.ok=[i for i in range(len(M)) if np.mean(B[:,i]<=1.05*B[:,b])>.1]; k=min(bin(M[i]).count("1") for i in s.ok); s.best=[i for i in s.ok if bin(M[i]).count("1")==k]; s.best.sort(key=lambda i:s.err[i]); s.floor=float(s.err[b])
    def names(s,i): return "+".join(ACTS[k] for k in range(4) if s.M[i]>>k&1) or "nothing"
    def rows(s,i):
        """all conditions laid over each other -> u, v and the weight of each row, averaged over the parts it was learned without"""
        U=[];V=[];A=[]; j0=s.M.index(s.M[i])*len(s.F); f=int(np.argmin([np.mean(((np.asarray(s.pred(j0+q))-s.y)*s.rw)**2) for q in range(len(s.F))])); P=jax.tree.map(lambda a:np.asarray(a[j0+f],float),s.P); m=s.masks[j0+f]; g=P["g"]*m
        g=g-g.mean(0)*np.array([1,1,0,0]); a=np.exp(g[s.c,0]); return s.x*np.exp(g[s.c,1])+g[s.c,2]*s.S["s"],(s.y-g[s.c,3]*s.sy)/a,a,dict(height=np.exp(g[:,0]),pace=np.exp(g[:,1]),shift=g[:,2]*s.S["s"],offset=g[:,3]*s.sy)
    def pred(s,j,x=None,z=None,c=None):
        x,z,c=(s.x,s.z,s.c) if x is None else (x,z,c); a=lambda v:jnp.asarray(v,jnp.float32); return np.asarray(net(jax.tree.map(lambda q:q[j],s.P),a(x),a((z-s.zm)/s.zs),jnp.asarray(c),a(s.masks[j]),dict({k:a(v) for k,v in s.S.items()},log=s.pos)),float)*s.sy
def compose(f,m,g,G):
    """the exact curve f (of x0) and the change m -> one law for all conditions"""
    q=lambda v:("?" if G>1 else "")+f"{v:.7g}"; t="x0"; T=f.split(); num=lambda a:a[0] in "-.0123456789"; k=o=None # a number at the end of the curve that does the same as the change is the change
    if m>>3&1 and len(T)>2 and T[-1]=="+" and num(T[-2]): o=float(T[-2]); T=T[:-2]
    if m&1 and len(T)>2 and T[-1]=="*" and num(T[-2]): k=float(T[-2]); T=T[:-2]
    elif o is not None and m&1: k=1.
    f=" ".join(T)
    if m>>1&1: t+=f" {q(float(np.exp(np.mean(np.log(g['pace'])))))} *"
    if m>>2&1: t+=f" {q(float(np.mean(g['shift'])))} +"
    e=" ".join(t if a=="x0" else a for a in f.split())
    H=float(np.exp(np.mean(np.log(g['height'])))); H=H if k is None else H*k
    if m&1: e+=f" {q(H)} *"
    if m>>3&1: e+=f" {q(float(np.mean(g['offset']))+(o or 0.)*(H/(k or 1.) if k else 1.))} +"
    elif o is not None: e+=f" {o:.7g} +"
    return e
if __name__=="__main__":
    import data,sys,time; from conditions import folds,frame
    for nm in (sys.argv[1].split(",") if len(sys.argv)>1 else data.T):
        d=data.T[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; sx,sy=frame(X,y); t=time.process_time(); F=folds(X/sx,c,G,np.random.default_rng(0))[:3]; C=Collapse(X/sx,y/sy,c,G,F); v=np.var(y/sy); from codes import Codes,seen
        t2=time.process_time(); N=Codes(seen(X/sx),y/sy,c,G,raw=X/sx,steps=2500); print(f"{nm:20s} free code {N.floor/v:.5f} ({N.k})  overlay {C.err[C.best[0]]/v:.5f} by {' or '.join(C.names(i) for i in C.best)[:90]}  nothing {C.err[0]/v:.4f} all {C.floor/v:.5f}   {t2-t:.0f} s, {time.process_time()-t2:.0f} s",flush=True)
