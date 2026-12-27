"""The learned side of v1: how likely is a column a part of the law behind the target? One row map, mean and max over the rows, one hidden layer: about 9,000 weights, no pretrained
weights, no attention. Lessons are laws the engine's own language makes up (weave.c, lessons); after the engine has verified concepts, those are building blocks of the lessons too."""
import ctypes,os,sys,time,pickle
import numpy as np, jax, jax.numpy as jnp, optax
P_=ctypes.c_void_p; G=ctypes.CDLL(os.environ.get('WEAVE','/home/claude/nn/weave.so')); G.lessons.argtypes=[ctypes.c_uint64]+[ctypes.c_int]*3+[P_,P_]; G.weave.argtypes=[ctypes.c_int,P_,P_]+[ctypes.c_int]*4+[ctypes.c_uint64,P_,P_]
NF,W=G.nfeat(),G.width()
def set_lib(lib):
    n=len(lib); a=np.array([c[0] for c in lib]+[0],np.int32); l=np.array([len(c[1]) for c in lib]+[0],np.int32); b=np.zeros((n+1,64),np.int32)
    for i,c in enumerate(lib): b[i,:len(c[1])]=c[1]
    G.set_lib(n,a.ctypes.data,l.ctypes.data,b.ctypes.data)
def lessons(seed,B,kmin,kmax):
    x=np.empty((B,13,NF),np.float32); y=np.empty(B,np.float32); G.lessons(seed,B,kmin,kmax,x.ctypes.data,y.ctypes.data); return x,y
def init(seed):
    k=jax.random.split(jax.random.PRNGKey(seed),4); q=lambda i,a,b:jax.random.normal(k[i],(b,a))*np.sqrt(2/a)
    return [q(0,NF,W),jnp.zeros(W),q(1,W,W)*.5,jnp.zeros(W),q(2,2*W,W),jnp.zeros(W),q(3,W,1)[0]*.3,jnp.zeros(())]
def fwd(p,x):
    h=jax.nn.relu(x@p[0].T+p[1]); h=h+jax.nn.relu(h@p[2].T+p[3]); g=jnp.concatenate([h.mean(-2),h.max(-2)],-1); return jax.nn.relu(g@p[4].T+p[5])@p[6]+p[7]
def loss(p,x,y): return optax.sigmoid_binary_cross_entropy(fwd(p,x),y).mean()
def train(p,cpu,seed,kmin=2,kmax=7,B=1024,lr=2e-3,log=0):
    c0=time.process_time(); opt=optax.adam(1.0); st=opt.init(p)
    @jax.jit
    def step(p,st,x,y,lr): l,g=jax.value_and_grad(loss)(p,x,y); u,st=opt.update(g,st); return jax.tree.map(lambda a,b:a+lr*b,p,u),st,l
    i=0; av=[]
    while (u:=(time.process_time()-c0)/cpu)<1:
        x,y=lessons(seed*1000003+i,B,kmin,kmax); p,st,l=step(p,st,x,y,lr*min(1,(i+1)/100)*max(.02,1-u)); av.append(float(l)); i+=1
        if log and i%log==0: print(f'step {i} cpu {time.process_time()-c0:.0f} loss {np.mean(av[-log:]):.4f}',flush=True)
    return p,time.process_time()-c0,i,float(np.mean(av[-200:]))
def load(p): v=np.concatenate([np.asarray(a,np.float32).ravel() for a in p]).copy(); assert len(v)==G.net_size(); G.set_net(v.ctypes.data)
def weave(rows,y,W,K,M,mode,seed=1):
    r=np.array(rows,np.int64); t=np.array(y,np.int64); o=np.zeros(512,np.int32); s=np.zeros(2,np.int64); n=G.weave(len(y),r.ctypes.data,t.ctypes.data,W,K,M,mode,seed,o.ctypes.data,s.ctypes.data); return [int(v) for v in o[:n]],s
