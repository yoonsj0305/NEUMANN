"""Which step comes off next. N: a small reader of the whole table. L: one linear layer on the average and largest facts. Same facts, same lessons, same number of updates.
python3 steps.py <seeds> <updates> <out folder>"""
from lessons import *
import time,pickle
def init(seed):
    r=np.random.default_rng(seed); w=lambda i,o,s=1.:[r.normal(0,s*(2/i)**.5,(i,o)).astype(np.float32),np.zeros(o,np.float32)]; return dict(a=w(NF,64),b=w(64,64),c=w(132,96),d=w(96,64),e=w(64,NS,.3))
def linear(): return dict(e=[np.zeros((2*NF+4,NS),np.float32),np.zeros(NS,np.float32)])
def forward(P_,F,Q,R,g,n):
    """plain arrays, for the loop"""
    st=np.searchsorted(R,np.arange(n)); m=lambda x:np.add.reduceat(x*Q[:,None],st,0)/np.maximum(np.add.reduceat(Q,st),1e-6)[:,None]; relu=lambda x:np.maximum(x,0,out=x); li=lambda k,x:x@P_[k][0]+P_[k][1]
    if "a" not in P_: return li("e",np.concatenate([m(F),np.maximum.reduceat(F,st,0),g],1))
    h=relu(li("b",relu(li("a",F)))); return li("e",relu(li("d",relu(li("c",np.concatenate([m(h),np.maximum.reduceat(h,st,0),g],1))))))
def trainer(lr,steps,NE=128*150,B=128):
    import jax,jax.numpy as jnp,optax; li=lambda p,x:x@p[0]+p[1]; rl=jax.nn.relu
    def f(p,F,Q,R,g):
        S=lambda x:jax.ops.segment_sum(x,R,B); m=lambda x:S(x*Q[:,None])/jnp.maximum(S(Q),1e-6)[:,None]; M=lambda x:jnp.maximum(jax.ops.segment_max(jnp.where(Q[:,None]>0,x,0),R,B),0)
        if "a" not in p: return li(p["e"],jnp.concatenate([m(F),M(F),g],1))
        h=rl(li(p["b"],rl(li(p["a"],F)))); return li(p["e"],rl(li(p["d"],rl(li(p["c"],jnp.concatenate([m(h),M(h),g],1))))))
    def loss(p,F,Q,R,g,T): z=jax.nn.log_softmax(f(p,F,Q,R,g)); l=-jax.nn.logsumexp(jnp.where(T>0,z,-1e9),1); return l.mean(),(jnp.take_along_axis(T,z.argmax(1)[:,None],1).mean())
    op=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.warmup_cosine_decay_schedule(0,lr,max(1,min(200,steps//10)),steps,lr*.05)))
    @jax.jit
    def up(p,s,*b): (l,a),g=jax.value_and_grad(loss,has_aux=True)(p,*b); u,s=op.update(g,s,p); return optax.apply_updates(p,u),s,l,a
    def pad(b):
        F,Q,R,g,T=b; k=min(len(F),NE); q=np.zeros((NE,NF),np.float32); q[:k]=F[:k]; w=np.zeros(NE,np.float32); w[:k]=Q[:k]; i=np.full(NE,B-1,np.int32); i[:k]=R[:k]; return q,w,i,g,T
    return op,up,pad
if __name__=="__main__":
    seeds,N,out=[int(x) for x in sys.argv[1].split(",")],int(sys.argv[2]),sys.argv[3]; os.makedirs(out,exist_ok=True); M={f"N{s}":init(s) for s in seeds}; M["L"]=linear(); tr={k:trainer(1.5e-3 if k!="L" else 1e-2,N) for k in M}; S={k:tr[k][0].init(M[k]) for k in M}; cpu=dict.fromkeys(M,0.); mk=0.; av={k:[] for k in M}; r=random.Random("steps"); T=time.process_time
    for i in range(N):
        t=T(); b=tr["L"][2](lesson(r,128)); mk+=T()-t
        for k in M: t=T(); M[k],S[k],l,a=tr[k][1](M[k],S[k],*b); av[k].append((float(l),float(a))); cpu[k]+=T()-t
        if (i+1)%500==0: print(i+1,{k:np.round(np.mean(v[-300:],0),3).tolist() for k,v in av.items()},"CPU lessons",round(mk),{k:round(v) for k,v in cpu.items()},flush=True)
    r=random.Random("steps check"); F,Q,R,g,Y=lesson(r,2000)
    for k in M:
        p={a:[np.asarray(x) for x in v] for a,v in M[k].items()}; z=forward(p,F,Q,R,g,2000); o=np.argsort(-z,1); hit=np.take_along_axis(Y,o,1); print(k,"own check: true step first",round(float(hit[:,0].mean()),3),"in three",round(float((hit[:,:3].max(1)).mean()),3)); pickle.dump(dict(P=p,cpu=cpu[k],lessons=mk,updates=N),open(f"{out}/steps_{k}.pkl","wb"))
