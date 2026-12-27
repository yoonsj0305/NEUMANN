"""the pure network: reads the observations and writes the whole law; nothing is inverted, looked up or kept. pure.py train <out> <steps> | pure.py run <problems> <out> <seconds>"""
import sys,ctypes,time,threading,queue,pickle,numpy as np,jax,jax.numpy as jnp,optax
import model; from model import *; model.NT=NT=16
lib=ctypes.CDLL("./libgen5.so"); p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def logp16(P,h,T):
    s=start(P,h); prev=jnp.full(T.shape[:1],16); tot=0.
    for i in range(15): s=cell(P,s,P["emb"][prev]); l=jax.nn.log_softmax(logits(P,s,h)); t=T[:,i]; tot=tot+jnp.where(t>=0,jnp.take_along_axis(l,jnp.maximum(t,0)[:,None],1)[:,0],0.); prev=jnp.maximum(t,0)
    return tot
if sys.argv[1]=="train":
    P=params(3,"net"); P["trunk"]=read_net("weights/N.bin"); N=int(sys.argv[3])
    def batch(s,n): F=np.zeros((n,13,NF),np.float32);M=np.zeros((n,13),np.float32);T=np.zeros((n,16),np.int32); lib.whole(ctypes.c_uint64(s),n,p(F),p(M),p(T)); return F,M,T
    L=lambda P,F,M,T:-logp16(P,trunk(P,F,M,"net"),T).mean(); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.warmup_cosine_decay_schedule(0,2e-3,300,N,4e-5))); S=opt.init(P); up=jax.jit(lambda P,S,*b:(lambda l,g:(lambda u,S:(optax.apply_updates(P,u),S,l))(*opt.update(g,S,P)))(*jax.value_and_grad(L)(P,*b))); q=queue.Queue(6)
    threading.Thread(target=lambda:[q.put(batch(10**6+s,512)) for s in range(N)],daemon=True).start(); V=batch(5,4096); ev=jax.jit(L)
    for s in range(1,N+1):
        P,S,l=up(P,S,*q.get())
        if s%(N//6)==0: print(s,"nats per law %.3f"%float(ev(P,*V)),"cpu %.0f"%time.process_time(),flush=True)
    pickle.dump(jax.tree.map(np.asarray,P),open(sys.argv[2],"wb"))
else:
    P=jax.tree.map(jnp.asarray,pickle.load(open("P.pkl","rb"))); B=1024
    @jax.jit
    def draw(F,M,key):
        h=jnp.repeat(trunk(P,F[None],M[None],"net"),B,0); st=start(P,h); prev=jnp.full(B,16); need=jnp.ones(B,int); out=[]
        for i in range(15): st=cell(P,st,P["emb"][prev]); key,k=jax.random.split(key); t=jnp.where(need>0,jax.random.categorical(k,logits(P,st,h)),-1); need=need+jnp.where(t<0,0,jnp.where(t<5,0,jnp.where(t<12,1,-1))); out.append(t); prev=jnp.maximum(t,0)
        out.append(jnp.full(B,-1)); return jnp.stack(out,1)
    F=np.zeros((13,NF),np.float32);M=np.ones(13,np.float32); draw(F,M,jax.random.PRNGKey(0)).block_until_ready(); T=float(sys.argv[4]); f=open(sys.argv[3],"w"); b=ctypes.create_string_buffer(300)
    for i,l in enumerate(open(sys.argv[2]).read().split("\n")[1:]):
        if not l: continue
        a=l.split(); v=np.array(a[6:22],float); t0=time.process_time(); r=0; ans="-"; la=0; n=0; key=jax.random.PRNGKey(i)
        FM=[(F.copy(),M.copy()) for _ in (0,1)]; ok=[lib.look(p(v),int(a[2]),k,p(FM[k][0]),p(FM[k][1])) for k in (0,1)]
        while time.process_time()-t0<T:
            la=r%4==3 and ok[1] and 1 or 0; key,k=jax.random.split(key); X=np.asarray(draw(*FM[la],k),np.int32); X=np.ascontiguousarray(X); n+=B; r+=1
            if lib.check_(p(v),int(a[2]),la,B,p(X),b)>=0: ans=b.value.decode(); break
        f.write(f"{a[0]} {a[1]} 0 {time.process_time()-t0:.6f} 0 {n} 0 {la} {ans}\n")
