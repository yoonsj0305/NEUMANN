"""The minimal neural substrate of the prototype. No pretrained weights, no attention, no language model.
  sees     one problem as a set of 13 rows (x, r1, r2, r3 -> y), nothing else
  inside   one shared row map, pooled over rows (mean and max) -> a vector h of the problem
  writes   token by token (prefix order) a structure in the engine's own language: a part with holes, or a whole term
  learns   from problems the engine's language makes up by itself (selfgen.c); the loss is the code length of the structure that made the sequence"""
import ctypes,os,sys,time,pickle
os.environ.setdefault('XLA_FLAGS','--xla_cpu_multi_thread_eigen=true intra_op_parallelism_threads=2')
import numpy as np, jax, jax.numpy as jnp, optax
V=40; PAD=63; G=ctypes.CDLL(os.environ.get('SELFGEN','/home/claude/nn/selfgen.so')); G.gen.restype=ctypes.c_long; G.gen.argtypes=[ctypes.c_uint64]+[ctypes.c_int]*5+[ctypes.c_void_p]*2
def set_lib(lib):
    """lib: [(arity, postfix token list)]"""
    n=len(lib); a=np.array([c[0] for c in lib]+[0],np.int32); l=np.array([len(c[1]) for c in lib]+[0],np.int32); b=np.zeros((n+1,64),np.int32)
    for i,c in enumerate(lib): b[i,:len(c[1])]=c[1]
    G.set_lib(n,a.ctypes.data_as(ctypes.c_void_p),l.ctypes.data_as(ctypes.c_void_p),b.ctypes.data_as(ctypes.c_void_p))
def make(seed,B,kmin,kmax,target,maxlen):
    r=np.empty((B,13,5),np.int64); t=np.empty((B,maxlen),np.int32); G.gen(seed,B,kmin,kmax,target,maxlen,r.ctypes.data,t.ctypes.data); return r,t
def feats(r):
    """numbers as the net sees them: size, small residues, small values, and how y stands to each quantity"""
    f=r.astype(np.float64); y=f[...,4:5]; lg=np.log2(1+f)
    q=[lg/16,np.minimum(lg,4)/2]+[(r%m)/(m-1)-.5 for m in (2,3,4)]+[(r==c).astype(np.float32) for c in (0,1,2)]
    d=y-f[...,:4]; q+=[np.sign(d),np.log2(1+np.abs(d))/16*np.sign(d),np.clip(lg[...,4:5]-lg[...,:4],-6,6)/3,(d==0).astype(np.float32),np.clip(np.abs(d),0,3)/3]
    s=y-f[...,1:4].sum(-1,keepdims=True); p=lg[...,4:5]-(lg[...,1:2]+lg[...,2:4]); q+=[np.sign(s),np.log2(1+np.abs(s))/16,np.clip(p,-6,6)/3, np.clip(lg[...,4:5]-2*lg[...,1:4],-6,6)/3]
    return np.concatenate(q,-1).astype(np.float32)
NF=feats(np.ones((1,13,5),np.int64)).shape[-1]
def init(seed,maxlen,w=192,e=24):
    k=iter(jax.random.split(jax.random.PRNGKey(seed),20)); L=lambda a,b:(jax.random.normal(next(k),(a,b))*np.sqrt(2/a),jnp.zeros(b))
    return {'r1':L(NF,w),'r2':L(w,w),'r3':L(w,w),'h1':L(2*w,w),'h2':L(w,w),'emb':jax.random.normal(next(k),(V+1,e))*.5,'d1':L(w+e*(maxlen)+maxlen,2*w),'d2':L(2*w,w),'o':L(w,V)}
A=lambda p,x:x@p[0]+p[1]; act=jax.nn.silu
def enc(p,x):
    z=act(A(p['r1'],x)); z=z+act(A(p['r2'],z)); z=z+act(A(p['r3'],z)); g=jnp.concatenate([z.mean(-2),z.max(-2)],-1); h=act(A(p['h1'],g)); return h+act(A(p['h2'],h))
def dec(p,h,prev,pos,maxlen):
    """logits of the next token from h and the tokens written so far (prev: ... x maxlen, V where not yet written)"""
    e=p['emb'][prev]; z=jnp.concatenate([h,e.reshape(e.shape[:-2]+(-1,)),jax.nn.one_hot(pos,maxlen)],-1); z=act(A(p['d1'],z)); z=act(A(p['d2'],z)); return A(p['o'],z)
def loss(p,x,t):
    B,M=t.shape; h=enc(p,x); tk=jnp.where(t==PAD,V,t); m=jnp.tril(jnp.ones((M,M),bool),-1); prev=jnp.where(m[None],tk[:,None,:],V)
    lg=jax.nn.log_softmax(dec(p,jnp.repeat(h[:,None],M,1),prev,jnp.tile(jnp.arange(M),(B,1)),M)); n=(t!=PAD); return -(jnp.take_along_axis(lg,jnp.where(n,t,0)[...,None],-1)[...,0]*n).sum()/B
def train(p,cpu,seed,target,kmin,kmax,maxlen,B=512,lr=1e-3,log=None,steps0=0):
    """train for a given number of CPU seconds (all threads); returns weights and the CPU spent, compilation included"""
    c0=time.process_time(); total=None; opt=optax.adam(lambda s:1.0); st=opt.init(p)
    @jax.jit
    def step(p,st,x,t,lr):
        l,g=jax.value_and_grad(loss)(p,x,t); g=jax.tree.map(lambda a:jnp.clip(a,-1,1),g); u,st=opt.update(g,st); return jax.tree.map(lambda a,b:a+lr*b,p,u),st,l
    i=0; av=[]
    while True:
        u=(time.process_time()-c0)/cpu
        if u>=1: break
        r,t=make(seed*1000003+i,B,kmin,kmax,target,maxlen); p,st,l=step(p,st,feats(r),t,lr*min(1,(i+1)/200)*max(.03,1-u)); i+=1; av.append(float(l))
        if log and i%log==0: print(f'step {i} cpu {time.process_time()-c0:.0f} loss {np.mean(av[-log:]):.3f}',flush=True)
    return p,time.process_time()-c0,i,float(np.mean(av[-200:]))
