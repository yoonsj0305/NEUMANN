"""Lessons the system makes for itself. Unknown = a machine drawn from its own space of small machines (not the drawing rule of the hidden worlds); surroundings = steps and programs it knows, drawn by how short they are.
One lesson: the right state (or hole) among the others that were just as possible there. The same lessons, the same facts, for every kind of learner.  python3 learn.py <seconds of lessons> <out>"""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
from look import *
def own_machine(r):
    c=MachC(); c.kf,c.kb=r.choice([(1,2),(2,1),(2,2),(1,3),(3,1),(2,3),(3,2)]); c.each=int(r.random()<.5)
    for K,N in((c.kf,c.nf),(c.kb,c.nb)):
        for h in range(K):
            for a in range(4): N[h*4+a]=r.randrange(K)
    for i in range(MK*MJ*4): c.el[i]=0
    for f in range(c.kf):
        for b in range(c.kb):
            for a in range(4):
                k=(f*MJ+b)*4+a; n=r.choice((0,1,1,2)); n=0 if c.each and a else n; c.el[k]=n
                for q in range(n): c.es[2*k+q]=a if r.random()<.5 else r.randrange(4)
    return Scan(c)
def lesson(B,r,NEG=24):
    m=own_machine(r); b=int(2**(r.random()*math.log2(KB)))-1; R0=np.empty(WW,np.int32); L.shelfrow(b,P(R0)); y=[None if u<0 else m(val(int(u))) for u in R0]; steps=[]
    for _ in range(r.choice((0,1,1,2,2,3))):
        if r.random()<.55:
            o=r.randrange(13); y=[None if v is None else G.UNARY[UN[o]](v) for v in y]; steps.append(o)
        else:
            o,s_,g=r.randrange(2),r.randrange(2),int(2**(r.random()*math.log2(NOG)))-1; L.shelfrow(g,P(R0)); q=[None if u<0 else val(int(u)) for u in R0]; y=[None if v is None or z is None else G.BINARY[BI[o]](v,z) if s_==0 else G.BINARY[BI[o]](z,v) for v,z in zip(y,q)]; steps.append(2*NU+2*NG*o+NG*s_+g)
    if len({v for v in y})<20 or any(v is not None and len(v)>40 for v in y): return None
    root=B.start([-1 if v is None else vid(v) for v in y]); st=root; c=u=0.; out=[]
    def pick(n,i,v):
        """half of the others at random, half the ones that look cheapest"""
        o=[j for j in range(n) if j!=i]; z=sorted(o,key=lambda j:v[j])[:NEG//2]; w=[j for j in o if j not in set(z)]; return [i]+z+r.sample(w,min(NEG-len(z),len(w)))
    for s_ in steps[::-1]:
        a,k,pr,_=B.kids(st); want=L.peel(int(st),int(s_),MIN)
        if want<0: return None
        h=L.hash(want); i=next((j for j,z in enumerate(k) if L.hash(int(z))==h),None)
        if i is None: return None
        ix=pick(len(k),i,pr)
        if len(ix)>4: T=B.own([k[j] for j in ix]); out.append((False,T,c+pr[ix],np.full(len(ix),u+math.log(len(k)+1))))
        c+=pr[i]; u+=math.log(len(k)+1); st=int(k[i])
    T,_=B.holes(st); i=np.nonzero(T.which==b)[0]
    if len(i) and T.n>5:
        i=int(i[0]); ix=pick(T.n,i,T.which); o=[0]; U=[]; Y=[]
        for j in ix: U.append(T.U[T.off[j]:T.off[j+1]]); Y.append(T.Y[T.off[j]:T.off[j+1]]); o.append(o[-1]+len(U[-1]))
        out.append((True,Table(T.which[ix],I32(o),T.wide[ix],I32(np.concatenate(U)),I32(np.concatenate(Y))),c+B.lp[T.which[ix]],np.full(len(ix),u+math.log(T.n+1))))
    return out
def lessons(sec,seed,B=None):
    B=B or Bench(questions("lessons")); r=random.Random(seed); D=[]; t=time.process_time(); n=0; mark=L.nvals()
    while time.process_time()-t<sec:
        z=lesson(B,r); n+=1
        if z: D+=[(h,facts_(T).astype(np.float16),T.off.copy(),ylen(T)[0],extra(T,c,u,h)) for h,T,c,u in z]
        if L.nvals()>mark+3000000: L.trimv(mark); [Sp._c.pop(k) for k in [k for k,v in Sp._c.items() if v>=mark]]
    return D,n
import jax,jax.numpy as jnp,optax
A1,A2,A3=48,32,32
def fresh(k):
    k=jax.random.split(jax.random.PRNGKey(k),8); g=jax.random.normal; W=dict(A=g(k[0],(NQ,A1))*.15,a=g(k[1],(A1,))*.5,B=g(k[2],(A1,A2))*.2,b=jnp.zeros(A2)); 
    for i,h in enumerate("hs"): W["C"+h]=g(k[3+i],(3*A2+6,A3))*.15; W["c"+h]=jnp.zeros(A3); W["D"+h]=jnp.zeros((A3,1))
    return W
def fit(kind,D,seconds,seed=0,valid=None,log=print):
    """listwise: the right one among those that were possible. Every kind gets the same seconds"""
    W=fresh(seed); 
    if kind!="network":
        n_=3*NQ+6 if kind=="linear" else 3*A2+6
        for h in "hs": W["D"+h]=jnp.zeros((n_,1))
    m=25; F0=[]
    def pack(z):
        h,F,o,lu,e=z; n=len(o)-1; X=np.zeros((m,WW,NQ),np.float32); K=np.zeros((m,WW,3),np.float32); E=np.zeros((m,6),np.float32); V=np.zeros(m,np.float32); V[:n]=1; E[:n]=e
        for i in range(n): a,b=o[i],o[i+1]; X[i,:b-a]=F[a:b]; l=lu[a:b]; K[i,:b-a,0]=1; K[i,:b-a,1]=l<=2; K[i,:b-a,2]=l>=4
        return X,K,E,V,float(h)
    def value(W,X,K,E,h):
        n=jnp.maximum(K[...,0].sum(1),1)[:,None]
        if kind=="linear": z=jnp.concatenate([jnp.einsum("mpf,mp->mf",X,K[...,j])/n for j in range(3)]+[E],1); return h*(z@W["Dh"])[:,0]+(1-h)*(z@W["Ds"])[:,0]
        P_=W if kind=="network" else jax.lax.stop_gradient(W); q=jnp.tanh(X@P_["A"]+P_["a"]); q=jnp.tanh(q@P_["B"]+P_["b"]); k=K[...,0:1]; z=jnp.concatenate([(q*k).sum(1)/n,jnp.where(k>0,q,-9).max(1),jnp.where(k>0,q,9).min(1),E],1)
        f=lambda c:((jnp.tanh(z@W["C"+c]+W["c"+c]) if kind=="network" else z)@W["D"+c])[:,0]; return h*f("h")+(1-h)*f("s")
    def one(W,X,K,E,V,h): v=jnp.where(V>0,value(W,X,K,E,h),-1e9); return jax.nn.logsumexp(v)-v[0],(v[1:]>=v[0]).sum()
    loss=lambda W,b:jax.vmap(one,(None,0,0,0,0,0))(W,*b)[0].mean()+1e-5*sum((v**2).sum() for v in W.values()); op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(3e-3)); S=op.init(W)
    @jax.jit
    def step(W,S,b,lr): l,g=jax.value_and_grad(loss)(W,b); u,S=op.update(g,S,W); return optax.apply_updates(W,jax.tree.map(lambda q:q*lr,u)),S,l
    ev=jax.jit(lambda W,b:jax.vmap(one,(None,0,0,0,0,0))(W,*b)); r=random.Random(seed); t=time.process_time(); k=0; el=0.
    while el<seconds: b=[pack(D[r.randrange(len(D))]) for _ in range(16)]; W,S,l=step(W,S,tuple(np.stack([np.asarray(z[i],np.float32) for z in b]) for i in range(5)),max(.03,1-el/seconds)); k+=1; el=time.process_time()-t
    if valid:
        q=[ev(W,tuple(np.stack([np.asarray(z[i],np.float32) for z in [pack(v) for v in valid[a:a+16]]]) for i in range(5))) for a in range(0,len(valid)-15,16)]; rk=np.concatenate([np.asarray(b) for _,b in q]); ho=np.array([v[0] for v in valid[:len(rk)]]); log(kind,"steps",k,"held-out lessons: first of 25, hole",round(float((rk[ho]==0).mean()),3),"state",round(float((rk[~ho]==0).mean()),3),"| loss",round(float(np.concatenate([np.asarray(a) for a,_ in q]).mean()),3),flush=True)
    return {a:np.asarray(v,np.float32) for a,v in W.items()}
if __name__=="__main__":
    import pickle; sec=float(sys.argv[1]); D,n=lessons(sec,"lessons 1"); V,_=lessons(min(8,sec/4),"lessons held out"); print("tried",n,"lessons",len(D),"held out",len(V),"holes",sum(z[0] for z in D),flush=True)
    cheap=[np.argsort(z[4][:,0],kind="stable")[0]==0 for z in V]; print("shortest first: first of 25, hole",round(float(np.mean([c for c,z in zip(cheap,V) if z[0]])),3),"state",round(float(np.mean([c for c,z in zip(cheap,V) if not z[0]])),3))
    fs=float(sys.argv[2]); pickle.dump({k:fit(k,D,fs,0,V) for k in("linear","network","untaught network")},open(sys.argv[3],"wb"))
