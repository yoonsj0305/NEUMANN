# one substrate, two outputs: the next step and a written decomposition (a body with holes). usage: trainj.py out steps init|- kind seed
import sys,ctypes,time,threading,queue,pickle,numpy as np,jax,jax.numpy as jnp,optax
from model import *
if __name__=="__main__":
    out,steps,init,kind,seed=sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5]); B=512; lib=ctypes.CDLL("./libgen3.so"); p=lambda a:a.ctypes.data_as(ctypes.c_void_p)
    def batch(s,n):
        F=np.zeros((n,13,NF),np.float32);M=np.zeros((n,13),np.float32);L=np.zeros((n,24),np.int32);I=np.zeros((n,2),np.int32);H=np.zeros((n,6),np.int32);T=np.zeros((n,8),np.int32); lib.gen(ctypes.c_uint64(s),n,p(F),p(M),p(L),p(I),0,p(H),p(T)); return F,M,L,T
    P=params(seed,kind); 
    if init!="-": P["trunk"]=read_net(init)
    def loss(P,F,M,L,T):
        h=trunk(P,F,M,kind); z=jax.nn.log_softmax(h@P["trunk"][3][0]+P["trunk"][3][1]) if kind=="net" else 0; a=-jax.nn.logsumexp(jnp.where(L>=0,jnp.take_along_axis(z,jnp.maximum(L,0),1),-1e9),1).mean() if kind=="net" else 0.
        return a+logp(P,h,T,kind).mean()*-1,(a,-logp(P,h,T,kind).mean())
    sch=optax.warmup_cosine_decay_schedule(0,1.5e-3,300,steps,3e-5); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(sch)); S=opt.init(P)
    @jax.jit
    def upd(P,S,*b): (l,x),g=jax.value_and_grad(loss,has_aux=True)(P,*b); u,S=opt.update(g,S,P); return optax.apply_updates(P,u),S,x
    ev=jax.jit(lambda P,*b:loss(P,*b)[1]); V=batch(10**9+9,4096); q=queue.Queue(8)
    def feed():
        for s in range(steps): q.put(batch(seed*10**7+5*10**6+s,B))
    threading.Thread(target=feed,daemon=True).start(); t0=time.time()
    for s in range(1,steps+1):
        P,S,x=upd(P,S,*q.get())
        if s%max(1,steps//8)==0: print(s,"val step/pattern nats %.3f %.3f"%tuple(map(float,ev(P,*V))),"wall %.0f cpu %.0f"%(time.time()-t0,time.process_time()),flush=True)
    pickle.dump(jax.tree.map(np.asarray,P),open(out+".pkl","wb")); kind=="net" and write_net(P["trunk"],out+".bin")
