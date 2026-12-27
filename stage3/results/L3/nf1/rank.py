"""the judge as a ranking: among everything visible at a moment, which relation made this world? usage: rank.py <out> <hidden|0> <seed> <data>"""
import sys,numpy as np,jax,jax.numpy as jnp,optax,time
out,h,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); FT=36; D=[np.fromfile(f,np.float32).reshape(-1,FT+3) for f in sys.argv[4:]]
for i,d in enumerate(D): d[:,0]+=1e5*i
D=np.concatenate(D); w=D[:,0]; X=D[:,1:FT+1]; lw=np.log(D[:,FT+1]); y=D[:,FT+2]; ok=X[:,1]>0; st=np.r_[0,np.nonzero((np.diff(X[:,31])!=0)|(np.diff(w)!=0))[0]+1,len(y)]; mu=X.mean(0); sd=X.std(0)+1e-3; M=64
S_=[(a,b) for a,b in zip(st,st[1:]) if y[a:b].any()]; n=len(S_); Z=np.zeros((n,M,FT),np.float32); Y=np.zeros((n,M),bool); K=np.full((n,M),-1e9,np.float32); pv=np.full((n,M),-1e9); wd=np.array([w[a] for a,_ in S_])
for i,(a,b) in enumerate(S_): b=min(b,a+M); Z[i,:b-a]=(X[a:b]-mu)/sd; Y[i,:b-a]=(y[a:b]>0)&ok[a:b]; K[i,:b-a]=np.where(ok[a:b],lw[a:b],-1e9); pv[i,:b-a]=np.where(ok[a:b],X[a:b,11],-1e9)
g=Y.any(1); Z,Y,K,pv,wd=Z[g],Y[g],K[g],pv[g],wd[g]; r=np.random.default_rng(0); W=np.unique(wd); val=np.isin(wd,r.choice(W,len(W)//8,False)); r=np.random.default_rng(seed)
dims=((FT,1),) if h==0 else ((FT,h),(h,h),(h,1)); P=[(jnp.array(r.normal(0,(2/i)**.5 if o>1 else .01,(i,o)),jnp.float32),jnp.zeros(o)) for i,o in dims]
def f(P,x):
    for k,(a,b) in enumerate(P): x=x@a+b; x=jax.nn.relu(x) if k<len(P)-1 else x
    return x[...,0]
def L(P,z,y,k): s=jax.nn.log_softmax(jnp.where(k<-1e8,-1e9,f(P,z)+k)); return -jax.nn.logsumexp(jnp.where(y,s,-1e9),1).mean()
T=4000; opt=optax.adamw(optax.cosine_decay_schedule(2e-3,T,.02),weight_decay=.02); O=opt.init(P); A=tuple(map(jnp.asarray,(Z[~val],Y[~val],K[~val]))); V=(Z[val],Y[val],K[val]); m=len(A[0])
@jax.jit
def up(P,O,k): i=jax.random.randint(k,(256,),0,m); l,g=jax.value_and_grad(L)(P,*(a[i] for a in A)); u,O=opt.update(g,O,P); return optax.apply_updates(P,u),O
k=jax.random.PRNGKey(seed); best=(9,None)
for t in range(1,T+1):
    k,q=jax.random.split(k); P,O=up(P,O,q)
    if t%250==0:
        v=float(L(P,*V)); best=min(best,(v,t,P),key=lambda b:b[0])
P=best[2]; s=np.where(V[2]<-1e8,-1e9,np.asarray(f(P,V[0]))); hit=lambda s:np.mean([V[1][i][np.argmax(s[i])] for i in range(len(s))]); t5=lambda s:np.mean([V[1][i][np.argsort(-s[i])[:5]].any() for i in range(len(s))]); print(out,"moments",m,"held-out",len(s),"loss %.3f at step %d"%best[:2],"| first choice true: judge %.3f, past saving %.3f | in first five %.3f %.3f"%(hit(s),hit(pv[val]),t5(s),t5(pv[val])),"cpu %.0f"%time.process_time())
with open(out,"wb") as o: np.array([h,0],np.int32).tofile(o); mu.astype(np.float32).tofile(o); sd.astype(np.float32).tofile(o); [(np.asarray(a,np.float32).tofile(o),np.asarray(b,np.float32).tofile(o)) for a,b in P]
