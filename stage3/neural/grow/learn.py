"""Forming an operation from a table of examples: N and L. Nobody tells them where an output symbol came from, nor any operation.
  N  relations are learned (two layers), and from them who stays, who comes first and what is written.
  L  the same three outputs, each one linear layer on facts we name: my symbol, parities, first/last, and for every symbol whether it occurs before/after me (with my symbol); for order the pair of symbols.
Many tables are learned side by side. Afterwards every part is a small table of yes and no (rule.py); the shrinking and the checks are the same for all."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import functools,jax,jax.numpy as jnp,optax; from rule import *
jax.config.update("jax_compilation_cache_dir","/home/claude/lang/jax"); jax.config.update("jax_persistent_cache_min_compile_time_secs",1.)
E,NX,TY=60,5,10; EB=np.array([[b>>2==s for s in range(4)]+[2*(b>>1&1)-1,2*(b&1)-1] for b in range(16)],np.float32); rl=lambda p,x:x@p[0]+p[1]; TRI=np.tril(np.ones((NX,NX)),-1).astype(np.float32)      # TRI[i,j]: j stands before i
def init_n(k):
    ks=iter(jax.random.split(k,12)); w=lambda i,o,s=1.:(jax.random.normal(next(ks),(i,o))*s*(1/i)**.5,jnp.zeros(o)); return dict(a=w(12,12),b=w(12,4),a2=w(16,4),c=w(20,12),d=w(12,4),c2=w(16,4),e=w(14,12),f=w(12,3),g=w(20,12),h=w(12,1),g2=w(16,1))
def pieces_n(P,sg):
    """rel1(ei,ej)->4 (two before, two after), rel2 on (e,r1), stay on (e,r1,r2), order on pairs of (e,r1)"""
    two=lambda a,b,k,x,y:sg*(rl(P[b],jnp.tanh(rl(P[a],jnp.concatenate([x,y],-1))))+rl(P[k],(x[...,:4,None]*y[...,None,:4]).reshape(x.shape[:-1]+(16,)))); return (lambda x,y:two("a","b","a2",x,y)),(lambda x,y:two("c","d","c2",x,y)),(lambda z:rl(P["f"],jnp.tanh(rl(P["e"],z)))),(lambda x,y:two("g","h","g2",x,y)[...,0])
SIDE=np.array([0,0,1,1])
def bits(lg,live):
    """is there anyone on my side for whom it holds"""
    p=jax.nn.log_sigmoid(-lg)*live[None,:,None]*jnp.where(SIDE==0,TRI[...,None],TRI.T[...,None]); return 1-jnp.exp(p.sum(1))
def one_n(P,x,n,sg):
    live=(jnp.arange(NX)<n).astype(jnp.float32); i=jnp.arange(NX); e=jnp.asarray(EB)[x*4+(i&1)*2+((n-1-i)&1)]; r1,r2,cn,od=pieces_n(P,sg); X=lambda z:(jnp.broadcast_to(z[:,None],(NX,NX,z.shape[-1])),jnp.broadcast_to(z[None],(NX,NX,z.shape[-1])))
    b1=bits(r1(*X(e)),live); z1=jnp.concatenate([e,2*b1-1],1); b2=bits(r2(*X(z1)),live); c=cn(jnp.concatenate([z1,2*b2-1],1)); o=od(*X(z1)); return c,o,live,(b1*(1-b1)).sum()+(b2*(1-b2)).sum()
def init_l(k): return dict(c=jax.random.normal(k,(32+4+4,3))*.01,cb=jnp.zeros(3),o=jnp.zeros((16+8,)),ob=jnp.zeros(()))
def fact_l(x,pf,pb,occ):
    """occ[...,8]: symbol s occurs before / after me"""
    o=jax.nn.one_hot(x,4); return jnp.concatenate([(o[...,:,None]*occ[...,None,:]).reshape(x.shape+(32,)),o,jnp.stack([pf,pb,(occ[...,:4].max(-1)==0)*1.,(occ[...,4:].max(-1)==0)*1.],-1)],-1)
def ord_l(P,xi,xj,fi,fj): return (jax.nn.one_hot(xi,4)[...,:,None]*jax.nn.one_hot(xj,4)[...,None,:]).reshape(xi.shape+(16,))@P["o"][:16]+fi@P["o"][16:20]+fj@P["o"][20:]+P["ob"]
def one_l(P,x,n,sg):
    live=(jnp.arange(NX)<n).astype(jnp.float32); i=jnp.arange(NX); o=jax.nn.one_hot(x,4)*live[:,None]; occ=jnp.concatenate([(TRI@o>0),(TRI.T@o>0)],1).astype(jnp.float32); f=fact_l(x,(i&1)*1.,((n-1-i)&1)*1.,occ); c=f@P["c"]+P["cb"]; g=f[:,-4:]; A=lambda z:jnp.broadcast_to(z[:,None],(NX,NX)+z.shape[1:]); B=lambda z:jnp.broadcast_to(z[None],(NX,NX)+z.shape[1:]); return c,ord_l(P,A(x),B(x),A(g),B(g)),live,0.
KA=24                                                                    # ways to read one example: which elements were written, how often, in which order
@functools.lru_cache(200000)
def readings(x,y,M):
    """every way this value can have been written from this list, given what is written for each symbol. None: more than KA ways"""
    out=[]; n=len(x)
    def go(p,used):
        if len(out)>KA: return
        if p==len(y): out.append(used); return
        for i in range(n):
            if M[x[i]]==y[p] and all(i!=a for a,_ in used):
                go(p+1,used+((i,1),))
                if p+1<len(y) and y[p+1]==y[p]: go(p+2,used+((i,2),))
    go(0,())
    if not 0<len(out)<=KA: return None
    C=np.zeros((KA,NX),np.int8); O=np.zeros((KA,NX,NX),np.int8); w=np.full(KA,-1e9,np.float32)
    for k,u in enumerate(out):
        w[k]=0
        for i,c in u: C[k,i]=c
        for a in range(len(u)):
            for b in range(a+1,len(u)): i,j=u[a][0],u[b][0]; O[k,min(i,j),max(i,j)]=1 if i<j else -1
    return C,O,w
def nll(P,x,n,C,O,w,sg,one):
    """the exact chance of the value: all ways to read it are added up. An example that can be read in one way only is a plain label for every element and every pair"""
    c,o,live,mess=one(P,x,n,sg); c=jax.nn.log_softmax(c)*live[:,None]; pick=(jax.nn.one_hot(C,3)*c).sum((1,2)); od=(jnp.where(O>0,jax.nn.log_sigmoid(o),0)+jnp.where(O<0,jax.nn.log_sigmoid(-o),0)).sum((1,2)); return -jax.nn.logsumexp(pick+od+w)+.05*mess
def fitter(kind,steps,first=150):
    """several short starts; the best of them goes on"""
    one,ini=(one_n,init_n) if kind=="N" else (one_l,init_l); lr=.02 if kind=="N" else .1; sch=lambda k:jnp.where(k<first,lr,lr*(.1+.9*.5*(1+jnp.cos(jnp.pi*(k-first)/steps)))); op=optax.chain(optax.clip_by_global_norm(1.),optax.scale_by_adam(),optax.scale_by_schedule(lambda k:-sch(k)))
    def loss(P,sg,D): X,n,C,O,R,w=D; return (jax.vmap(lambda x,n,c,o,r:nll(P,x,n,c,o,r,sg,one))(X,n,C,O,R)*w).sum()/w.sum()+(2e-4 if kind=="N" else 5e-4)*sum(jnp.abs(v[0] if isinstance(v,tuple) else v).sum() for k,v in P.items())
    def go(P,S,D,i0,k,s0,s1):
        def f(c,i): P,S=c; l,g=jax.value_and_grad(loss)(P,s0+(s1-s0)*i/k,D); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        (P,S),l=jax.lax.scan(f,(P,S),jnp.arange(k)); return P,S,l[-5:].mean()
    def fit(P0,X,n,C,O,R,w):
        D=(X,n,C,O,R,w)
        def start(P): return go(P,op.init(P),D,0,first,1.,1.2)
        P,S,l=jax.vmap(start)(P0); j=l.argmin(); P,S=jax.tree.map(lambda a:a[j],(P,S)); P,S,l=go(P,S,D,first,steps,1.2,3.); return P,l
    return jax.jit(jax.vmap(fit))
def writing(T):
    M=[0,1,2,3]
    for x,y in T:
        if y and len(set(x))==1: M[x[0]]=y[0]
    return tuple(M)
def ordered(r,od):
    """only the ways that follow a given order"""
    C,O,w=r; w=w.copy(); at={i:k for k,i in enumerate(od)}
    for k in np.nonzero(w>-1)[0]:
        if any((O[k,i,j]==1)!=(at[i]<at[j]) for i,j in zip(*np.nonzero(O[k]))): w[k]=-1e9
    return (C,O,w) if (w>-1).any() else None
def pack(T,od=None):
    """the examples that say most: long lists with many symbols and few ways to read them"""
    M=writing(T); Z=[(x,readings(tuple(x),tuple(y),M)) for x,y in T if x]; Z=Z if od is None else [(x,r and ordered(r,od(x))) for x,r in Z]; Z=sorted([z for z in Z if z[1] is not None],key=lambda z:(-len(set(z[0])),-len(z[0]),z[0])); Z=Z[:E//2]+[Z[k] for k in np.linspace(E//2,len(Z)-1,E-E//2).astype(int)] if len(Z)>E else Z
    X=np.zeros((E,NX),int);n=np.zeros(E,int);C=np.zeros((E,KA,NX),np.int8);O=np.zeros((E,KA,NX,NX),np.int8);R=np.zeros((E,KA),np.float32);w=np.zeros(E,np.float32)
    for i,(x,(c,o,r)) in enumerate(Z): X[i,:len(x)]=x; n[i]=len(x); C[i],O[i],R[i]=c,o,r; w[i]=1
    w[0]=max(w[0],1e-6); return X,n,C,O,R,w
B_=np.arange(16); EB256=np.array([np.concatenate([EB[z&15],[2*(z>>4+t&1)-1 for t in range(4)]]) for z in range(256)],np.float32); EB4096=np.array([np.concatenate([EB[z&15],[2*(z>>4+t&1)-1 for t in range(8)]]) for z in range(4096)],np.float32)
npr=lambda P:{k:tuple(np.asarray(a) for a in v) if isinstance(v,tuple) else np.asarray(v) for k,v in P.items()}
def harden(P,kind,mp):
    """read every part as yes or no"""
    if kind=="N":
        li=lambda k,x:x@P[k][0]+P[k][1]; two=lambda a,b,k,x,y:li(b,np.tanh(li(a,np.concatenate([x,y],1))))+li(k,(x[:,:4,None]*y[:,None,:4]).reshape(-1,16)); i,j=np.divmod(np.arange(256),16); r1=two("a","b","a2",EB[i],EB[j])>0; i,j=np.divmod(PAIR,256); r2=two("c","d","c2",EB256[i],EB256[j])>0; o=two("g","h","g2",EB256[i],EB256[j])[:,0]>0; c=li("f",np.tanh(li("e",EB4096))).argmax(1); return Rule(4,4,[0,0,1,1]*2,r1.T,r2.T,c,ST&255,o,mp)
    i,j=np.divmod(np.arange(256),16); r1=np.stack([(j>>2)==s for s in range(4)]*2); x=ST>>2&3; occ=np.stack([ST>>4+t&1 for t in range(8)],1).astype(np.float32); f=np.asarray(fact_l(jnp.asarray(x),(ST>>1&1)*1.,(ST&1)*1.,occ)); c=(f@P["c"]+P["cb"]).argmax(1); fi=f[:,-2]>0; la=f[:,-1]>0; cls=(ST&15)|fi*16|la*32; g=lambda z:np.stack([z>>1&1,z&1,z>>4&1,z>>5&1],1).astype(np.float32); i,j=np.divmod(PAIR,256); xi,xj=i>>2&3,j>>2&3; o=P["o"][:16][xi*4+xj]+g(i)@P["o"][16:20]+g(j)@P["o"][20:]+P["ob"]>0; return Rule(8,0,[0]*4+[1]*4,r1,0,c,cls,o,mp)
class Former:
    """forms rules for a batch of tables: several short starts, the best goes on. One start in four begins from the weights of a rule that was confirmed before (once there is one)"""
    def __init__(s,kind,steps,batch,seeds,first=150): s.kind,s.batch,s.seeds,s.k=kind,batch,seeds,0; s.f=fitter(kind,steps,first); s.ini=jax.jit(jax.vmap(jax.vmap(init_n if kind=="N" else init_l))); s.lib=[]
    def __call__(s,tables,orders=None):
        n=len(tables); Z=[pack(t,o) for t,o in zip(tables,orders or [None]*n)]; Z=Z+[Z[-1]]*(s.batch-n); D=[np.stack([z[i] for z in Z]) for i in range(6)]; s.k+=1; P0=s.ini(jax.random.split(jax.random.PRNGKey(s.k),s.batch*s.seeds).reshape(s.batch,s.seeds,2))
        if s.lib: Q=s.lib[s.k%len(s.lib)]; P0=jax.tree.map(lambda a,q:a.at[:,0].set(q),P0,Q)
        P_,l=s.f(P0,*D); s.last=P_=npr(P_); out=[]
        for t in range(n): d=Data(*zip(*tables[t])); r=harden(s.pick(t),s.kind,writing(tables[t])); out.append((shrink(r,d),d.fit(r,0)/d.n))
        return out
    def pick(s,t): return {k:tuple(a[t] for a in v) if isinstance(v,tuple) else v[t] for k,v in s.last.items()}
    def good(s,t): P=s.pick(t); s.lib.append(jax.tree.map(jnp.asarray,P))
