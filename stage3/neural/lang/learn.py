"""Forming an operation from a table of examples: N and L. Nobody tells them where an output symbol came from, nor any operation.
  N  relations are learned (two layers), and from them who stays, who comes first and what is written.
  L  the same three outputs, each one linear layer on facts we name: my symbol, parities, first/last, and for every symbol whether it occurs before/after me (with my symbol); for order the pair of symbols.
Many tables are learned side by side. Afterwards every part is a small table of yes and no (rule.py); the shrinking and the checks are the same for all."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import jax,jax.numpy as jnp,optax; from rule import *
jax.config.update("jax_compilation_cache_dir","/home/claude/lang/jax"); jax.config.update("jax_persistent_cache_min_compile_time_secs",1.)
E,NX,TY=60,5,10; EB=np.array([[b>>2==s for s in range(4)]+[2*(b>>1&1)-1,2*(b&1)-1] for b in range(16)],np.float32); rl=lambda p,x:x@p[0]+p[1]; TRI=np.tril(np.ones((NX,NX)),-1).astype(np.float32)      # TRI[i,j]: j stands before i
def init_n(k):
    ks=iter(jax.random.split(k,12)); w=lambda i,o,s=1.:(jax.random.normal(next(ks),(i,o))*s*(1/i)**.5,jnp.zeros(o)); return dict(a=w(12,12),b=w(12,4),a2=w(16,4),c=w(20,12),d=w(12,4),c2=w(16,4),e=w(14,12),f=w(12,3),g=w(20,12),h=w(12,1),g2=w(16,1),m=jax.random.normal(next(ks),(4,4))*.3)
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
def init_l(k): return dict(c=jax.random.normal(k,(32+4+4,3))*.01,cb=jnp.zeros(3),o=jnp.zeros((16+8,)),ob=jnp.zeros(()),m=jax.random.normal(k,(4,4))*.3)
def fact_l(x,pf,pb,occ):
    """occ[...,8]: symbol s occurs before / after me"""
    o=jax.nn.one_hot(x,4); return jnp.concatenate([(o[...,:,None]*occ[...,None,:]).reshape(x.shape+(32,)),o,jnp.stack([pf,pb,(occ[...,:4].max(-1)==0)*1.,(occ[...,4:].max(-1)==0)*1.],-1)],-1)
def ord_l(P,xi,xj,fi,fj): return (jax.nn.one_hot(xi,4)[...,:,None]*jax.nn.one_hot(xj,4)[...,None,:]).reshape(xi.shape+(16,))@P["o"][:16]+fi@P["o"][16:20]+fj@P["o"][20:]+P["ob"]
def one_l(P,x,n,sg):
    live=(jnp.arange(NX)<n).astype(jnp.float32); i=jnp.arange(NX); o=jax.nn.one_hot(x,4)*live[:,None]; occ=jnp.concatenate([(TRI@o>0),(TRI.T@o>0)],1).astype(jnp.float32); f=fact_l(x,(i&1)*1.,((n-1-i)&1)*1.,occ); c=f@P["c"]+P["cb"]; g=f[:,-4:]; A=lambda z:jnp.broadcast_to(z[:,None],(NX,NX)+z.shape[1:]); B=lambda z:jnp.broadcast_to(z[None],(NX,NX)+z.shape[1:]); return c,ord_l(P,A(x),B(x),A(g),B(g)),live,0.
def nll(P,x,n,y,m,sg,one):
    """exact chance of writing y when every yes/no is thrown on its own: places come from counting who is written before me"""
    c,o,live,mess=one(P,x,n,sg); c=jax.nn.softmax(c); c=c*live[:,None]+(1-live[:,None])*jnp.array([1.,0,0]); p=jax.nn.sigmoid(o); bef=jnp.where(TRI>0,p.T,1-p)*(1-jnp.eye(NX))                # bef[i,j]: j is written before i
    def place(i):
        def f(d,j): q=bef[i,j]*c[j]; return d*(1-q[1]-q[2])+jnp.roll(d,1).at[0].set(0)*q[1]+jnp.roll(d,2).at[:2].set(0)*q[2],None
        return jax.lax.scan(f,jnp.zeros(TY+1).at[0].set(1.),jnp.arange(NX))[0]
    d=jax.vmap(place)(jnp.arange(NX)); s=(c[:,1:2]+c[:,2:3])*d+c[:,2:3]*jnp.roll(d,1,1).at[:,0].set(0); w=jax.nn.softmax(P["m"],1)[x]; hit=(s[:,:TY]*w[:,y]).sum(0); t=jnp.arange(TY)<m
    def g(d,j): return d*c[j,0]+jnp.roll(d,1).at[0].set(0)*c[j,1]+jnp.roll(d,2).at[:2].set(0)*c[j,2],None
    k=jax.lax.scan(g,jnp.zeros(TY+1).at[0].set(1.),jnp.arange(NX))[0][m]; return -(jnp.log(hit+1e-6)*t).sum()-jnp.log(k+1e-6)+.05*mess
def fitter(kind,steps,first=150):
    """several short starts; the best of them goes on"""
    one,ini=(one_n,init_n) if kind=="N" else (one_l,init_l); lr=.02 if kind=="N" else .1; sch=lambda k:jnp.where(k<first,lr,lr*(.1+.9*.5*(1+jnp.cos(jnp.pi*(k-first)/steps)))); op=optax.chain(optax.clip_by_global_norm(1.),optax.scale_by_adam(),optax.scale_by_schedule(lambda k:-sch(k)))
    def loss(P,sg,D): X,n,Y,m,w=D; return (jax.vmap(lambda x,n,y,m:nll(P,x,n,y,m,sg,one))(X,n,Y,m)*w).sum()/w.sum()+(2e-4 if kind=="N" else 5e-4)*sum(jnp.abs(v[0] if isinstance(v,tuple) else v).sum() for k,v in P.items() if k!="m")
    def go(P,S,D,i0,k,s0,s1):
        def f(c,i): P,S=c; l,g=jax.value_and_grad(loss)(P,s0+(s1-s0)*i/k,D); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        (P,S),l=jax.lax.scan(f,(P,S),jnp.arange(k)); return P,S,l[-5:].mean()
    def fit(P0,X,n,Y,m,w,M):
        D=(X,n,Y,m,w)
        def start(P): P=P|dict(m=P["m"]+2.5*M); return go(P,op.init(P),D,0,first,1.,1.2)                      # M: what comes out of lists made of one symbol only
        P,S,l=jax.vmap(start)(P0); j=l.argmin(); P,S=jax.tree.map(lambda a:a[j],(P,S)); P,S,l=go(P,S,D,first,steps,1.2,3.); return P,l
    return jax.jit(jax.vmap(fit))
def pack(T):
    """T: list of (list, value) with list <= 5 and value <= 10"""
    M=np.zeros((4,4),np.float32)
    for x,y in T:
        if len(set(x))==1 and len(set(y))==1: M[x[0],y[0]]+=1
    M/=np.maximum(M.sum(1,keepdims=True),1); T=sorted(T,key=lambda z:(-len(set(z[0])),-len(z[0]),z[0])) if len(T)>E else T; T=T[:E//2]+[T[k] for k in np.linspace(E//2,len(T)-1,E-E//2).astype(int)] if len(T)>E else T
    X=np.zeros((E,NX),int);n=np.zeros(E,int);Y=np.zeros((E,TY),int);m=np.zeros(E,int);w=np.zeros(E,np.float32)
    for i,(x,y) in enumerate(T[:E]): X[i,:len(x)]=x; n[i]=len(x); Y[i,:len(y)]=y; m[i]=len(y); w[i]=1
    return X,n,Y,m,w,M
B_=np.arange(16); EB256=np.array([np.concatenate([EB[z&15],[2*(z>>4+t&1)-1 for t in range(4)]]) for z in range(256)],np.float32); EB4096=np.array([np.concatenate([EB[z&15],[2*(z>>4+t&1)-1 for t in range(8)]]) for z in range(4096)],np.float32)
npr=lambda P:{k:tuple(np.asarray(a) for a in v) if isinstance(v,tuple) else np.asarray(v) for k,v in P.items()}
def harden(P,kind):
    """read every part as yes or no"""
    mp=np.asarray(P["m"]).argmax(1)
    if kind=="N":
        li=lambda k,x:x@P[k][0]+P[k][1]; two=lambda a,b,k,x,y:li(b,np.tanh(li(a,np.concatenate([x,y],1))))+li(k,(x[:,:4,None]*y[:,None,:4]).reshape(-1,16)); i,j=np.divmod(np.arange(256),16); r1=two("a","b","a2",EB[i],EB[j])>0; i,j=np.divmod(PAIR,256); r2=two("c","d","c2",EB256[i],EB256[j])>0; o=two("g","h","g2",EB256[i],EB256[j])[:,0]>0; c=li("f",np.tanh(li("e",EB4096))).argmax(1); return Rule(4,4,[0,0,1,1]*2,r1.T,r2.T,c,ST&255,o,mp)
    i,j=np.divmod(np.arange(256),16); r1=np.stack([(j>>2)==s for s in range(4)]*2); x=ST>>2&3; occ=np.stack([ST>>4+t&1 for t in range(8)],1).astype(np.float32); f=np.asarray(fact_l(jnp.asarray(x),(ST>>1&1)*1.,(ST&1)*1.,occ)); c=(f@P["c"]+P["cb"]).argmax(1); fi=f[:,-2]>0; la=f[:,-1]>0; cls=(ST&15)|fi*16|la*32; g=lambda z:np.stack([z>>1&1,z&1,z>>4&1,z>>5&1],1).astype(np.float32); i,j=np.divmod(PAIR,256); xi,xj=i>>2&3,j>>2&3; o=P["o"][:16][xi*4+xj]+g(i)@P["o"][16:20]+g(j)@P["o"][20:]+P["ob"]>0; return Rule(8,0,[0]*4+[1]*4,r1,0,c,cls,o,mp)
class Former:
    """forms rules for a batch of tables: several short starts, the best goes on. One start in four begins from the weights of a rule that was confirmed before (once there is one)"""
    def __init__(s,kind,steps,batch,seeds,first=150): s.kind,s.batch,s.seeds,s.k=kind,batch,seeds,0; s.f=fitter(kind,steps,first); s.ini=jax.jit(jax.vmap(jax.vmap(init_n if kind=="N" else init_l))); s.lib=[]
    def __call__(s,tables):
        n=len(tables); Z=[pack(t) for t in tables]; Z=Z+[Z[-1]]*(s.batch-n); D=[np.stack([z[i] for z in Z]) for i in range(6)]; s.k+=1; P0=s.ini(jax.random.split(jax.random.PRNGKey(s.k),s.batch*s.seeds).reshape(s.batch,s.seeds,2))
        if s.lib: Q=s.lib[s.k%len(s.lib)]; P0=jax.tree.map(lambda a,q:a.at[:,0].set(q),P0,Q)
        P_,l=s.f(P0,*D); s.last=P_=npr(P_); out=[]
        for t in range(n): d=Data(*zip(*tables[t])); r=harden(s.pick(t),s.kind); out.append((shrink(r,d),d.fit(r,0)/d.n))
        return out
    def pick(s,t): return {k:tuple(a[t] for a in v) if isinstance(v,tuple) else v[t] for k,v in s.last.items()}
    def good(s,t): P=s.pick(t); s.lib.append(jax.tree.map(jnp.asarray,P|dict(m=P["m"]*0+np.random.default_rng(len(s.lib)).normal(0,.3,(4,4)).astype(np.float32))))
