"""Can a small network turn a table (128 short lists and their values) into a function that works at every length?
The network is one rule applied over and over: where does the reading head go next, given what it stands on? It is never told an operation of the language.
  every element gets a state from a forward and a backward cell; the head moves from (place, mode) to (place, mode) or stops; the element under the head is written, through a learned map of symbols
  learning: exact sum over all head paths that write the value (the path itself is never given)
L: the same machine, but with no learned state: moves scored by one linear layer on exact facts of the two elements.
Second version of the probe: bounded distance (nearer is better, never by more than a fixed amount), noise on the state, no hint about the symbol map, chosen by longer examples.
python3 cell2.py ops|laws <kind N|L> <steps> <out.json>"""
import os,sys,time,json,random
os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1"); H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../..",H+"/../../arch/discovery"]
import numpy as np,jax,jax.numpy as jnp,optax,loop2 as G
G.set_domain("list"); D,M,NM=10,24,2
def init(seed,kind):
    r=np.random.default_rng(seed); w=lambda i,o,s=1.:[jnp.array(r.normal(0,s*(1/i)**.5,(i,o)),jnp.float32),jnp.zeros(o)]
    if kind=="L": return dict(m=w(16+12+10,NM*NM,.1),map=jnp.array(r.normal(0,.3,(4,4)),jnp.float32),far=jnp.zeros((3,)))
    return dict(f=w(D+4,D),b=w(D+4,D),e=w(2*D+4,D),ends=jnp.array(r.normal(0,1,(2,D)),jnp.float32),p=w(2*D+10,M),m=w(M,NM*NM,.3),map=jnp.array(r.normal(0,.3,(4,4)),jnp.float32),far=jnp.zeros((3,)))
li=lambda p,x:x@p[0]+p[1]
def moves(P,x,n,N,kind,key=None):
    """x: [N] symbols, n: length. log scores of moving from (i,mode) to (j,mode'): places 0 = start, 1..N = elements, N+1 = stop"""
    o=jax.nn.one_hot(x,4)*(jnp.arange(N)<n)[:,None]; idx=jnp.arange(N+2); pos=jnp.where(idx==N+1,n+1,idx); d=pos[None]-pos[:,None]; rel=jnp.stack([d==0,d==1,d==-1,d==2,d==-2,d>0,d<0],-1).astype(jnp.float32); sp=jnp.stack([jnp.broadcast_to((idx==0)[:,None],d.shape),jnp.broadcast_to((idx==N+1)[None],d.shape),jnp.ones(d.shape)],-1).astype(jnp.float32); R=jnp.concatenate([rel,sp],-1)
    if kind=="L":
        O=jnp.concatenate([jnp.zeros((1,4)),o,jnp.zeros((1,4))]); fi=(pos==1)&(idx<=N); la=(pos==n)&(idx>0)&(idx<=N); a=jnp.concatenate([O,fi[:,None],la[:,None]],1).astype(jnp.float32); A=jnp.broadcast_to(a[:,None],d.shape+(6,)); B=jnp.broadcast_to(a[None],d.shape+(6,)); s=li(P["m"],jnp.concatenate([(O[:,None,:,None]*O[None,:,None,:]).reshape(d.shape+(16,)),A,B,R],-1))
    else:
        live=(jnp.arange(N)<n)
        def st(k):
            def f(h,z): v,l,e=z; g=jnp.tanh(2*li(P[k],jnp.concatenate([h,v]))+e); h=jnp.where(l,g,h); return h,h          # noise while learning pushes the state towards separate values
            return f
        E=jnp.zeros((2,N,D)) if key is None else .5*jax.random.normal(key,(2,N,D)); _,hf=jax.lax.scan(st("f"),jnp.zeros(D),(o,live,E[0])); _,hb=jax.lax.scan(st("b"),jnp.zeros(D),(o,live,E[1]),reverse=True); e=jnp.tanh(li(P["e"],jnp.concatenate([hf,hb,o],1))); a=jnp.concatenate([P["ends"][:1],e,P["ends"][1:]]); A=jnp.broadcast_to(a[:,None],d.shape+(D,)); B=jnp.broadcast_to(a[None],d.shape+(D,)); s=li(P["m"],jnp.tanh(li(P["p"],jnp.concatenate([A,B,R],-1))))
    q=jnp.abs(d)/(1.+jnp.abs(d)); s=s-(4*jax.nn.softplus(P["far"])[jnp.sign(d)+1]*q)[...,None]; ok=((idx>0)&((idx<=n)|(idx==N+1)))[None,:,None]; s=jnp.where(ok,s,-1e9).reshape(N+2,N+2,NM,NM).transpose(0,2,1,3).reshape((N+2)*NM,(N+2)*NM); return jax.nn.log_softmax(s,1)
def like(P,x,n,y,m,N,T,kind,key=None):
    """log probability that some head path writes y (length m) and stops"""
    A=moves(P,x,n,N,kind,key); em=jax.nn.log_softmax(P["map"],1); e=jnp.concatenate([jnp.full((1,4),-1e9),em[x],jnp.full((1,4),-1e9)]); e=jnp.repeat(e,NM,0); a0=jnp.full((N+2)*NM,-1e9).at[0].set(0.); stop=jnp.arange((N+2)*NM)>=(N+1)*NM
    def f(a,t):
        b=jax.nn.logsumexp(a[:,None]+A,0); w=b+e[:,y[t]]; return jnp.where(t<m,w,a),None
    a,_=jax.lax.scan(f,a0,jnp.arange(T)); return jax.nn.logsumexp(jnp.where(stop,jax.nn.logsumexp(a[:,None]+A,0),-1e9))
def run_hard(P,xs,kind,cap):
    """the machine read hard: always the likeliest move"""
    out=[]; N=max(map(len,xs)); f=run_hard.c.setdefault((N,kind),jax.jit(jax.vmap(lambda P,x,n:moves(P,x,n,N,kind).argmax(1),(None,0,0)))); X=np.zeros((len(xs),N),int); n=np.array([len(x) for x in xs])
    for i,x in enumerate(xs): X[i,:len(x)]=x
    A=np.asarray(f(P,X,n)); em=np.asarray(P["map"]).argmax(1)
    for i,x in enumerate(xs):
        s=0; o=[]
        while len(o)<=cap:
            s=A[i,s]
            if s>=(N+1)*NM: break
            o.append(int(em[X[i,s//NM-1]]))
        out.append(tuple(o))
    return out
run_hard.c={}
def fit(table,kind,steps,seed,N=5):
    xs=[x for x in table if len(table[x])<=12]; T=max(len(table[x]) for x in xs); X=np.zeros((len(xs),N),int); Y=np.zeros((len(xs),max(T,1)),int); n=np.array([len(x) for x in xs]); m=np.array([len(table[x]) for x in xs])
    for i,x in enumerate(xs): X[i,:len(x)]=x; Y[i,:m[i]]=table[x]
    P=init(seed,kind); op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.cosine_decay_schedule(.02,steps,.05))); S=op.init(P); L=lambda P,k:-jax.vmap(lambda x,n,y,m,k:like(P,x,n,y,m,N,max(T,1),kind,k))(X,n,Y,m,jax.random.split(k,len(xs))).mean()
    @jax.jit
    def go(P,S):
        def f(c,k): P,S=c; l,g=jax.value_and_grad(L)(P,k); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        return jax.lax.scan(f,(P,S),jax.random.split(jax.random.PRNGKey(seed),steps))
    (P,S),l=go(P,S); return P,float(l[-1])
def places():
    f=[()]; d=[()]
    for _ in range(3): f=[t+(c,) for t in f for c in range(4)]; d+=f
    r=random.Random("form"); return d+[t for t in dict.fromkeys(tuple(r.randrange(4) for _ in range(r.randint(4,5))) for _ in range(99))][:43]
if __name__=="__main__":
    what,kind,steps,out=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]; Z=places(); r=random.Random("form test"); LONG={a:[tuple(r.randrange(4) for _ in range(r.randint(*a))) for _ in range(100)] for a in((8,14),(20,30),(100,100))}; CHECK=[tuple(r.randrange(4) for _ in range(r.randint(8,19))) for _ in range(40)]; F={}
    if what=="ops": F={o:(lambda x,o=o:G.UNARY[o](x)) for o in G.UNARY}
    else:
        from window import worlds
        for nm,w,C,hid,seed,hs,*_ in list(worlds()):
            if nm=="LOOP-2 list": F.update({f"w{w}h{h}":(lambda x,h=h,hid=hid:G.run(("I",h,"x"),x,hid)) for h in hs})
        G.set_domain("list")
    res={}; t0=time.process_time()
    for k,f in F.items():
        T={x:f(x) for x in Z}; best=None
        for seed in range(3):
            t=time.process_time(); P,l=fit(T,kind,steps,seed); fitd=np.mean([a==T[x] for a,x in zip(run_hard(P,Z,kind,40),Z)]); lg={str(a):float(np.mean([p==f(x) for p,x in zip(run_hard(P,X,kind,4*len(X[0])+40),X)])) for a,X in LONG.items()}; z=dict(seed=seed,check=float(np.mean([p==f(x) for p,x in zip(run_hard(P,CHECK,kind,120),CHECK)])),loss=round(l,4),table=float(fitd),long=lg,cpu=round(time.process_time()-t,1))
            if best is None or (z["check"],z["table"])>(best["check"],best["table"]): best=z                             # chosen by 40 longer lists, as the loop does with the parents' own examples; the lengths in `long` are never used to choose
            if z["check"]==1 or what=="laws": break
        res[k]=best; print(kind,k,best,flush=True)
    ok=[k for k,z in res.items() if min(z["long"].values())==1]; print(kind,what,"exact at every length tried:",len(ok),"of",len(res),ok,"CPU",round(time.process_time()-t0)); json.dump(res,open(out,"w"))
