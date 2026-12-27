"""FHMM: the probabilistic rival, taught by the same total signal. Several starts from the sizes of the steps; the one that explains the experience best is kept."""
from core import *
LF=ct.CDLL(H+"/fhmm.so"); LF.fhmm.restype=ct.c_double
def fhmm(ev,s0,K=7,starts=3,iters=12,every=20.,seed=0):
    k=int(every/ev.dt); n=ev.Y.shape[1]//k; Y=ev.Y[:,:n*k].reshape(ev.c,n,k); import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); y=np.nanmedian(Y,2).T.astype(np.float32)
    y[~np.isfinite(y).all(1)]=np.nan; m=s0//k; tr=y[:m]; keep=np.isfinite(tr[:,0]); r=np.random.default_rng(seed); i=np.flatnonzero((ev.D.sum(1)>0)&(ev.t<s0)); best=None
    # long stretches without a measurement are shortened to ten minutes: nothing is learned there
    idx=np.flatnonzero(keep|(np.convolve(keep,np.ones(31),"same")>0)); tr=np.ascontiguousarray(tr[idx])
    for s in range(starts):
        c=ev.D[r.choice(i,1)]
        while len(c)<K: d=np.min(np.abs(np.log(np.maximum(ev.D[i],5))[:,None]-np.log(np.maximum(c,5))[None]).sum(2),1); c=np.r_[c,ev.D[r.choice(i,1,p=d/d.sum())]]          # spread over the sizes seen
        mu=np.r_[np.maximum(c,0),np.nanpercentile(tr,3,0)[None]].astype(float); sg=np.full(ev.c,30.); a=np.full(K,.005); b=np.full(K,.05); mg=np.empty((len(tr),K),np.float32); l=LF.fhmm(P(tr),len(tr),ev.c,K,P(mu),P(sg),P(a),P(b),iters,P(mg))
        if best is None or l>best[0]: best=(l,mu,sg,a,b)
    l,mu,sg,a,b=best; mg=np.empty((n,K),np.float32); y=np.ascontiguousarray(y); LF.fhmm(P(y),n,ev.c,K,P(mu),P(sg),P(a),P(b),0,P(mg)); fw=np.empty((n,K),np.float32); LF.fhmm(P(y),n,ev.c,K,P(mu),P(sg),P(a),P(b),-1,P(fw)); X=[]
    for j in range(K): x=np.zeros(ev.Y.shape[1],bool); x[:n*k]=np.repeat(mg[:,j]>.5,k); X.append((None,x))
    return [Machine(da=mu[j],p=(a[j],b[j])) for j in range(K)],X,dict(ll=l,mu=mu,sg=sg,a=a,b=b,mg=mg,fw=fw,k=k)

def fahead(ev,d,t,n=64,seed=0):
    """the switches run forward from what was known at the time -> change of the total, [moments, horizons, runs]"""
    from world import HZ
    r=np.random.default_rng(seed); K=len(d["a"]); x=d["fw"][np.minimum(t//d["k"],len(d["fw"])-1)]; s=r.random((len(t),n,K))<x[:,None]; st=d["a"]/(d["a"]+d["b"]); w=d["mu"][:K].sum(1); out=np.zeros((len(t),len(HZ),n),np.float32); prev=0; cur=s.copy()
    for q,h in enumerate(HZ): j=(h-prev)/(d["k"]*ev.dt); prev=h; z=(1-d["a"]-d["b"])**j; p=st+(cur-st)*z; cur=r.random(p.shape)<p; out[:,q]=((cur*1.-s)*w).sum(2)
    return out
