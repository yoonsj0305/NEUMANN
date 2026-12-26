import numpy as np,jax,jax.numpy as jnp
NF,NA,NT,G,E=104,677,19,128,32; H1,H2,H3=128,128,192
def params(seed,kind):
    r=np.random.default_rng(seed); w=lambda i,o,s=None:(jnp.array(r.normal(0,s or (1/i)**.5,(i,o)),jnp.float32),jnp.zeros(o)); D=H3 if kind=="net" else 2*NF
    return {"trunk":[w(NF,H1,(2/NF)**.5),w(H1,H2,(2/H1)**.5),w(2*H2,H3,(2/(2*H2))**.5),w(H3,NA,.01)] if kind=="net" else [],"emb":w(NT+1,E,.3)[0],"init":w(D,G),"gz":w(E+G+(0 if kind=="net" else 0),G),"gr":w(E+G,G),"gh":w(E+G,G),"out":w(G+D,NT,.02)}
def read_net(fn):
    a=np.fromfile(fn,np.float32)[5:]; P=[]
    for i,o in ((NF,H1),(H1,H2),(2*H2,H3),(H3,NA)): P.append((jnp.array(a[:i*o].reshape(i,o)),jnp.array(a[i*o:i*o+o]))); a=a[i*o+o:]
    return P
def write_net(P,fn):
    with open(fn,"wb") as h: np.array([H1,H2,H3,0,0],np.int32).tofile(h); [(np.asarray(w,np.float32).tofile(h),np.asarray(b,np.float32).tofile(h)) for w,b in P]
def trunk(P,F,M,kind):
    m=M[...,None]; n=m.sum(1)
    if kind!="net": return jnp.concatenate([(F*m).sum(1)/n,jnp.where(m>0,F,-1e9).max(1)],-1)
    t=P["trunk"]; h=jax.nn.relu(F@t[0][0]+t[0][1]); h=jax.nn.relu(h@t[1][0]+t[1][1]); h=jnp.concatenate([(h*m).sum(1)/n,jnp.where(m>0,h,-1e9).max(1)],-1); return jax.nn.relu(h@t[2][0]+t[2][1])
def cell(P,s,e):
    x=jnp.concatenate([e,s],-1); z=jax.nn.sigmoid(x@P["gz"][0]+P["gz"][1]); r=jax.nn.sigmoid(x@P["gr"][0]+P["gr"][1]); c=jnp.tanh(jnp.concatenate([e,r*s],-1)@P["gh"][0]+P["gh"][1]); return (1-z)*s+z*c
def start(P,h): return jnp.tanh(h@P["init"][0]+P["init"][1])
def logits(P,s,h): return jnp.concatenate([s,h],-1)@P["out"][0]+P["out"][1]
def logp(P,h,T,kind="net"):
    """log probability of each written body; a body ends by itself (prefix form)"""
    s=start(P,h); prev=jnp.full(T.shape[:1],NT); tot=0.
    for i in range(7):
        s=cell(P,s,P["emb"][prev]); l=jax.nn.log_softmax(logits(P,s,h)); t=T[:,i]; tot=tot+jnp.where(t>=0,jnp.take_along_axis(l,jnp.maximum(t,0)[:,None],1)[:,0],0.); prev=jnp.maximum(t,0)
    return tot
