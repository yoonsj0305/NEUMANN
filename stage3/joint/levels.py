"""Scene 1: a total that jumps. A cause goes on and off; on, it adds a level. Observation: the changes and where the total stands between them."""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/signal"); from core import *; from one import *
def load(h): dt,t0,Y=mains(h); ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); return ev,t0,end,int(ev.t[end])
def after(ev):
    o=np.full((ev.n,ev.c),np.nan,np.float32); n=ev.Y.shape[1]
    for i in range(ev.n):
        a=ev.t[i]+3; b=min(ev.t[i+1]-1 if i+1<ev.n else n,a+40)
        if b<=a: a,b=ev.t[i]+1,ev.t[i]+3
        v=ev.Y[:,a:b]; ok=np.isfinite(v).all(0)
        if ok.any(): o[i]=np.median(v[:,ok],1)
    return o
class Levels:
    def __init__(s,ev,a,b,lev=None,like=None):
        s.D=ev.D[a:b].astype(float); s.L=(after(ev) if lev is None else lev)[a:b].astype(float); s.n,s.c=s.D.shape; s.t=ev.t[a:b]*float(ev.dt); s.seg=np.ascontiguousarray(ev.seg[a:b]); ok=np.isfinite(s.L).all(1)
        s.lr,s.flo,s.tau=(np.log2(s.n/max(ev.dt*(ev.lt[b-1]-ev.lt[a]),1)),np.percentile(s.L[ok],1,0),None) if like is None else(like.lr,like.flo,like.tau); s.tau=np.maximum(s.L[ok].mean(0)-s.flo,40) if like is None else s.tau; s.L=np.where(ok[:,None],s.L,np.nan); s.sc=7+.03*np.abs(s.D)
    def whole(s): return [s.D.copy(),s.L.copy()]
    def dup(s,r): return [r[0].copy(),r[1].copy()]
    def price(s,c): return .5*np.log2(max(c.n,2))*(4+s.c)+14
    def jb(s,d): return np.log2(1+(d/s.sc)**2)                                                       # bits of a change nobody made
    def lb(s,l,on=0.):                                                                               # bits of a level nobody makes; below the floor is nearly impossible
        v=l-s.flo; w=15+.06*np.abs(on); b=np.where(v>=0,2*np.log2(1+np.maximum(v,0)/s.tau),0)+np.where(v<-w,np.minimum((-v-w)/w,4)*2+2,0); return .5*np.nan_to_num(b)
    def won(s,r): return float((s.jb(s.D)-s.jb(r[0])).sum()+(s.lb(s.L)-s.lb(r[1])).sum())
    def gain(s,c,r):
        a=c.make; j0=s.jb(r[0]); g=(s.lb(r[1])-s.lb(r[1]-a,a)).sum(1); C=np.r_[0,np.cumsum(g)][:-1]; return np.stack([(j0-s.jb(r[0]-a)).sum(1)-C,(j0-s.jb(r[0]+a)).sum(1)+C])
    def spans(s,c):
        i=np.flatnonzero(c.kind>=0); k=c.kind[i]; q=np.flatnonzero((k[:-1]==0)&(k[1:]==1)); return i[q],i[q+1]
    def take(s,r,c,sign):
        a,b=s.spans(c)
        r[0][a]-=sign*c.make; r[0][b]+=sign*c.make; m=np.zeros(s.n+1); np.add.at(m,a,1); np.add.at(m,b,-1); r[1]-=sign*np.cumsum(m)[:-1,None]*c.make
    def learn(s,c,r): a,b=s.spans(c); c.make=np.median(np.r_[r[0][a],-r[0][b]],0) if len(a)>=3 else c.make; return len(a)>=3
    def cut(s,c,r,q):
        a,b=s.spans(c)
        if len(a)<12: return None
        x=np.log(np.maximum(s.t[b]-s.t[a],1)) if q.random()<.6 else (r[0][a]+c.make*0).sum(1) if False else s.D[a].sum(1); h=x>np.quantile(x,q.uniform(.2,.8)); o=[]
        for z in(h,~h):
            if z.sum()<4: return None
            d=np.log(np.maximum(s.t[b[z]]-s.t[a[z]],1)); w=np.log(np.maximum(np.diff(s.t[a[z]]),1)); o.append(Cause(2,np.median(np.r_[s.D[a[z]],-s.D[b[z]]],0),[np.median(d),np.median(w)],[max(np.std(d),.15),max(np.std(w),.5)]))
        return o
    def join(s,p,q,r):
        if np.abs(p.make-q.make).max()>.25*np.abs(p.make).max()+15: return None
        n,m=p.n,q.n; return Cause(2,(n*p.make+m*q.make)/(n+m),[(n*p.lm[0]+m*q.lm[0])/(n+m),min(p.lm[1],q.lm[1])],[max(p.ls[0],q.ls[0])+.3,1.5])
def from_rest(Sc,r,q):
    """a birth: a rise that is left over, a fall that could undo it, and how those like them are spaced"""
    d=r[0]; up=np.flatnonzero(d.sum(1)>12); 
    if not len(up): return None
    i=int(q.choice(up)); j=np.arange(i+1,min(Sc.n,i+80)); j=j[Sc.seg[j]==Sc.seg[i]]; tol=.12*np.abs(d[i]).max()+8; j=j[(np.abs(d[j]+d[i])<=tol).all(1)]
    if not len(j): return None
    j=int(j[min(int(q.geometric(.5))-1,len(j)-1)]); a=(d[i]-d[j])/2; U=np.flatnonzero((np.abs(d-a)<=tol).all(1)); V=np.flatnonzero((np.abs(d+a)<=tol).all(1))
    if len(U)<4 or len(V)<4: return None
    k=np.searchsorted(V,U,"right"); ok=k<len(V); w=np.log(np.maximum(Sc.t[V[k[ok]]]-Sc.t[U[ok]],1)); g=np.log(np.maximum(np.diff(Sc.t[U]),1)); return Cause(2,a,[np.log(max(Sc.t[j]-Sc.t[i],2)) if q.random()<.5 else np.median(w),np.median(g)],[.7,1.5])
def says(Sc,C,sweeps=2,seed=0):
    """learned causes, as they are, told a new stretch: each is dealt out in turn, nothing is learned"""
    r=np.random.default_rng(seed); s=State(Sc); s.C=[]; rest=s.rest; D=[c.copy() for c in C]
    for c in D: c.kind=np.full(Sc.n,-1,np.int8)
    for q in range(sweeps+1):
        for k in (np.argsort([-float(np.sum(c.make)) for c in D]) if q==0 else r.permutation(len(D))): Sc.take(rest,D[k],-1); solve(Sc,D[k],rest); Sc.take(rest,D[k],1)
    return D,rest
def traces(ev,Sc,a,D):
    M=[];X=[]
    for c in D:
        x=np.zeros(ev.Y.shape[1],bool); p,q=Sc.spans(c); [x.__setitem__(slice(ev.t[a+i],ev.t[a+j]),1) for i,j in zip(p,q)]; X.append((None,x)); M.append(Machine(da=np.asarray(c.make)))
    return M,X
