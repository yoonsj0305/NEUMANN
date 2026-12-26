"""trains the judge: what will this concept save on problems not seen yet? usage: jtrain.py <out> <hidden, 0 = linear> <seed> <data files>"""
import sys,numpy as np,jax,jax.numpy as jnp,optax,time
out,h,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); FT=36; D=[np.fromfile(f,np.float32).reshape(-1,FT+3) for f in sys.argv[4:]]
for i,d in enumerate(D): d[:,0]+=1e5*i
D=np.concatenate(D); w=D[:,0]; X=D[:,1:FT+1]; past=D[:,FT+1]; y=np.clip(D[:,FT+2],-1.5,2); W=np.unique(w); r=np.random.default_rng(0); val=np.isin(w,r.choice(W,len(W)//8,False)); mu=X[~val].mean(0); sd=X[~val].std(0)+1e-3; Z=(X-mu)/sd
if h==0:
    A=np.c_[Z[~val],np.ones((~val).sum())]; c=np.linalg.solve(A.T@A+10*np.eye(FT+1),A.T@y[~val]); P=[(c[:-1,None],c[-1:])]; f=lambda P,x:(x@P[0][0]+P[0][1])[:,0]
else:
    r=np.random.default_rng(seed); P=[(jnp.array(r.normal(0,(2/i)**.5 if o>1 else .01,(i,o)),jnp.float32),jnp.zeros(o)) for i,o in ((FT,h),(h,h),(h,1))]
    def f(P,x):
        for k,(a,b) in enumerate(P): x=x@a+b; x=jax.nn.relu(x) if k<2 else x
        return x[:,0]
    T=int(sys.argv[0]!="") and 6000; opt=optax.adamw(optax.cosine_decay_schedule(2e-3,T,.02),weight_decay=1e-3); S=opt.init(P); Zt,yt=jnp.asarray(Z[~val]),jnp.asarray(y[~val])
    @jax.jit
    def up(P,S,k):
        i=jax.random.randint(k,(1024,),0,len(yt)); l,g=jax.value_and_grad(lambda P:optax.huber_loss(f(P,Zt[i]),yt[i],delta=.3).mean())(P); u,S=opt.update(g,S,P); return optax.apply_updates(P,u),S,l
    k=jax.random.PRNGKey(seed)
    for t in range(T): k,q=jax.random.split(k); P,S,l=up(P,S,q)
p=np.asarray(f(P,jnp.asarray(Z[val]))); yv=y[val]; wv=w[val]; pv=past[val]; st=np.r_[0,np.nonzero((np.diff(X[val][:,31])!=0)|(np.diff(wv)!=0))[0]+1,len(yv)]
pick=lambda s:np.mean([yv[a+np.argmax(s[a:b])] for a,b in zip(st,st[1:]) if b>a]); print(out,"rows",len(y),"held-out worlds: r2 %.3f corr %.3f | past corr %.3f | saving of the first choice per later problem: judge %.3f past %.3f best %.3f"%(1-((p-yv)**2).mean()/yv.var(),np.corrcoef(p,yv)[0,1],np.corrcoef(pv,yv)[0,1],pick(p),pick(pv),pick(yv)),"cpu %.0f"%time.process_time())
with open(out,"wb") as o: np.array([h,0],np.int32).tofile(o); mu.astype(np.float32).tofile(o); sd.astype(np.float32).tofile(o); [(np.asarray(a,np.float32).tofile(o),np.asarray(b,np.float32).tofile(o)) for a,b in P]
