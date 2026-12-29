"""The network's side: one network for all conditions, each condition told apart only by a few numbers it has to learn (a code). How many numbers it needs, and how well any law could do, is read off rows it did not see."""
import os; os.environ.setdefault("JAX_PLATFORMS","cpu"); os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import jax,jax.numpy as jnp,numpy as np,optax; from functools import partial
jax.config.update("jax_compilation_cache_dir",os.path.expanduser("~/.cache/neumann_jax")); jax.config.update("jax_persistent_cache_min_compile_time_secs",.3)
MZ=4; W=32
def init(k,d,G):
    k=jax.random.split(k,5); g=lambda k,a,b:jax.random.normal(k,(a,b))/np.sqrt(a); return dict(A=g(k[0],d+MZ,W)*1.6,a=jax.random.normal(k[3],(W,)),B=g(k[1],W,W),b=jnp.zeros(W),C=g(k[2],W,1)*.5,c=jnp.zeros(1),z=jax.random.normal(k[4],(G,MZ))*.3)
def net(P,x,c,mask): h=jnp.concatenate([x,P["z"][c]*mask],-1); h=jnp.tanh(h@P["A"]+P["a"]); h=jnp.tanh(h@P["B"]+P["b"])+h; return (h@P["C"]+P["c"])[...,0]
@partial(jax.jit,static_argnums=(7,8))
def train(keys,masks,x,y,c,w,wh,G,steps):
    """w: rows learned from, wh: rows only watched. one network per key and mask"""
    opt=optax.adam(optax.cosine_decay_schedule(1e-2,steps,.02))
    def one(key,mask,w,wh):
        P=init(key,x.shape[1],G); S=opt.init(P)
        def loss(P): return jnp.sum(w*(net(P,x,c,mask)-y)**2)/jnp.sum(w)+1e-5*sum(jnp.sum(P[k]**2) for k in "ABC")+3e-4*jnp.mean((P["z"]*mask)**2)*MZ
        def step(s,_): P,S=s; g=jax.grad(loss)(P); u,S=opt.update(g,S); return (optax.apply_updates(P,u),S),None
        def part(s,_): s,_=jax.lax.scan(step,s,None,length=steps//12); return s,(s[0],jnp.sum(wh*(net(s[0],x,c,mask)-y)**2)/(jnp.sum(wh)+1e-9))
        _,(H,v)=jax.lax.scan(part,(P,S),None,length=12); j=jnp.argmin(v); return jax.tree.map(lambda a:a[j],H),v[j]
    return jax.vmap(one)(keys,masks,w,wh)
class Codes:
    def __init__(s,X,y,c,G,seed=0,steps=3000,folds=3,raw=None,rw=None):
        """raw: the columns as they are; X is what the network sees"""
        s.cols=cols(raw) if raw is not None else []
        s.m,s.s=X.mean(0),X.std(0)+1e-9; s.my,s.sy=y.mean(),y.std()+1e-12; x=jnp.asarray((X-s.m)/s.s,jnp.float32); t=jnp.asarray((y-s.my)/s.sy,jnp.float32); r=np.random.default_rng(seed); n=len(y); M=min(MZ,G-1) if G>1 else 0; q=np.zeros(n,int)
        for g in range(G): i=np.flatnonzero(c==g); q[r.permutation(i)]=(np.arange(len(i))+r.integers(folds))%folds
        r2=np.ones(n) if rw is None else rw**2; ms=range(M+1); ks=[(m,f) for m in ms for f in range(folds)]; masks=np.array([[k<m for k in range(MZ)] for m,f in ks],np.float32); wh=np.array([q==f for m,f in ks],np.float32); P,v=train(jax.random.split(jax.random.PRNGKey(seed),len(ks)),jnp.asarray(masks),x,t,jnp.asarray(c),jnp.asarray((1-wh)*r2,jnp.float32),jnp.asarray(wh*r2,jnp.float32),G,steps)
        v=np.asarray(v).reshape(M+1,folds); s.err=v.mean(1); s.sem=v.std(1)/np.sqrt(max(1,folds-1)); b=int(np.argmin(s.err)); s.k=next(m for m in ms if s.err[m]<=s.err[b]+s.sem[b]); s.floor=float(s.err[b])*s.sy**2; s.P=P; s.use=[i for i,(m,f) in enumerate(ks) if m==max(b,s.k)]; s.masks=masks
    def look(s,X): return seen(X,s.cols)
    def __call__(s,X,c): X=X if X.shape[1]==len(s.m) else s.look(X); x=jnp.asarray((X-s.m)/s.s,jnp.float32); return np.mean([np.asarray(net(jax.tree.map(lambda a:a[i],s.P),x,jnp.asarray(c),jnp.asarray(s.masks[i]))) for i in s.use],0)*s.sy+s.my
def cols(X):
    """which columns are also worth seeing by their size; settled once, on the rows learned from"""
    return [(j,.02*float(np.sqrt((X[:,j]**2).mean()))) for j in range(X.shape[1]) if np.all(X[:,j]>=0)]
def seen(X,C=None): C=cols(X) if C is None else C; return np.concatenate([X]+[np.log(np.maximum(X[:,j:j+1],0)+h) for j,h in C],1)
