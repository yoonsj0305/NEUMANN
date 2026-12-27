import sys; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from core import *; from score import real,total; import see; from joint import *
def load(h):
    dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); return ev,t0,end,int(ev.t[end])
def marks(ev,shape=None):
    z=np.arcsinh(ev.D/30)
    if shape=="pca": W,_,_=see.raw_view(ev); X=W.reshape(len(W),-1); X=X-X.mean(0); u,s,v=np.linalg.svd(X[:4000],full_matrices=False); P=X@v[:4].T; z=np.concatenate([z,P/(P.std(0)+1e-3)*.6],1)
    if shape=="hand": z=np.concatenate([z,see.hand(ev)*4*.6],1)
    return z.astype(np.float32)
def after(ev):
    """where the total stands between an event and the next"""
    o=np.full((ev.n,ev.c),np.nan,np.float32); n=ev.Y.shape[1]
    for i in range(ev.n):
        a=ev.t[i]+3; b=min(ev.t[i+1]-1 if i+1<ev.n else n,a+40)
        if b<=a: a,b=ev.t[i]+1,ev.t[i]+3
        v=ev.Y[:,a:b]; ok=np.isfinite(v).all(0)
        if ok.any(): o[i]=np.median(v[:,ok],1)
    return o
def worlds(ev,end,z):
    t=ev.t*float(ev.dt); null=gmm(z[:end]); d=float(ev.lt[end-1]*ev.dt); lev=after(ev); g=np.isfinite(ev.Y).all(0); g[int(ev.t[end]):]=0; flo=np.percentile(ev.Y[:,g],1,axis=1); tau=np.maximum(np.mean(ev.Y[:,g],1)-flo,30); W=World(t[:end],ev.seg[:end],z[:end],d,null,None,ev.D[:end],lev[:end],flo,tau); A=World(t,ev.seg,z,1.,null,W.rate,ev.D,lev,flo,tau)
    for w in(W,A): w.size=ev.D[:w.n]; w.sign=np.sign(ev.D[:w.n].sum(1))
    return W,A
def both(ev,end,z):
    """-> the first 70% of the experience, all of it, everything"""
    V,A=worlds(ev,end,z); a=int(np.searchsorted(ev.lt,.7*ev.lt[end-1])); W=V.part(0,a,1.); W.size,W.sign=V.size[:a],V.sign[:a]; return W,V,A
def traces(ev,A,C,B=24):
    """the machines, as they were learned, run over everything -> when each is on"""
    _,who,what=deal(A,C,B); n=ev.Y.shape[1]; X=[];M=[]
    for k,c in enumerate(C.c):
        x=np.zeros(n,bool); i=np.flatnonzero(who==k); most=np.exp(c["lm"][0]+4*max(c["ls"][0],.2))/ev.dt; mid=int(np.exp(c["lm"][0])/ev.dt)
        for a,b in zip(i[:-1],i[1:]):
            if what[a]==0 and ev.seg[a]==ev.seg[b]: x[ev.t[a]:(ev.t[b] if what[b]==1 and ev.t[b]-ev.t[a]<=most else min(ev.t[b],ev.t[a]+mid))]=1
        X.append((None,x)); M.append(Machine(da=np.sinh(c["mu"][0][:ev.c])*30))
    return M,X
