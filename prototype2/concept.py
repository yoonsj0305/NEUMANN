"""The neural side: a network whose inside is made of concepts. Each concept is one learned curve over one variable or over one learned combination of variables; the answer is a sum of products of concepts, seen through a last curve if need be.
What a concept is is not given: the curves and the combinations are what the network has learned. They are read off afterwards and handed to the exact side."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"); os.environ.setdefault("JAX_PLATFORMS","cpu")
import jax,jax.numpy as jnp,numpy as np,optax,functools,time
jax.config.update("jax_compilation_cache_dir",os.path.expanduser("~/.cache/neumann_jax")); jax.config.update("jax_persistent_cache_min_compile_time_secs",0.3)
jax.config.update("jax_enable_x64",True); W=48
def curve0(key,shape): # many small networks side by side: 1 -> W -> W -> 1, the first layer waves and slopes at several scales
    a,b,c,d,e=jax.random.split(key,5); s=jnp.exp(jax.random.uniform(b,shape+(1,W),minval=-1.,maxval=1.8))
    return dict(a=jax.random.normal(a,shape+(1,W))*s,b=jax.random.uniform(c,shape+(W,),minval=-3.,maxval=3.),c=jax.random.normal(d,shape+(W,W))/np.sqrt(W),d=jnp.zeros(shape+(W,)),e=jax.random.normal(e,shape+(W,1))/W,f=jnp.zeros(shape+(1,)))
def curve(q,x): # x: ... N
    h=jnp.sin(x[...,None]@q["a"]+q["b"][...,None,:]); h=jnp.tanh(h@q["c"]+q["d"][...,None,:])+h; return (h@q["e"]+q["f"][...,None,:])[...,0]
def init(key,K,d,J,out,mix):
    k=jax.random.split(key,6); P=dict(g=curve0(k[0],(K,J)),one=jnp.ones((K,J)),w=jnp.ones((K,)),b=jnp.zeros(()))
    if mix: P["A"]=jax.random.normal(k[1],(K,J,d))*.7
    if out: P["o"]=curve0(k[2],())
    return P
def concepts(P,X,LX,mix): # what goes into each curve: a variable itself, or a product of powers of the variables
    if not mix: return jnp.broadcast_to(X.T[None],(P["w"].shape[0],)+X.T.shape)
    return jnp.einsum("kjd,nd->kjn",P["A"],LX)
def net(P,X,LX,mix,out):
    c=concepts(P,X,LX,mix); g=curve(P["g"],c)+P["one"][...,None]; z=(jnp.prod(g,1)*P["w"][:,None]).sum(0)+P["b"]
    return z+curve(P["o"],z) if out else z
def spread(P,X,LX,mix): g=curve(P["g"],concepts(P,X,LX,mix))+P["one"][...,None]; return g,jnp.std(g,-1)/(jnp.sqrt(jnp.mean(g**2,-1))+1e-9)
@functools.partial(jax.jit,static_argnames=("K","J","out","mix","steps","batch"))
def train(P,key,X,LX,Y,Wt,lam,K,J,out,mix,steps,batch):
    lr=optax.warmup_cosine_decay_schedule(1e-4,6e-3,steps//20,steps,1e-5); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(lr)); S=opt.init(P); n=X.shape[0]
    def loss(P,i,l):
        x,lx=X[i],LX[i]; e=(net(P,x,lx,mix,out)-Y[i])*Wt[i]; r=0.
        if K*J>1: r=spread(P,x,lx,mix)[1].sum()
        if mix: r=r+.3*jnp.abs(P["A"]).sum()
        return jnp.mean(e**2)+l*r
    def step(c,t):
        P,S=c; i=jax.random.randint(jax.random.fold_in(key,t),(batch,),0,n); l=lam*jnp.where(t<.7*steps,1.,0.02); v,g=jax.value_and_grad(loss)(P,i,l); u,S=opt.update(g,S,P); return (optax.apply_updates(P,u),S),v
    (P,S),v=jax.lax.scan(step,(P,S),jnp.arange(steps)); return P,jnp.mean((net(P,X,LX,mix,out)-Y)**2*Wt**2)
class CNet:
    """tries several starts, keeps the one that does best on rows it did not see"""
    def __init__(s,X,Y,Xv,Yv,K=1,J=None,out=False,mix=False,steps=6000,batch=256,lam=1e-4,starts=2,seed=0,wt=None,known=()):
        """known: curves learned in earlier problems; one start begins from them instead of from nothing"""
        s.mix,s.out=mix,out; J=J or X.shape[1]; s.sg=(X.std(0)+1e-12)*np.array([5. if len(np.unique(X[:,j]))<=12 else 1. for j in range(X.shape[1])]); s.mu=X.mean(0); s.ls=np.log(np.abs(X)+1e-9).std(0)+1e-9 if mix else 1.; best=None; wt=np.ones(len(Y)) if wt is None else wt
        r=np.random.default_rng(seed+5)
        for i in range(starts+bool(known)):
            k=jax.random.PRNGKey(seed*100+i); P=init(k,K,X.shape[1],J,out,mix)
            if i==starts: # from what is known
                for a in range(K):
                    for b in range(J):
                        q=known[r.integers(len(known))]
                        P["g"]=jax.tree.map(lambda x,y:x.at[a,b].set(y),P["g"],q)
            P,f=train(P,k,*s.pre(X),jnp.asarray(Y),jnp.asarray(wt),lam,K,J,out,mix,steps,min(batch,len(Y))); s.P=P; v=float(np.mean((s(Xv)-Yv)**2))
            if np.isfinite(v) and (best is None or v<best[0]): best=(v,P,float(f)); s.warm=i==starts
        s.v,s.P,s.f=best if best else (np.inf,P,np.inf)
    def pre(s,X): return jnp.asarray((X-s.mu)/s.sg),jnp.asarray(np.log(np.abs(X)+1e-9)/1.) if s.mix else jnp.zeros_like(X)
    def __call__(s,X): return np.asarray(net(s.P,*s.pre(X),s.mix,s.out))
    def curves(s,X): g,r=spread(s.P,*s.pre(X),s.mix); return np.asarray(g),np.asarray(r)
    def inside(s,X): return np.asarray(concepts(s.P,*s.pre(X),s.mix))

def slopes(s,X): # by the variables themselves
    f=lambda x:net(s.P,((x-s.mu)/s.sg)[None],jnp.zeros((1,len(x))),False,s.out)[0]; return np.asarray(jax.vmap(jax.grad(f))(jnp.asarray(X)))
