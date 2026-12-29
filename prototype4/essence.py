"""What holds in every explanation that does equally well.
weigh     how much each reading (a law, or the network's unnamed curve) is trusted, inside what was seen and beyond it, by drawing the hidden rows again and again
traits    plain statements about the curve itself, whatever formula says it: where it goes, how it bends, whether it levels off, what differs between conditions
agree     a statement is held only if (nearly) all of the trusted readings make it; otherwise it is said that the observations do not decide it, and where a further observation would
foresee   prediction with an interval whose width was set by rows that had been hidden, and by ends that had been hidden, so that it widens with the distance"""
from shared import *
# ---------- statements about curves -----------
def grid(lo,hi,m=61):
    """points as the rows are spread: by size if they span much"""
    return np.geomspace(lo,hi,m) if lo>0 and hi/lo>25 else np.linspace(lo,hi,m)
def traits(y,x):
    """y: conditions x points of a grid x -> statement: value, as most conditions have it"""
    o={}; R=y.max(1)-y.min(1)+1e-12; A=np.abs(y).max(1)+1e-12; k=len(y); vote=lambda L:(lambda v,n:v if n>=.75*k else "mixed")(*max(((a,L.count(a)) for a in set(L)),key=lambda z:z[1])); D=np.diff(y,axis=1); G=[];B=[];E=[];S=[];N=[];C=[]
    s=np.diff(y,axis=1)/np.diff(x)
    for i in range(k):
        if R[i]<.03*A[i]: G.append("flat"); B.append("-");E.append("-");S.append("-");N.append("-");C.append("-"); continue
        t=.06*R[i]; hi,lo=int(np.argmax(y[i])),int(np.argmin(y[i])); up=y[i,hi]-y[i,0]>t; dn=y[i,hi]-y[i,-1]>t; vd=y[i,0]-y[i,lo]>t; vu=y[i,-1]-y[i,lo]>t
        g="up" if not dn and not vd else "down" if not up and not vu else "up then down" if up and dn and not(vd and vu) else "down then up" if vd and vu and not(up and dn) else "turns more than once"; G.append(g)
        a=np.abs(s[i]); m=np.sort(a)[-4:].mean()+1e-300; q=len(a)//10+1; e=a[-q:].mean()/m; b=a[:q].mean()/m; E.append("levels off" if e<.12 else "still moving" if e>.25 else "slowing"); S.append("starts gently" if b<.35 else "starts at full pace" if b>.7 else "-")
        N.append("ends near nothing" if abs(y[i,-1])<.1*A[i] else "ends near its top" if y[i,-1]>.9*y[i].max() and y[i].max()>0 else "-")
        ch=np.interp(np.linspace(x[0],x[-1],3),x,y[i]); mid=(ch[1]-(ch[0]+ch[2])/2)/R[i]; B.append("bends down" if mid>.08 else "bends up" if mid<-.08 else "nearly straight" if g in("up","down") else "-")
        d2=np.abs(np.diff(s[i])); C.append("sudden change of rule" if len(d2) and np.sort(d2)[-2:].sum()>.75*d2.sum() and np.sort(d2)[-2:].sum()>.5*m else "smooth")
    return dict(goes=vote(G),bend=vote(B),end=vote(E),start=vote(S),reaches=vote(N),rule=vote(C))
def ways_of(e,G,xs,noise,most=2):
    """asked of an exact reading: what has to be done to one condition's curve to get another's? a curve can be such that two ways come to the same (a power: taller is the same as faster)"""
    from scipy.optimize import least_squares
    V=varying(e)
    if not len(V): return "nothing"
    md=with_(e,np.repeat(np.median(V,1)[:,None],G,1)); far=np.argsort(np.abs((V-np.median(V,1)[:,None])/(V.std(1)[:,None]+1e-300)).sum(0)); gs=list(dict.fromkeys(far[np.linspace(len(far)//3,len(far)-1,5).astype(int)])); f=lambda x:value(np.concatenate([x[:,None],np.zeros((len(x),0))],1),np.zeros(len(x),int),G,md); left={}
    from itertools import combinations
    ok=[]; yr=max(np.ptp(f(xs(g))) for g in gs)+1e-300
    for k in range(1,most+1):
        for S in combinations(range(4),k):
            bad=0
            for g in gs:
                x=xs(g); y=value(x[:,None],np.full(len(x),g),G,e); R=np.ptp(x)
                if not np.all(np.isfinite(y)): continue
                def r(p):
                    q=[0.,0.,0.,0.]
                    for i,v in zip(S,p): q[i]=v
                    return np.nan_to_num(np.exp(np.clip(q[0],-20,20))*f(x*np.exp(np.clip(q[1],-20,20))+q[2]*R)+q[3]*yr-y,nan=1e3,posinf=1e3,neginf=-1e3)
                z=min((least_squares(r,[s]*k,max_nfev=40).fun for s in(0.,.7,-.7)),key=lambda r:np.mean(r**2)); bad+=np.sqrt(np.mean(z**2))>max(noise,.015*np.ptp(y))
                if bad>1: break
            if bad<=1: ok.append("+".join(["height","pace","shift","offset"][i] for i in S))
        if ok: break
    return " = ".join(ok) if ok else "more than two changes"
# ---------- how much evidence there really is -----------
def places(x,k=12):
    """rows next to each other miss together: the same place in all conditions, or the same stretch"""
    u=np.unique(x)
    if len(u)<=k: return np.searchsorted(u,x)
    return np.searchsorted(np.unique(np.quantile(x,np.linspace(0,1,k+1)[1:-1])),x,side="right")
def shaky(z,L):
    """standard error of the mean of z when whole groups miss together; L: ways to group, the worst counts"""
    n=len(z); r=z-z.mean(); o=r.std()/math.sqrt(n)
    for l in L: S=np.bincount(l,r); o=max(o,math.sqrt((S**2).sum())/n)
    return o
def errors_of(r,m):
    """how large an instrument's error is, against the size of what it shows: read off rows the network did not see. -> weight of each row, or None if all are alike"""
    A=np.mean(m**2)+1e-300; b=None
    for ratio in(0,.05,.1,.2,.4,.8,1.6,3.,6.,12.,25.,60.,200.,1000.):
        v=1+ratio**2*m**2/A; c=np.mean(r**2/v); q=.5*np.mean(np.log(v*c)); 
        if b is None or q<b[0]: b=(q,ratio)
        if ratio==0: q0=q
    if q0-b[0]<.3: return None,0.
    w=1/np.sqrt(1+b[1]**2*m**2/A); w=np.maximum(w,.003*w.max()); return w/np.sqrt(np.mean(w**2)),b[1]
def luck(n,N):
    """how much smaller than usual the best of N equally good laws comes out when there are n pieces of evidence"""
    from scipy.stats import chi2
    n=max(2.,n); return float(max(1.08,(n/chi2.ppf(1/max(2,N),n))**.75))
# ---------- trust -----------
def weigh(E,pen,n,rng,B=300,groups=()):
    """E: readings x hidden rows (squared errors) -> how often each would be chosen if the rows had fallen otherwise"""
    k,m=E.shape; w=np.zeros(k); pen=np.asarray(pen); I=[[np.flatnonzero(l==g) for g in np.unique(l)] for l in groups]; I=[i for i in I if len(i)>=4]
    for b in range(B):
        j=I[b%len(I)] if I else None; i=rng.integers(m,size=m) if j is None else np.concatenate([j[q] for q in rng.integers(len(j),size=len(j))]); s=.5*n*np.log(E[:,i].mean(1)+1e-300)+pen; s=s-s.min(); a=np.exp(-s); w+=a/a.sum()
    return w/w.sum()
def wmedian(Y,w):
    i=np.argsort(Y,0); W=np.cumsum(w[i],0); j=np.argmax(W>=.5*w.sum()-1e-12,0); return Y[np.take_along_axis(i,j[None],0)[0],np.arange(Y.shape[1])]
def mix(Y,w,cap):
    """the middle of what the readings say and how far they part, each by its weight"""
    Y=np.clip(np.nan_to_num(Y,nan=cap[1],posinf=cap[1],neginf=cap[0]),*cap); m=wmedian(Y,w)*.5+.5*(w@Y)/w.sum(); return m,np.sqrt(np.maximum(0,(w@(Y-m)**2)/w.sum()))
def edge_of(z,l,n):
    """the size below which a share l of misses lies, seen from only n independent pieces of evidence"""
    from scipy.stats import t as T_
    m=len(z); q=float(np.quantile(z,min(1,l*(1+1/m)))) if m else 1.; n=max(2.,min(n,m)); return max(q,float(np.sqrt(np.mean(z**2)))*float(T_.ppf(.5+l/2,n-1))) if n<40 else q
class Trust:
    """widths learned from what had been hidden. r: signed misses, m: what was said, s: how far the readings parted, d: distance beyond the seen range (0 inside), nb: how many different places lie there, R: size of the condition's range of y; new: rows at places where nothing at all was seen; ev, G: pieces of evidence inside, conditions"""
    def __init__(t,r,m,s,d,R,new,ev,G,nb=1e9,levels=(.8,.9,.95)):
        i=(d<=0)&~new; j=d>0; o=(d<=0)&new; a=r[i]; b=None
        for ratio in(0,.02,.05,.1,.2,.4,1.,3.):
            v0=1+(ratio**2)*(m[i]**2)/(np.mean(m[i]**2)+1e-300)*10; c=np.mean(a*a/v0); q=np.mean(np.log(v0*c)); 
            if b is None or q<b[0]-.02: b=(q,ratio,c)
        t.ratio,t.c,t.m2=b[1],b[2],float(np.mean(m[i]**2)+1e-300); t.levels=levels; z=np.abs(a)/t.base(m[i],s[i]); zo=np.abs(r[o])/t.base(m[o],s[o]); t.q={l:edge_of(z,l,ev) for l in levels}; t.qn={l:max(t.q[l],edge_of(zo,l,max(3,ev/3))) if o.sum()>=3 else t.q[l] for l in levels}; t.k={}
        for l in levels:
            if j.sum()<3: t.k[l]=.5; continue
            x=np.maximum(0,np.abs(r[j])-t.q[l]*t.base(m[j],s[j]))/(R[j]*np.sqrt(d[j])+1e-300); t.k[l]=edge_of(x,l,max(3,min(2*G,nb)))
    def base(t,m,s): return np.sqrt(t.c*(1+t.ratio**2*m**2/t.m2*10)+s**2)
    def half(t,m,s,d,R,l,new=False): return np.where(np.asarray(new)&(d<=0),t.qn[l],t.q[l])*t.base(m,s)+np.where(d>0,t.k[l]*R*np.sqrt(np.maximum(d,0)),0.)
class Shared:
    """where all conditions were looked at in the same few places, they may miss the curve together there. that is common to them, but it is not a law: it is kept as an unnamed remainder, and only if it helps on hidden rows"""
    def __init__(h,x,r,first):
        """r: misses (said minus seen) of rows while hidden; first: rows hidden at random (their place was seen in other conditions)"""
        u,q,n=np.unique(x,return_inverse=True,return_counts=True); h.u=None; h.g=1.
        if len(u)>.4*len(x) or np.median(n)<3: return
        q1=q[first]; r1=r[first]; S=np.bincount(q1,r1,len(u)); N=np.bincount(q1,minlength=len(u)); o=(S[q1]-r1)/np.maximum(N[q1]-1,1); b=min([(np.mean((r1-g*o)**2),g) for g in(0,.3,.5,.7,.85,1.)]); h.g=b[1]
        if b[0]<.9*np.mean(r1**2): h.u,h.m=u,S/np.maximum(N,1); h.loo=b[1]*o
    def __call__(h,x): 
        if h.u is None: return np.zeros(len(x)),np.zeros(len(x),bool)
        i=np.clip(np.searchsorted(h.u,x),0,len(h.u)-1); j=np.clip(i-1,0,None); k=np.where(np.abs(h.u[i]-x)<np.abs(h.u[j]-x),i,j); hit=np.abs(h.u[k]-x)<1e-9*(1+np.abs(x)); return np.where(hit,h.g*h.m[k],0.),~hit
def beyond(x,c,G,seen_x,seen_c):
    """how far past what was seen in its own condition each row lies, in units of that range"""
    lo=np.array([seen_x[seen_c==g].min() if np.any(seen_c==g) else np.nan for g in range(G)]); hi=np.array([seen_x[seen_c==g].max() if np.any(seen_c==g) else np.nan for g in range(G)]); w=np.maximum(hi-lo,.1*np.ptp(seen_x)+1e-300); d=np.maximum(np.maximum(x-hi[c],lo[c]-x),0)/w[c]; return np.nan_to_num(d,nan=1.)
