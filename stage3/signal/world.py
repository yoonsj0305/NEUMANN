"""The machines as a world that runs: from what was seen until now, how will the total be `h` later? And six other ways to say it, all from the same signal.
  same     nothing changes but by habit (the spread of changes seen in the experience)          HMM   one hidden state for the whole home, twelve levels
  E        the machines alone, run forward from their present state                             L     linear in the past signal            N  a network on the past signal
  EL EN    the same two, but they are also told what the machines expect: they only have to learn what the machines leave open
Every way gives nine quantiles of the change. The score is the mean pinball loss (watts)."""
import numpy as np
from core import *
Q=np.arange(1,10)/10; HZ=(60,300,900,1800)
def times(ev,a,b,every=120):
    """moments with an unbroken past hour of at least half and a measured present and future"""
    g=np.isfinite(ev.Y).all(0); k=int(every/ev.dt); t=np.arange(max(a,int(3600/ev.dt)),b-int(HZ[-1]/ev.dt)-8,k); w=int(20/ev.dt); c=np.r_[0,np.cumsum(g)]; ok=g[t]&(c[t]-c[t-int(3600/ev.dt)]>int(1800/ev.dt))
    for h in HZ: ok&=g[t+int(h/ev.dt)]
    return t[ok]
def level(ev,t,w=4):
    y=ev.Y.sum(0); return np.nanmedian(y[t[:,None]+np.arange(-w,1)],1)
def change(ev,t): now=level(ev,t); return np.stack([np.nan_to_num(np.nanmedian(ev.Y.sum(0)[t[:,None]+int(h/ev.dt)+np.arange(-4,1)],1)-now) for h in HZ],1).astype(np.float32)
LAG=np.unique(np.round(np.geomspace(1,1800,36)).astype(int))
def past(ev,t):
    """the past hour at 36 distances for every phase, from the present level; the present level; the hour of the day"""
    Y=ev.Y; n=np.maximum((t[:,None]-(LAG*2/ev.dt).astype(int)),0); now=np.nan_to_num(np.stack([np.nanmedian(y[t[:,None]+np.arange(-4,1)],1) for y in Y],1)); X=np.concatenate([np.nan_to_num(y[n]-now[:,k:k+1]) for k,y in enumerate(Y)],1); f=lambda x:np.sign(x)*np.log1p(np.abs(x)/30); d=t*ev.dt/86400*2*np.pi; return np.concatenate([f(X),f(now),np.stack([np.sin(d),np.cos(d)],1)],1).astype(np.float32)
def state(ev,m,lab,t):
    """at each moment: on or off, for how long, and whether it can be known"""
    i=np.flatnonzero(lab); e=ev.t[i]; k=np.searchsorted(e,t,"right")-1; k0=np.maximum(k,0)
    if not len(i): return np.zeros(len(t),bool),np.zeros(len(t)),np.zeros(len(t),bool)
    on=(lab[i][k0]==1)&(k>=0); ago=np.where(k>=0,t-e[k0],1e9); most=np.exp(m.fit.md+4*max(m.fit.sd,.2)); on&=ago<=most; return on,ago,k>=0
def ahead(ev,M,X,t,n=64,seed=0):
    """run every machine forward n times from its present state -> change of the total, [moments, horizons, runs]"""
    r=np.random.default_rng(seed); H_=[h/ev.dt for h in HZ]; out=np.zeros((len(t),len(HZ),n),np.float32); G=512
    for m,(lab,_) in zip(M,X):
        on,ago,kn=state(ev,m,lab,t); up=float(m.da.sum()); f=m.fit
        i=np.flatnonzero(lab); w=np.log(np.maximum(np.diff(ev.t[i]),1)); l=lab[i]; same=ev.seg[i][1:]==ev.seg[i][:-1]; end=m.end; past_=(ev.t[i][1:]<end)&(ev.t[i][:-1]>=getattr(m,'begin',0)); dn=np.exp(np.sort(w[(l[:-1]==1)&(l[1:]==2)&same&past_])); gp=np.exp(np.sort(w[(l[:-1]==2)&(l[1:]==1)&same&past_]))
        if len(dn)<3 or len(gp)<3: continue
        NS=(len(gp),len(dn)); dn,gp=[np.interp(np.linspace(0,1,G),np.linspace(0,1,len(z)),z) for z in(dn,gp)]                    # the lengths really seen, as laws
        cur=np.where(on[:,None],1,0)*np.ones((1,n),int); st0=cur.copy(); law=(gp,dn); u=r.random((len(t),n)); left=np.empty((len(t),n))
        for s in(0,1):
            z=on==bool(s); g=ago[z][:,None]; c=np.searchsorted(law[s],ago[z],"right")[:,None]/G; far=(1-c)*len(law[s])*NS[s]/G<1.5; q=c+(1-c)*u[z]; left[z]=np.where(far,g*(1/np.maximum(u[z],1e-3)-1),np.interp(np.minimum(q,1),np.linspace(0,1,G),law[s])-g)       # longer than almost all it has seen: nothing is known but that it has lasted so long, and it may last as long again
        left=np.maximum(left,1); done=np.zeros_like(left); 
        for hi,h in enumerate(H_):
            for _ in range(12):
                go=done+left<=h
                if not go.any(): break
                done[go]+=left[go]; cur[go]^=1; v=r.random(go.sum()); left[go]=np.maximum(np.where(cur[go]==1,np.interp(v,np.linspace(0,1,G),dn),np.interp(v,np.linspace(0,1,G),gp)),1)
            out[:,hi]+=(cur-st0)*up*kn[:,None]
    return out
def pin(q,y): d=y[...,None]-q; return np.maximum(Q*d,(Q-1)*d).mean(-1)
def learner(Xa,Ya,Xb,kind,seed=0,steps=1500,batch=256,hid=96,base=None,baseb=None,start=None,give=False,rate=3e-3):
    """nine quantiles for four horizons; L linear, N two hidden layers. base: quantiles already given, only the difference is learned. start: a network brought from other homes, kept unless this home's own experience improves it"""
    import jax,jax.numpy as jnp,optax; mu,sd=(Xa.mean(0),Xa.std(0)+1e-3) if start is None else start[1:3]; Xa,Xb=np.clip((Xa-mu)/sd,-5,5),np.clip((Xb-mu)/sd,-5,5); r=np.random.default_rng(seed); n=Xa.shape[1]; g=lambda a,b,z=1.:(r.normal(0,z/np.sqrt(a),(a,b))).astype(np.float32); o=len(HZ)*9; sc=np.array([np.percentile(np.abs(Ya[:,k]),90)+5 for k in range(len(HZ))],np.float32)
    if start is not None: sc=start[3]
    P=start[0] if start is not None else dict(a=g(n,o,.01),c=np.zeros(o,np.float32)) if kind=="L" else dict(a=g(n,hid),b=np.zeros(hid,np.float32),d=g(hid,hid),e=np.zeros(hid,np.float32),f=g(hid,o,.01),c=np.zeros(o,np.float32)); Ba=np.zeros((len(Ya),len(HZ),9),np.float32) if base is None else base/sc[None,:,None]; Bb=np.zeros((len(Xb),len(HZ),9),np.float32) if baseb is None else baseb/sc[None,:,None]
    def f(P,x,b): z=x@P["a"]+P["c"] if kind=="L" else jnp.tanh(jnp.tanh(x@P["a"]+P["b"])@P["d"]+P["e"])@P["f"]+P["c"]; return b+z.reshape(-1,len(HZ),9)
    q=jnp.asarray(Q,jnp.float32); op=optax.adamw(optax.cosine_decay_schedule(rate,steps),weight_decay=1e-2)
    def loss(P,x,b,y): d=y[...,None]-f(P,x,b); return jnp.maximum(q*d,(q-1)*d).mean()
    @jax.jit
    def go(P,X,B_,Y):
        def st(c,z): P,S=c; l,g=jax.value_and_grad(loss)(P,*z); u,S=op.update(g,S,P); return (optax.apply_updates(P,u),S),l
        return jax.lax.scan(st,(P,op.init(P)),(X,B_,Y))[0][0]
    k=int(.85*len(Xa)); best=None if start is None else (float(loss(P,Xa[k:],Ba[k:],Ya[k:]/sc)),jax.tree.map(np.asarray,P))
    for part in range(3):                                                                           # stopped by the last part of the experience, not by the test
        i=r.integers(0,k,(steps//3,batch)); P=go(P,Xa[i],Ba[i],Ya[i]/sc); v=float(loss(P,Xa[k:],Ba[k:],Ya[k:]/sc))
        if best is None or v<best[0]: best=(v,jax.tree.map(np.asarray,P))
    out=np.sort(np.asarray(f(best[1],Xb,Bb)),2)*sc[None,:,None]; return (out,(best[1],mu,sd,sc)) if give else out
def together(qv_a,qv_b,yv,qa,qb):
    """how much to trust each of two forecasts, per horizon, decided on the last part of the experience"""
    out=np.empty_like(qa); W=[]
    for k in range(len(HZ)): w=min(np.linspace(0,1,11),key=lambda w:float(pin(w*qv_a[:,k]+(1-w)*qv_b[:,k],yv[:,k]).mean())); W.append(round(float(w),1)); out[:,k]=w*qa[:,k]+(1-w)*qb[:,k]
    return out,W
