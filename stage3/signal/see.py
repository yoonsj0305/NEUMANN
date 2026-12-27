"""What makes two events the same kind of thing? Four answers to that, for the same exact part.
  S  the size of the step alone                      H  size, and what people would measure: overshoot, settling, unrest before and after, width of the rise
  L  a learned linear view of the raw signal         N  a learned nonlinear view of the raw signal
L and N are taught by nobody. Two events are likely of one kind if the exact part found them taking turns in one machine shortly after each other. They cannot be of one kind if one rose while the other was still on (a counterexample from the exact part)."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
import numpy as np
from core import *
B,A=20,40
def raw_view(ev):
    """windows on a common time axis (2 s), the stronger phase first, in units of the step; falls are looked at upside down"""
    k=ev.dt/2; W=ev.windows(max(8,int(np.ceil(B/k))+1),int(np.ceil(A/k))+1); b=max(8,int(np.ceil(B/k))+1)
    if k!=1: x=np.arange(-B,A)/k+b; i=np.clip(x.astype(int),0,W.shape[2]-2); f=(x-i)[None,None]; W=W[:,:,i]*(1-f)+W[:,:,i+1]*f
    else: W=W[:,:,b-B:b+A]
    o=np.argsort(-np.abs(ev.D),1); W=np.take_along_axis(W,o[:,:,None],1); D=np.take_along_axis(ev.D,o,1); s=np.sign(D[:,:1]); m=np.abs(D[:,:1]); W=np.clip(W*s[:,:,None]/m[:,:,None],-3,3)
    if W.shape[1]==1: W=np.concatenate([W,0*W],1)
    return W.astype(np.float32),np.log2(m[:,0]/100).astype(np.float32),s[:,0]
def hand(ev):
    W,m,s=raw_view(ev); w=W[:,0]; z=np.stack([w[:,B:].max(1)-1,w[:,B+3:B+12].mean(1)-w[:,B+28:].mean(1),np.std(np.diff(w[:,:B-2]),axis=1),np.std(np.diff(w[:,B+4:]),axis=1),(w[:,B-3:B+4]>.5).sum(1)/7,W[:,1,B+4:].mean(1)],1); z=np.clip((z-np.median(z,0))/(np.percentile(z,84,0)-np.percentile(z,16,0)+1e-3),-3,3); return (z/6).astype(np.float32)
class View:
    def __init__(s,kind,dim=8,hid=64,seed=0):
        import jax,jax.numpy as jnp,optax; s.jax,s.jnp=jax,jnp; s.kind=kind; r=np.random.default_rng(seed); g=lambda a,b:(r.normal(0,1/np.sqrt(a),(a,b))).astype(np.float32); n=2*(B+A)+1; s.P=dict(a=g(n,dim),c=np.zeros(dim,np.float32)) if kind=="L" else dict(a=g(n,hid),c=np.zeros(hid,np.float32),d=g(hid,hid),e=np.zeros(hid,np.float32),f=g(hid,dim))
        def f(P,x): h=x@P["a"]+P["c"]; h=h if kind=="L" else jnp.tanh(jnp.tanh(h)@P["d"]+P["e"])@P["f"]; return h/jnp.sqrt((h*h).sum(-1,keepdims=True)+1e-6)
        s.f=f; op=optax.adam(3e-3)
        def loss(P,x,y,no): u,v=f(P,x),f(P,y); k=u@v.T/.15; k=k-1e3*0; l=-jnp.diag(jax.nn.log_softmax(k,1)).mean()-jnp.diag(jax.nn.log_softmax(k,0)).mean(); d=(f(P,no[:,0])*f(P,no[:,1])).sum(1); return l+jnp.maximum(d-.3,0).mean()*2+1e-4*sum((q*q).sum() for q in P.values())
        def go(P,S,X,Y,Q):
            def st(c,z): P,S=c; l,g=jax.value_and_grad(loss)(P,*z); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
            (P,S),l=jax.lax.scan(st,(P,S),(X,Y,Q)); return P,S,l[-20:].mean()
        s.go=jax.jit(go); s.init=op.init
    def x(s,ev): W,m,_=raw_view(ev); return np.concatenate([W.reshape(len(W),-1),.3*m[:,None]],1)
    def __call__(s,ev): return np.asarray(s.f(s.P,s.x(ev)))
    def teach(s,sets,steps=600,batch=128,seed=0):
        """sets: per home (inputs, pairs that belong together, pairs that cannot)"""
        r=np.random.default_rng(seed); X=np.concatenate([a for a,_,_ in sets]); o=np.cumsum([0]+[len(a) for a,_,_ in sets]); yes=np.concatenate([p+o[k] for k,(_,p,_) in enumerate(sets)]); no=np.concatenate([p+o[k] for k,(_,_,p) in enumerate(sets)]); rnd=r.integers(0,len(X),(2000,2)); no=no if len(no) else rnd[:1]*0+np.array([[0,0]]); i=r.integers(0,len(yes),(steps,batch)); j=r.integers(0,len(no),(steps,32)); sw=r.random((steps,batch))<.5; p=yes[i]; p=np.where(sw[...,None],p[...,::-1],p); s.P,_,l=s.go(s.P,s.init(s.P),X[p[...,0]],X[p[...,1]],X[no[j]] if len(no)>1 else np.zeros((steps,32,2,X.shape[1]),np.float32)); s.P={k:np.asarray(v) for k,v in s.P.items()}; return float(l)
def lessons(ev,M,near=900,counter=True):
    """from the machines found so far: which events belong together, which cannot"""
    yes=[];no=[]
    for m in M:
        i=np.flatnonzero(m.lab); l=m.lab[i]; on=i[l==1]; of=i[l==2]
        for q in(on,of): k=(np.diff(ev.t[q])*ev.dt<=near); yes+=list(zip(q[:-1][k],q[1:][k]))
        if counter: v=(l[1:]==l[:-1])&(ev.seg[i[1:]]==ev.seg[i[:-1]]); no+=list(zip(i[:-1][v],i[1:][v]))
    return np.array(yes,int).reshape(-1,2),np.array(no,int).reshape(-1,2)
RHO=(0.,.35,.6,.9)
