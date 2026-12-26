"""An incomplete concept as something that predicts. Seen: the table one problem gives of an unknown thing. Asked: what the thing answers where that problem never looked. Nobody is told what is inside."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
from relate import *
def near(T,Q):
    """memory: the answer to the most similar question seen"""
    K=list(T); 
    def d(a,b): n=max(len(a),len(b)); f=sum(x!=y for x,y in zip(a,b))+abs(len(a)-len(b)); g=sum(x!=y for x,y in zip(a[::-1],b[::-1]))+abs(len(a)-len(b)); return min(f,g)
    return [T[min(K,key=lambda k:(d(k,q),len(k)))] for q in Q]
class Combos:
    """what is known already: the program of the language (100,000 shortest) that agrees with most of the table, though it need not agree with all"""
    def __init__(s,B): s.M=np.empty((L.shelfn(),WW),np.int32); L.shelfall(P(s.M)); s.pl={val(int(k)):i for i,k in enumerate(Sp.PL_)}; s.c=np.array([L.shelfcost(i) for i in range(L.shelfn())])
    def best(s,T):
        z=[(s.pl[u],vid(v)) for u,v in T.items() if u in s.pl]
        if len(z)<8: return None,0.
        i=np.array([a for a,_ in z]); v=np.array([b for _,b in z]); g=(s.M[:,i]==v).sum(1); k=int(np.argmax(g*8.-s.c*4.)); return shelf_prog(k),g[k]/len(z)
    def __call__(s,T,Q): p,_=s.best(T); return [G.safe(p,q,[]) if p is not None else None for q in Q]
import jax,jax.numpy as jnp,optax
NP,NO,NE=9,12,176
def see(u):
    """what a learner sees of a question: its symbols counted from the front and from the back, how long it is, how many of each"""
    f=np.zeros((2,NP,5),np.float32); n=len(u)
    for i in range(NP): f[0,i,u[i] if i<n else 4]=1; f[1,i,u[n-1-i] if i<n else 4]=1
    return np.concatenate([f.ravel(),[n/8.,n%2],np.eye(12)[min(n,11)],[u.count(a)/4. for a in range(4)],[float(a in u) for a in range(4)]]).astype(np.float32)
DX=len(see(())); 
def tgt(v): return np.array([v[i] if i<len(v) else 4 for i in range(NO)])
def make(hidden,steps=250):
    op=optax.adamw(optax.cosine_onecycle_schedule(steps,.02),weight_decay=1e-2)
    def init(k): k=jax.random.split(k,3); return dict(A=jax.random.normal(k[0],(DX,hidden))*.15,a=jnp.zeros(hidden),B=jax.random.normal(k[1],(hidden,hidden))*.12,b=jnp.zeros(hidden),D=jax.random.normal(k[2],(hidden,NO*5))*.05,d=jnp.zeros(NO*5)) if hidden else dict(D=jnp.zeros((DX,NO*5)),d=jnp.zeros(NO*5))
    def out(W,x): h=x if not hidden else jnp.tanh(jnp.tanh(x@W["A"]+W["a"])@W["B"]+W["b"]); return (h@W["D"]+W["d"]).reshape(-1,NO,5)
    def loss(W,X,Y,w): l=jax.nn.log_softmax(out(W,X)); return -(jnp.take_along_axis(l,Y[...,None],2)[...,0].sum(1)*w).sum()/w.sum()
    def fit(k,X,Y,w):
        W=init(k)
        def f(c,_): W,S=c; g=jax.grad(loss)(W,X,Y,w); u,S=op.update(g,S,W); return (optax.apply_updates(W,u),S),0
        return jax.lax.scan(f,(W,op.init(W)),None,steps)[0][0]
    return jax.jit(jax.vmap(fit,(0,None,None,None))),jax.jit(lambda W,X:jax.nn.log_softmax(jax.vmap(out,(0,None))(W,X)).mean(0))
class Learner_:
    """four starts, averaged"""
    def __init__(s,hidden): s.f,s.o=make(hidden)
    def fit(s,T): Z=[z for z in T.items() if len(z[1])<=NO][:NE]; X=np.zeros((NE,DX),np.float32); Y=np.zeros((NE,NO),int); w=np.zeros(NE,np.float32); [(X.__setitem__(i,see(u)),Y.__setitem__(i,tgt(v)),w.__setitem__(i,1)) for i,(u,v) in enumerate(Z)]; return s.f(jax.random.split(jax.random.PRNGKey(0),4),X,Y,w)
    def say(s,W,Q):
        n=len(Q); m=-(-n//64)*64; X=np.zeros((m,DX),np.float32); [X.__setitem__(i,see(q)) for i,q in enumerate(Q)]; l=np.concatenate([np.asarray(s.o(W,X[i:i+64])) for i in range(0,m,64)])[:n].argmax(2); out=[]
        for r in l: k=next((i for i,a in enumerate(r) if a==4),NO); out.append(tuple(int(a) for a in r[:k]))
        return out
