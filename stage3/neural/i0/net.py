"""The reader. A partly seen function (places and middle values) becomes one vector; the vectors of a whole world are read together.
z      = read(table)                                   what stays when the outside and the seen places change
near_j = the closest table of every other problem in the learned space                  which problems share something
score  = head(z, exact facts, near)                    a principle several problems need, or a coincidence
Three lessons at once: same function / coincidence (z), hidden and shared (score), the value at an unseen place (z)."""
import os,sys,glob,time,json
os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import numpy as np,jax,jax.numpy as jnp,optax
NF,NG,D,NP,KEEP=60,12,48,18,160; NK=NP*KEEP; NPAIR=192; NH=192; NQ=NK+2*NPAIR; RB=8
def init(seed):
    r=np.random.default_rng(seed); L=lambda i,o,s=1.:(jnp.array(r.normal(0,s*(2/i)**.5,(i,o)),jnp.float32),jnp.zeros(o)); return dict(a=L(NF,64),b=L(64,64),c=L(2*64+NG,96),d=L(96,D),h1=L(D+NG+5,64),h2=L(64,1,.1),p=L(NF,64),q=L(64,D),t=jnp.array(1.5),t0=jnp.array(-2.))
li=lambda P,x:x@P[0]+P[1]
def read(P,pf,row,ent,w,glob,n):
    """row,ent: which table holds which (place,value); w: 1 for real entries"""
    e=jax.nn.relu(li(P["b"],jax.nn.relu(li(P["a"],pf))))[ent]*w[:,None]; c=jax.ops.segment_sum(w,row,n); m=jax.ops.segment_sum(e,row,n)/jnp.maximum(c,1)[:,None]; x=jnp.maximum(jax.ops.segment_max(e,row,n),0)
    z=li(P["d"],jax.nn.relu(li(P["c"],jnp.concatenate([m,x,glob],1)))); return z/jnp.sqrt((z*z).sum(1,keepdims=True)+1e-6)
def score(P,z,glob,own,zk,maskk):
    """zk: [problems, KEEP, D]"""
    s=jnp.einsum("nd,pkd->npk",z,zk); s=jnp.where(maskk[None],s,-1.).max(2); s=jnp.where(jax.nn.one_hot(own,NP)>0,-1.,s); top=-jnp.sort(-s,1)[:,:4]; f=jnp.concatenate([z,glob,top,s.mean(1,keepdims=True)],1); return li(P["h2"],jax.nn.relu(li(P["h1"],f)))[:,0]
def loss(P,b):
    z=read(P,b["pf"],b["row"],b["ent"],b["w"],b["glob"],NQ); zk=z[:NK].reshape(NP,KEEP,D); mk=b["use"].reshape(NP,KEEP); s=score(P,z[:NK],b["glob"][:NK],b["own"],zk,mk); y=b["y"]; u=b["use"]
    l1=((4*y*jax.nn.softplus(-s)+(1-y)*jax.nn.softplus(s))*u).sum()/u.sum()
    c=(z[NK:NK+NPAIR]*z[NK+NPAIR:]).sum(1)*jnp.exp(P["t"])*3+P["t0"]; l2=(b["same"]*jax.nn.softplus(-c)+(1-b["same"])*jax.nn.softplus(c))*b["pw"]; l2=l2.sum()/jnp.maximum(b["pw"].sum(),1)
    zh=read(P,b["pf"],b["hrow"],b["hent"],b["hw"],b["glob"][b["hq"]]*0,NH); e=li(P["q"],jax.nn.relu(li(P["p"],b["pf"]))); g=lambda i:(zh[:,None]*e[i]).sum(2); dlt=g(b["good"])-g(b["bad"]); l3=(jax.nn.softplus(-dlt)*b["bw"]).sum()/jnp.maximum(b["bw"].sum(),1)
    return l1+.5*l2+.5*l3,(l1,l2,l3)
def load(f): d=np.load(f); return {k:d[k] for k in d.files}
def batch(d,r,NE,NU):
    """KEEP random tables from every problem, a balanced sample of agreeing pairs, and half-hidden tables"""
    own=d["own"].astype(int); y=d["y"]; row=d["row"].astype(int); ent=d["ent"].astype(int); st=np.searchsorted(row,np.arange(len(own)+1)); idx=np.zeros(NQ,int); use=np.zeros(NK,np.float32)
    for p in range(own.max()+1):
        q=np.nonzero(own==p)[0]; q=r.permutation(q)[:KEEP]; idx[p*KEEP:p*KEEP+len(q)]=q; use[p*KEEP:p*KEEP+len(q)]=1
    pr=d["pairs"].astype(int); same=np.zeros(NPAIR,np.float32); pw=np.zeros(NPAIR,np.float32)
    if len(pr):
        t=(y[pr[:,0]]>0)&(y[pr[:,0]]==y[pr[:,1]]); g=np.nonzero(t)[0]; h=np.nonzero(~t)[0]; g=r.permutation(g)[:NPAIR//2]; h=r.permutation(h)[:NPAIR-NPAIR//2]; k=np.concatenate([g,h]); idx[NK:NK+len(k)]=pr[k,0]; idx[NK+NPAIR:NK+NPAIR+len(k)]=pr[k,1]; same[:len(g)]=1; pw[:len(k)]=1
    live=np.concatenate([use>0,pw>0,pw>0]); cnt=np.where(live,st[idx+1]-st[idx],0); R=np.repeat(np.arange(NQ),cnt); E=np.concatenate([ent[st[i]:st[i+1]] for i,c in zip(idx,cnt) if c]) if cnt.sum() else np.zeros(0,int)
    if len(R)>NE or len(d["pf"])>NU: return None
    pad=lambda a,n,v=0:np.concatenate([a,np.full(n-len(a),v,a.dtype)]); w=pad(np.ones(len(R),np.float32),NE)
    hq=np.nonzero(use>0)[0]; hq=r.choice(hq,NH); hr=[];he=[];good=np.zeros((NH,RB),int);bad=np.zeros((NH,RB),int);bw=np.zeros((NH,RB),np.float32); pl=d["place"]
    for a,q in enumerate(hq):
        e=r.permutation(ent[st[idx[q]]:st[idx[q]+1]]); m=max(1,len(e)//2); hr.append(np.full(m,a)); he.append(e[:m]); o=e[m:m+RB]; good[a,:len(o)]=o; b=d["byplace"][pl[o]]; bad[a,:len(o)]=b[np.arange(len(o)),r.integers(0,b.shape[1],len(o))]; bw[a,:len(o)]=bad[a,:len(o)]!=o
    hr=np.concatenate(hr); he=np.concatenate(he); H_=NH*45; hr,he=hr[:H_],he[:H_]
    return dict(pf=np.concatenate([d["pf"],np.zeros((NU-len(d["pf"]),NF),np.float16)]).astype(np.float32),row=pad(R,NE).astype(np.int32),ent=pad(E,NE).astype(np.int32),w=w,glob=d["glob"][idx],own=np.repeat(np.arange(NP),KEEP),use=use,y=(y[idx[:NK]]>0).astype(np.float32),same=same,pw=pw,hq=hq,hrow=pad(hr,H_).astype(np.int32),hent=pad(he,H_).astype(np.int32),hw=pad(np.ones(len(hr),np.float32),H_),good=good,bad=bad,bw=bw)
def ready(f,r=np.random.default_rng(0)):
    d=load(f); pl=d["place"].astype(int); d["place"]=pl; by=np.zeros((85,16),int)
    for u in range(85):
        q=np.nonzero(pl==u)[0]
        if len(q): by[u]=r.choice(q,16)
    d["byplace"]=by; return d
def ten(sc,own,y,ok=None,top=10,each=2):
    """ten a world, at most two from one problem; which marks were found"""
    got=set(); per={}; n=0; out=[]
    for k in np.argsort(-sc,kind="stable"):
        if ok is not None and not ok[k]: continue
        if per.get(own[k],0)<each: per[own[k]]=per.get(own[k],0)+1; out.append(int(k)); n+=1
        if n==top: break
    return out
