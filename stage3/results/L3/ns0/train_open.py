# trains the substrate on its own experience stream. usage: train.py out steps batch lr H1 H2 H3 kind seed [snapshots...]
import sys,ctypes,time,threading,queue,numpy as np,jax,jax.numpy as jnp,optax
out,steps,B,lr,H1,H2,H3,kind,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),*map(int,sys.argv[5:8]),sys.argv[8],int(sys.argv[9]); snaps=set(map(int,sys.argv[10:]))
NF,NA=104,677; lib=ctypes.CDLL("./libgen2.so"); p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def batch(s,n):
    F=np.zeros((n,13,NF),np.float32);M=np.zeros((n,13),np.float32);L=np.zeros((n,24),np.int32);I=np.zeros((n,2),np.int32);H=np.zeros((n,6),np.int32); lib.gen(ctypes.c_uint64(s),n,p(F),p(M),p(L),p(I),1,p(H)); return F,M,L,H
dims=[(NF,H1),(H1,H2),(2*H2,H3),(H3,NA)] if kind=="net" else [(2*NF,NA)]
r=np.random.default_rng(seed); P=[(jnp.array(r.normal(0,(2/i)**.5 if k<len(dims)-1 else 0.01,(i,o)),jnp.float32),jnp.zeros(o)) for k,(i,o) in enumerate(dims)]
P.append((jnp.array(r.normal(0,.05,(6,NA,H3)),jnp.float32),jnp.zeros(1)))
def f(P,F,M,Hh):
    m=M[...,None]; n=m.sum(1)
    if kind!="net": x=jnp.concatenate([(F*m).sum(1)/n,jnp.where(m>0,F,-1e9).max(1)],-1); return x@P[0][0]+P[0][1]
    h=jax.nn.relu(F@P[0][0]+P[0][1]); h=jax.nn.relu(h@P[1][0]+P[1][1]); h=jnp.concatenate([(h*m).sum(1)/n,jnp.where(m>0,h,-1e9).max(1)],-1); h=h@P[2][0]+P[2][1]; e=jnp.where((Hh>=0)[...,None],P[4][0][jnp.arange(6)[None,:],jnp.maximum(Hh,0)],0.).sum(1); h=jax.nn.relu(h+e); return h@P[3][0]+P[3][1]
def loss(P,F,M,L,Hh):
    z=jax.nn.log_softmax(f(P,F,M,Hh)); g=jnp.where(L>=0,jnp.take_along_axis(z,jnp.maximum(L,0),1),-1e9); return -jax.nn.logsumexp(g,1).mean()
sch=optax.warmup_cosine_decay_schedule(0,lr,min(500,steps//10),steps,lr*.02); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(sch)); S=opt.init(P)
@jax.jit
def upd(P,S,F,M,L,Hh): l,g=jax.value_and_grad(loss)(P,F,M,L,Hh); u,S=opt.update(g,S,P); return optax.apply_updates(P,u),S,l
@jax.jit
def acc(P,F,M,L,Hh):
    z=f(P,F,M,Hh); t=jax.lax.top_k(z,20)[1]; hit=((t[:,:,None]==L[:,None,:])&(L[:,None,:]>=0)).any(2); return loss(P,F,M,L,Hh),hit[:,0].mean(),hit[:,:5].any(1).mean(),hit.any(1).mean()
def save(P,fn):
    with open(fn,"wb") as h: np.array([H1,H2,H3,int(kind!="net"),1],np.int32).tofile(h); [ (np.asarray(w,np.float32).tofile(h),np.asarray(b,np.float32).tofile(h)) for w,b in P]
V=batch(10**9+7,4096); q=queue.Queue(8)
def feed():
    for s in range(steps): q.put(batch(seed*10**7+s+1,B))
threading.Thread(target=feed,daemon=True).start(); t0=time.time(); a=[]
for s in range(1,steps+1):
    P,S,l=upd(P,S,*q.get()); a.append(l)
    if s in snaps: save(P,f"{out}.{s}")
    if s%max(1,steps//10)==0: print(s,"train %.3f"%float(np.mean([float(x) for x in a[-200:]])),"val loss/top1/top5/top20",*["%.3f"%float(x) for x in acc(P,*V)],"wall %.0f cpu %.0f"%(time.time()-t0,time.process_time()),flush=True)
save(P,out)
