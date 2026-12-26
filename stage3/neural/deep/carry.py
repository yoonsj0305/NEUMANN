"""N and L: learning what to carry along, from the front and from the back. Nobody says how much is carried nor what it means; both vectors start at zero and change with every symbol.
  N  h' = tanh(W[symbol] h + b[symbol]), what is written is read from both vectors through one more nonlinear layer      L  the same without any nonlinearity
What is written: nothing, one symbol, or one symbol twice. The chance of a whole answer adds up every way of cutting it into what each element wrote. No label is ever given for an element.
Then the learner is asked: beginnings (endings) after which it answers alike are one thing carried. That gives a machine, and the machine is checked against the real table by the exact part."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import jax,jax.numpy as jnp,optax; from scan import *
jax.config.update("jax_compilation_cache_dir","/home/claude/lang/jax"); jax.config.update("jax_persistent_cache_min_compile_time_secs",1.)
E,NX,TY,D,HD=128,5,10,8,16
def init(k): k=jax.random.split(k,6); f=lambda q:(jax.random.normal(q,(4,D,D))*.5/D**.5+.4*jnp.eye(D)); return dict(W=f(k[0]),b=jax.random.normal(k[1],(4,D))*.5,W2=f(k[2]),b2=jax.random.normal(k[3],(4,D))*.5,V=jax.random.normal(k[4],(4,HD,2*D))*.4,c=jnp.zeros((4,HD)),R=jax.random.normal(k[5],(HD,9))*.3,u=jnp.zeros((4,9)))
def nll(P,x,y,live,m,lin):
    g=(lambda z:z) if lin else jnp.tanh; ok2=jnp.concatenate([jnp.zeros(2),(y[1:]==y[:-1])*1.])
    def carry(W,b,x,live):
        def f(h,z): s,l=z; n=g(W[s]@h+b[s]); return jnp.where(l,n,h),h
        return jax.lax.scan(f,jnp.zeros(D),(x,live))[1]
    hf=carry(P["W"],P["b"],x,live); hb=carry(P["W2"],P["b2"],x[::-1],live[::-1])[::-1]; z=jnp.concatenate([hf,hb],1); e=jax.nn.softmax(jax.vmap(lambda s,z:g(P["V"][s]@z+P["c"][s])@P["R"]+P["u"][s])(x,z))
    def f(a,z): e,l=z; one=jnp.concatenate([jnp.zeros(1),e[1+y]]); two=jnp.concatenate([jnp.zeros(1),e[5+y]])*ok2; n=a*e[0]+jnp.roll(a,1).at[0].set(0)*one+jnp.roll(a,2).at[:2].set(0)*two; return jnp.where(l,n,a),None
    a,_=jax.lax.scan(f,jnp.zeros(TY+1).at[0].set(1.),(e,live)); return -jnp.log(a[m]+1e-9)
def fitter(lin,steps):
    op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.cosine_onecycle_schedule(steps,.02)))
    def loss(P,B): X,Y,V,M,w=B; return (jax.vmap(lambda x,y,v,m:nll(P,x,y,v,m,lin))(X,Y,V,M)*w).sum()/w.sum()+1e-4*sum(jnp.abs(v).sum() for v in P.values())
    def fit(P,B):
        def f(c,i): P,S=c; l,g=jax.value_and_grad(loss)(P,B); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        (P,S),l=jax.lax.scan(f,(P,op.init(P)),jnp.arange(steps)); return P,l[-5:].mean()
    return jax.jit(jax.vmap(jax.vmap(fit,(0,None))))
WORDS=[()]+[(b,) for b in range(4)]+[(b,b) for b in range(4)]; CX=[()]+[(a,) for a in range(4)]+[(a,b) for a in range(4) for b in range(4)]
def ask(P,lin):
    g=(lambda z:z) if lin else np.tanh
    def after(W,b,depth):
        H={():np.zeros(D)}
        for n in range(1,depth+1):
            for u in itertools.product(range(4),repeat=n): H[u]=g(W[u[-1]]@H[u[:-1]]+b[u[-1]])
        return H
    F,B=after(P["W"],P["b"],4),after(P["W2"],P["b2"],4); say=lambda hf,hb:np.stack([(g(np.concatenate([np.repeat(hf,len(hb),0),np.tile(hb,(len(hf),1))],1)@P["V"][a].T+P["c"][a])@P["R"]+P["u"][a]).argmax(1).reshape(len(hf),len(hb)) for a in range(4)],2)
    def quotient(H,Z,front,most):
        """beginnings after which everything is answered alike, whatever follows"""
        U=list(H); e=say(np.stack([H[u] for u in U]),Z) if front else say(Z,np.stack([H[u] for u in U])).transpose(1,0,2); sg={u:e[k].tobytes() for k,u in enumerate(U)}; st={sg[()]:0}; first=[()]; nx={}; k=0
        while k<len(first):
            u=first[k]; k+=1
            if len(u)>=4: return None
            for a in range(4):
                v=u+(a,)
                if sg[v] not in st:
                    if len(st)==most: return None
                    st[sg[v]]=len(st); first.append(v)
                nx[st[sg[u]],a]=st[sg[v]]
        return first,nx
    zf=np.stack([F[u] for u in CX]); zb=np.stack([B[u] for u in CX]); f=quotient(F,zb,True,MK); b=quotient(B,zf,False,MJ)
    if f is None or b is None: return None
    c=MachC(); c.kf,c.kb=len(f[0]),len(b[0]); e=say(np.stack([F[u] for u in f[0]]),np.stack([B[u] for u in b[0]]))
    for (h,a),t in f[1].items(): c.nf[h*4+a]=t
    for (h,a),t in b[1].items(): c.nb[h*4+a]=t
    for i in range(c.kf):
        for j in range(c.kb):
            for a in range(4):
                w=WORDS[e[i,j,a]]; k=(i*MJ+j)*4+a; c.el[k]=len(w)
                for q,s in enumerate(w): c.es[2*k+q]=s
    return Scan(c)
class Learner:
    """operations for a batch of tables. Every start is asked, not only the best one"""
    def __init__(s,kind,steps=400,batch=8,starts=4): s.name=dict(N="network",L="linear")[kind]; s.lin=kind=="L"; s.batch=batch; s.starts=starts; s.k=0; s.f=fitter(s.lin,steps); s.ini=jax.jit(jax.vmap(jax.vmap(init)))
    def fits(s,T): return plausible(T)
    def pack(s,T):
        Z=[z for z in T if z[0] and len(z[0])<=NX and len(z[1])<=TY]; X=np.zeros((E,NX),int); Y=np.zeros((E,TY),int); V=np.zeros((E,NX),bool); M=np.zeros(E,int); w=np.zeros(E,np.float32)
        for i,(x,y) in enumerate(Z[:E]): X[i,:len(x)]=x; V[i,:len(x)]=1; Y[i,:len(y)]=y; M[i]=len(y); w[i]=1
        w[0]=max(w[0],1e-6); return X,Y,V,M,w
    def learned(s,tables):
        n=len(tables); B=[s.pack(T) for T in tables]; B=B+[B[-1]]*(s.batch-n); s.k+=1; P0=s.ini(jax.random.split(jax.random.PRNGKey(s.k),s.batch*s.starts).reshape(s.batch,s.starts,2)); P,l=s.f(P0,tuple(np.stack([z[i] for z in B]) for i in range(5))); P={k:np.asarray(v,float) for k,v in P.items()}; l=np.asarray(l); out=[]
        for k,T in enumerate(tables):
            got=[]; best=0.
            for z in np.argsort(l[k]):
                q=ask({n:v[k,z] for n,v in P.items()},s.lin)
                if q is None: continue
                near=sum(q(x)==y for x,y in T)/len(T); best=max(best,near)
                if near==1: got.append(q)
            got.sort(key=lambda q:q.size()); out.append((got,max(best,float(np.exp(-l[k].min()))*.9)))
        return out
