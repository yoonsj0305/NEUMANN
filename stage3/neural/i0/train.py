"""python3 train.py <worlds folder> <n train> <kind N|U|L> <seed> <out.npz> <epochs>.  Same worlds, same marks, same samples, same number of steps for all kinds.
N the reader. U the same reader with random, frozen reading (only the head learns). L logistic on the average and largest pair facts, the exact world facts and their products"""
from net import *
import pickle
D_,ntr,kind,seed,out,EP=sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4]),sys.argv[5],int(sys.argv[6]); NE,NU=120000,24576; F=[f"{D_}/train{i}.npz" for i in range(ntr)]; F=[f for f in F if os.path.exists(f)]; VAL=sorted(glob.glob(f"{D_}/val*.npz")); r=np.random.default_rng(100+seed); t0=time.process_time()
PR=[(i,j) for i in range(NG) for j in range(i,NG)]; IA=np.array([a for a,_ in PR]); IB=np.array([b for _,b in PR]); NL=2*NF+NG+len(PR)
def flat(pf,row,ent,w,g,n): e=pf[ent]*w[:,None]; c=jnp.maximum(jax.ops.segment_sum(w,row,n),1)[:,None]; return jnp.concatenate([jax.ops.segment_sum(e,row,n)/c,jnp.maximum(jax.ops.segment_max(e,row,n),0),g,g[:,IA]*g[:,IB]],1)
flat_=jax.jit(flat,static_argnums=5)
LAM=jnp.array([1e-5,1e-3,1e-2])
if kind=="L":
    s=[batch(ready(f),r,NE,NU) for f in F[:40]]; Q=np.concatenate([np.asarray(flat_(b["pf"],b["row"],b["ent"],b["w"],b["glob"],NQ))[:NK][b["use"]>0] for b in s if b]); mu,sd=Q.mean(0),Q.std(0)+1e-3; P=dict(w=jnp.zeros((NL,3)),b=jnp.zeros(3)); lr=3e-3
    def L_(P,b): x=(flat(b["pf"],b["row"],b["ent"],b["w"],b["glob"],NQ)[:NK]-mu)/sd; s=x@P["w"]+P["b"]; y=b["y"][:,None]; return (((4*y*jax.nn.softplus(-s)+(1-y)*jax.nn.softplus(s))*b["use"][:,None]).sum(0)/b["use"].sum()+LAM*(P["w"]**2).sum(0)).sum(),()
else:
    P=init(seed); lr=1e-3; L_=loss
steps=max(EP*len(F),20); opt=optax.chain(optax.clip_by_global_norm(1.),optax.adam(optax.warmup_cosine_decay_schedule(0,lr,min(200,steps//10),steps,lr*.02))); S=opt.init(P); FRZ=("a","b","c","d") if kind=="U" else ()
@jax.jit
def upd(P,S,b):
    (l,a),g=jax.value_and_grad(L_,has_aux=True)(P,b); g={k:jax.tree.map(jnp.zeros_like,v) if k in FRZ else v for k,v in g.items()} if FRZ else g; u,S=opt.update(g,S,P); return optax.apply_updates(P,u),S,l,a
def scores(P,d,rr,draws=2):
    """one score for every table of a world"""
    n=len(d["own"]); e=len(d["row"]); w=np.ones(e,np.float32); row=d["row"].astype(np.int32); ent=d["ent"].astype(np.int32); pf=d["pf"].astype(np.float32)
    if kind=="L": x=np.asarray(flat(pf,row,ent,w,jnp.asarray(d["glob"]),n)); return ((x-mu)/sd)@np.asarray(P["w"])+np.asarray(P["b"])
    z=read(P,pf,row,ent,w,d["glob"],n); o=d["own"].astype(int); t=0
    for _ in range(draws):
        ix=np.zeros((NP,KEEP),int); mk=np.zeros((NP,KEEP),bool)
        for p in range(o.max()+1): q=rr.permutation(np.nonzero(o==p)[0])[:KEEP]; ix[p,:len(q)]=q; mk[p,:len(q)]=True
        t=t+np.asarray(score(P,z,jnp.asarray(d["glob"]),o,z[ix],mk))
    return (t/draws)[:,None]
def check(P):
    rr=np.random.default_rng(5); hit=0; tot=0
    for f in VAL:
        d=load(f); s=scores(P,d,rr,1); y=d["y"]; tot+=len(set(y.tolist())-{0}); hit=hit+np.array([len({int(y[k]) for k in ten(s[:,c],d["own"],y)}-{0}) for c in range(s.shape[1])])
    return hit,tot
if __name__=="__main__":
    k=0; av=[]; used=0
    for e in range(EP):
        for i in r.permutation(len(F)):
            b=batch(ready(F[i],r),r,NE,NU)
            if b is None: continue
            P,S,l,a=upd(P,S,b); used+=1; av.append(float(l))
            if used%1000==0: print(kind,seed,"step",used,"loss %.3f"%np.mean(av[-500:]),"CPU",round(time.process_time()-t0),flush=True)
    h,tot=check(P); c=int(np.argmax(h)); print(kind,seed,"steps",used,"| own check worlds: hidden laws found in ten a world",h.tolist(),"of",tot,"| CPU",round(time.process_time()-t0),flush=True)
    if kind=="L": P=dict(w=P["w"][:,c:c+1],b=P["b"][c:c+1])
    pickle.dump(dict(kind=kind,seed=seed,P=jax.tree.map(np.asarray,P),mu=mu if kind=="L" else None,sd=sd if kind=="L" else None,check=[int(h[c]),tot],cpu=time.process_time()-t0),open(out,"wb"))
