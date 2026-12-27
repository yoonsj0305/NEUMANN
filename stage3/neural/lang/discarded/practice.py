"""Learning to form. Before it meets any world the learner forms many operations it can check itself: chains of the nine operations that are never hidden, and random rules of its own machine. What stays is one starting point from which the next forming is short. rev, sort, dedup and inc are never practised by name; a random rule may happen to equal one, and such rules are thrown out.
python3 practice.py <N|L> <rounds> <inner steps> <out>"""
import sys,time,pickle,random; from learn import *
SAFE=[o for o in UN if o not in("rev","sort","dedup","inc")]; Z=[val(int(k)) for k in PL_]; HID={tuple(G.UNARY[o](x) for x in Z) for o in("rev","sort","dedup","inc")}
def own(r):
    """a random rule of the machine"""
    g=np.random.default_rng(r.randrange(1<<30)); I,J=np.divmod(np.arange(256),16); xi,xj=I>>2,J>>2; side=[r.randrange(2) for _ in range(2)]; rel=[]
    for _ in range(2): k=r.random(); rel.append(np.ones(256,bool) if k<.3 else (g.random((4,4))<.35)[xi,xj] if k<.6 else g.integers(0,4,4)[xi]==xj)
    x=ST>>2&3; b=[(ST>>4&1)==1,(ST>>5&1)==1]; pf=[(ST>>1&1)==1,(ST&1)==1]; k=r.random(); cnt=np.ones(4096,int)
    if k<.75: q=r.choice([b[0],b[0],b[0]|b[1],b[0]&b[1],pf[r.randrange(2)],np.isin(x,r.sample(range(4),r.randint(1,2)))]); cnt=(q==(r.random()<.5))*r.choice([1,1,1,2])
    P1,P2=np.divmod(PAIR,256); k=r.random(); key=g.permutation(4) if r.random()<.6 else g.integers(0,3,4); a,c=key[P1>>2&3],key[P2>>2&3]; od=np.ones(65536,bool) if k<.4 else np.zeros(65536,bool) if k<.55 else (a<c)|((a==c)&(r.random()<.6)) if k<.85 else None; cls=ST&15
    if od is None: cls=(ST&15)|((ST>>4&1)*16); od=(P1>>4&1)>=(P2>>4&1) if r.random()<.5 else (P1>>4&1)>(P2>>4&1)
    return Rule(2,0,side,np.array(rel),0,cnt,cls,od,np.arange(4) if r.random()<.6 else g.permutation(4) if r.random()<.6 else g.integers(0,4,4))
def task(r):
    while True:
        if r.random()<.4:
            p="x"
            for _ in range(r.randint(1,3)): p=(r.choice(SAFE),p)
            y=[G.run(p,x,[]) for x in Z]
        else: f=own(r); y=[f(x) for x in Z]
        if None in y or tuple(y) in HID or len(set(y))<12 or y==Z: continue
        return [(x,v) for x,v in zip(Z,y) if len(v)<=10 and r.random()<.9]
def inner(kind,steps):
    one=one_n if kind=="N" else one_l; lr=.02 if kind=="N" else .1
    def fit(P,X,n,Y,m,w,M):
        op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.cosine_decay_schedule(lr,steps,.15))); P=P|dict(m=P["m"]+2.5*M); S=op.init(P)
        def loss(P,sg): return (jax.vmap(lambda x,n,y,m:nll(P,x,n,y,m,sg,one))(X,n,Y,m)*w).sum()/w.sum()+(2e-4 if kind=="N" else 5e-4)*sum(jnp.abs(v[0] if isinstance(v,tuple) else v).sum() for k,v in P.items() if k!="m")
        def f(c,i): P,S=c; l,g=jax.value_and_grad(loss)(P,1.+2.*i/steps); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        (P,S),l=jax.lax.scan(f,(P,S),jnp.arange(steps)); return P|dict(m=P["m"]-2.5*M),P,l[-1]
    return fit
if __name__=="__main__":
    kind,rounds,steps,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; r=random.Random("practice"); t0=time.process_time(); fit=inner(kind,steps); P=(init_n if kind=="N" else init_l)(jax.random.PRNGKey(7)); B=8
    @jax.jit
    def outer(P,D,e): Q,_,l=jax.vmap(lambda *d:fit(P,*d))(*D); return jax.tree.map(lambda p,q:p+e*(q.mean(0)-p),P,Q),l
    av=[]
    for k in range(rounds):
        D=[np.stack(z) for z in zip(*[pack(task(r)) for _ in range(B)])]; P,l=outer(P,D,.5*(1-k/rounds)+.03); av.append(float(np.median(l)))
        if (k+1)%50==0: print(kind,k+1,"middle loss after the short fit %.3f"%np.mean(av[-50:]),"CPU",round(time.process_time()-t0),flush=True)
    pickle.dump(dict(P=npr(P),steps=steps,cpu=time.process_time()-t0),open(out,"wb"))
