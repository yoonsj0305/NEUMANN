"""A proposer that learns from dreams. The substrate can make scenes whose answer it knows: causes of random shape, each with its own rhythm, added up, with noise. A network learns there which two moments have the same cause even when others lie on top. It proposes births; it decides nothing.
Shapes are random smooth waves, not hearts: no human knowledge of the test enters."""
import os; os.environ.setdefault("XLA_FLAGS","--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1")
from beats import *
from scipy.signal import butter,filtfilt
def shape(r,c=4):
    t=(np.arange(LEN)-PRE)/FS; p=np.zeros((c,LEN)); 
    for _ in range(r.integers(1,5)): m,w,f=r.normal(0,.02),np.exp(r.uniform(np.log(.004),np.log(.03))),r.uniform(0,35); p+=r.normal(0,1,(c,1))*np.exp(-.5*((t-m)/w)**2)*np.cos(2*np.pi*f*(t-m)+r.uniform(0,6.3))
    return p*np.minimum(1,np.minimum(np.arange(LEN)+1,LEN-np.arange(LEN))/6)/np.abs(p).max()
def worn(r,lib):
    """a shape and a law that were found and stood the test in other scenes, put on in another way: electrodes exchanged and mixed, stretched a little"""
    m,pre,per,ls=lib[r.integers(len(lib))]; p=m[:,max(0,pre-PRE):max(0,pre-PRE)+LEN]; p=np.pad(p,((0,0),(0,LEN-p.shape[1]))); s=np.exp(r.normal(0,.12)); t=np.clip((np.arange(LEN)-PRE)/s+PRE,0,LEN-1); p=np.stack([np.interp(t,np.arange(LEN),q) for q in p]); p=(r.normal(0,1,(4,4))*.4+np.eye(4)[r.permutation(4)]*r.choice([-1,1],4)[:,None])@p; return p*np.minimum(1,np.minimum(np.arange(LEN)+1,LEN-np.arange(LEN))/6)/np.abs(p).max(),per*np.exp(r.normal(0,.2)),max(ls,.03)
def dream(r,sec=30,c=4,lib=None):
    n=sec*FS; b,a=butter(2,[5/125,80/125],"band"); x=filtfilt(b,a,r.normal(0,1,(c,n)),axis=1); x/=x.std(1,keepdims=True); I=[];W=[]
    for k in range(r.integers(1,4)):
        a=np.exp(r.uniform(np.log(2.),np.log(25.))); T=np.exp(r.uniform(np.log(.3),np.log(1.3))); d=.05; p,T,d=worn(r,lib) if lib and r.random()<.7 else (shape(r),T,d); p=p*a; t=r.uniform(.3,T+.3); 
        while t<sec-.4: i=int(t*FS); x[:,i-PRE:i-PRE+LEN]+=p*r.uniform(.8,1.2); I.append(i); W.append(k); t+=T*np.exp(r.normal(0,d))
    x/=1.48*np.median(np.abs(x),1,keepdims=True); return x.astype(np.float32),np.array(I),np.array(W)
def look(x,i): w=x[:,np.asarray(i)[:,None]+np.arange(-PRE,LEN-PRE)].transpose(1,0,2).reshape(len(i),-1); m=np.sqrt((w*w).mean(1,keepdims=True))+.3; return np.concatenate([w/m,np.log(m)],1).astype(np.float32)
class Eye:
    def __init__(s,kind="N",seed=0,scenes=150,steps=2500,hid=128,dim=16,lib=None):
        import jax,jax.numpy as jnp,optax; r=np.random.default_rng(seed); X=[];G=[];g0=0
        for _ in range(scenes): x,i,w=dream(r,lib=lib); i=i+r.integers(-2,3,len(i)); X.append(look(x,i)); G.append(w+g0); g0+=3
        X=np.concatenate(X); G=np.concatenate(G); g=lambda a,b:r.normal(0,1/np.sqrt(a),(a,b)).astype(np.float32); d=X.shape[1]; s.P=dict(a=g(d,dim)) if kind=="L" else dict(a=g(d,hid),b=np.zeros(hid,np.float32),c=g(hid,hid),e=np.zeros(hid,np.float32),f=g(hid,dim))
        def f(P,x): h=x@P["a"] if kind=="L" else jnp.tanh(jnp.tanh(x@P["a"]+P["b"])@P["c"]+P["e"])@P["f"]; return h/jnp.sqrt((h*h).sum(-1,keepdims=True)+1e-6)
        s.f=jax.jit(f); op=optax.adam(optax.cosine_decay_schedule(3e-3,steps))
        def loss(P,x,y): k=f(P,x)@f(P,y).T/.1; return -jnp.diag(jax.nn.log_softmax(k,1)).mean()-jnp.diag(jax.nn.log_softmax(k,0)).mean()
        by=[np.flatnonzero(G==k) for k in range(g0)]; by=[b for b in by if len(b)>6]; sc=np.array([G[b[0]]//3 for b in by]); B=[];C=[]
        for _ in range(steps): u=r.choice(len(by),40,replace=False); u=np.r_[u,[q for z in u[:12] for q in np.flatnonzero(sc==sc[z])]]; u=np.unique(u); u=r.permutation(np.resize(u,56)); B.append([r.choice(by[k]) for k in u]); C.append([r.choice(by[k]) for k in u])
        B,C=np.array(B),np.array(C)
        @jax.jit
        def go(P,XB,XC):
            def st(c,z): P,S=c; l,q=jax.value_and_grad(loss)(P,*z); u,S=op.update(q,S,P); return (optax.apply_updates(P,u),S),l
            (P,_),l=jax.lax.scan(st,(P,op.init(P)),(XB,XC)); return P,l[-100:].mean()
        s.P,s.l=go(s.P,X[B],X[C]); s.P={k:np.asarray(v) for k,v in s.P.items()}; s.l=float(s.l)
    def __call__(s,x,i): return np.asarray(s.f(s.P,look(x,i)))
def by_eye(eye):
    def f(Sc,rest,r):
        d=np.sqrt((np.diff(rest,axis=1,prepend=rest[:,:1])**2).sum(0)); d=np.convolve(d,np.ones(5)/5,"same"); d[:60]=0; d[-60:]=0; from scipy.ndimage import maximum_filter1d as mf; i=np.flatnonzero((d==mf(d,31))&(d>1.2*np.median(d))); k=r.choice(len(i),p=d[i]/d[i].sum()); E=eye(rest,np.r_[i,i-2,i+2]); a=E@E[k]; q=a.reshape(3,-1); o=np.array([0,-2,2])[q.argmax(0)]; a=q.max(0); j=(i+o)[a>r.choice([.6,.75,.85])]
        if len(j)<8: return None
        c=Cause(1,np.median(rest[:,j[:,None]+np.arange(-PRE,LEN-PRE)],1).astype(np.float32),[0.],[.12]); u=np.zeros(Sc.n); u[j]=1; u=np.convolve(u,np.hanning(13),"same"); u-=u.mean(); z=np.fft.rfft(u,2*Sc.n); ac=np.fft.irfft(z*z.conj())[:500]; lo=int(r.choice([60,60,90,150])); c.lm=np.array([np.log((lo+int(np.argmax(ac[lo:])))/FS)]); return c
    return f
class Plain:
    """no teaching at all: how alike two waves are"""
    def __call__(s,x,i): h=look(x,i)[:,:-1]; h=h-h.mean(1,keepdims=True); return h/np.sqrt((h*h).sum(1,keepdims=True)+1e-6)
def known_law(propose,lib):
    """a birth whose rhythm is first taken to be one that was met before"""
    def f(Sc,rest,r):
        c=propose(Sc,rest,r)
        if c is not None and r.random()<.5: q=lib[r.integers(len(lib))]; c.lm=np.array([np.log(q[2])+r.normal(0,.1)]); c.ls=np.array([.12])
        return c
    return f
