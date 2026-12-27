"""Explaining all causes together. `World` holds the events of one observation; `Causes` is a set of machines; `grow` changes the set (a new one, one less, one cut in two, two made one) and keeps a change only if everything together gets shorter."""
import numpy as np,ctypes as ct,os,time
HERE=os.path.dirname(os.path.abspath(__file__)); LJ=ct.CDLL(HERE+"/deal.so"); LJ.deal.restype=ct.c_double; p_=lambda a:a.ctypes.data_as(ct.c_void_p)
def gmm(z,k=16,it=40,seed=0,floor=.05):
    """what the marks look like when nobody in particular made them"""
    r=np.random.default_rng(seed); n,q=z.shape; k=min(k,max(1,n//20)); m=z[r.choice(n,k,replace=False)].astype(float); v=np.tile(z.var(0)+floor**2,(k,1)); w=np.full(k,1/k)
    def lp(x): return np.log(w)[None]-.5*(((x[:,None]-m[None])**2/v[None]).sum(2)+np.log(2*np.pi*v).sum(1)[None])
    for _ in range(it): l=lp(z); a=l.max(1,keepdims=True); g=np.exp(l-a); g/=g.sum(1,keepdims=True); s=g.sum(0)+1e-6; m=(g.T@z)/s[:,None]; v=(g.T@(z**2))/s[:,None]-m**2; v=np.maximum(v,0)+floor**2; w=s/s.sum()
    def f(x): l=lp(x); a=l.max(1); return ((a+np.log(np.exp(l-a[:,None]).sum(1)))/np.log(2)).astype(np.float32)
    return f
class World:
    def __init__(s,t,seg,z,dur,lb=None,rate=None,step=None,lev=None,flo=None,tau=None):
        s.step=np.zeros((len(t),1),np.float32) if step is None else np.ascontiguousarray(step,np.float32); s.c=s.step.shape[1]; s.lev=None if lev is None else np.ascontiguousarray(lev,np.float32); s.flo,s.tau=[None if v is None else np.ascontiguousarray(v,np.float32) for v in(flo,tau)]
        s.t=np.ascontiguousarray(t,np.float64); s.seg=np.ascontiguousarray(seg,np.int32); s.z=np.ascontiguousarray(z,np.float32); s.n,s.q=s.z.shape; s.null=gmm(s.z) if lb is None else lb; s.lb=np.ascontiguousarray(s.null(s.z),np.float32); s.rate=s.n/dur if rate is None else rate; s.calls=0
    def part(s,a,b,dur): w=World(s.t[a:b],s.seg[a:b],s.z[a:b],dur,s.null,s.rate,s.step[a:b],None if s.lev is None else s.lev[a:b],s.flo,s.tau); return w
class Causes:
    """list of dicts: S, mu [S,q], sd [S,q], lm [S], ls [S], n"""
    def __init__(s,c=()): s.c=list(c)
    def copy(s): return Causes([dict(x) for x in s.c])
FLOOR=.04; WL=.5
def deal(W,C,B=24,miss=5.):
    K=len(C.c); who=np.empty(W.n,np.int8); what=np.empty(W.n,np.int8); W.calls+=1
    if not K: who[:]=-1; return 0.,who,what
    mu=np.zeros((K,2,W.q),np.float32); sd=np.ones((K,2,W.q),np.float32); lm=np.zeros((K,2),np.float32); ls=np.ones((K,2),np.float32); S=np.array([c["S"] for c in C.c],np.int32)
    for k,c in enumerate(C.c): mu[k,:c["S"]]=c["mu"]; sd[k,:c["S"]]=c["sd"]; lm[k,:c["S"]]=c["lm"]; ls[k,:c["S"]]=c["ls"]
    g=LJ.deal(p_(W.t),p_(W.seg),p_(W.z),p_(W.lb),W.n,W.q,ct.c_double(W.rate),K,p_(S),p_(mu),p_(sd),p_(lm),p_(ls),ct.c_double(miss),B,W.c,p_(W.step),p_(W.lev) if W.lev is not None else None,p_(W.flo) if W.lev is not None else None,p_(W.tau) if W.lev is not None else None,ct.c_double(WL if W.lev is not None else 0.),p_(who),p_(what)); return g,who,what
def fit(W,i,k_,S,prior=.12):
    """a machine from the events it is said to have made (i sorted, k_ their kinds)"""
    c=dict(S=S,mu=np.zeros((S,W.q)),sd=np.ones((S,W.q)),lm=np.zeros(S),ls=np.ones(S),n=len(i))
    for s in range(S):
        z=W.z[i[k_==s]]
        if len(z)<3: return None
        c["mu"][s]=np.median(z,0); c["sd"][s]=np.sqrt((len(z)*(1.48*np.median(np.abs(z-c["mu"][s]),0))**2+4*prior**2)/(len(z)+4)+FLOOR**2)
        d=W.t[i[1:]]-W.t[i[:-1]]; ok=(k_[:-1]==s)&(k_[1:]==(s+1)%S)&(W.seg[i[1:]]==W.seg[i[:-1]])&(d>0); d=np.log(d[ok]) if ok.any() else np.zeros(0)
        if len(d)<3: return None
        a=np.median(d); 
        c["lm"][s]=a; c["ls"][s]=max(np.sqrt((len(d)*(1.48*np.median(np.abs(d-a)))**2+2*.3**2)/(len(d)+2)),.03)
    return c
def cost(C,W): return sum(c["S"]*(2*W.q+2)*.5*np.log2(max(c["n"],2))*.5+c["S"]*W.q+8 for c in C.c)       # what it takes to write the machines down
def settle(W,C,it=3,B=24):
    """events dealt out, machines made anew from what they got, until it stops getting shorter -> (bits - cost, causes, who, what)"""
    best=None
    for _ in range(it+1):
        g,who,what=deal(W,C,B); D=[]
        for k,c in enumerate(C.c):
            i=np.flatnonzero(who==k); f=fit(W,i,what[i],c["S"]) if len(i)>=6 else None
            if f: f["id"]=c.get("id"); D.append(f)
        for k,c in enumerate(C.c): c["n"]=int((who==k).sum())
        v=g-cost(C,W)
        if best is None or v>best[0]+.5: best=(v,C,who,what)
        else: break
        if not D: break
        C=Causes(D)
    return best
def grow(W,propose,limit,seed=0,most=20,B=24,say=None,start=None):
    """limit: cpu seconds. propose(W,who,r) -> (events of kind 0, events of kind 1 or None) for a new machine"""
    r=np.random.default_rng(seed); T=time.process_time(); cur=start or (0.,Causes(),np.full(W.n,-1,np.int8),np.zeros(W.n,np.int8)); log=[]; tried=dict(new=0,cut=0,join=0,drop=0); kept=dict(new=0,cut=0,join=0,drop=0)
    while time.process_time()-T<limit:
        K=len(cur[1].c); a=r.random(); C=cur[1].copy()
        if K and a<.2:
            if K>=most+3: continue
            m="cut"; k=r.integers(K); i=np.flatnonzero(cur[2]==k); w=cur[3][i]; S=C.c[k]["S"]
            if len(i)<14: continue
            u=r.random()
            if S==2 and u<.5:                                                                                            # by how long it lasted
                on=np.flatnonzero((w[:-1]==0)&(w[1:]==1)); d=np.log(W.t[i[on+1]]-W.t[i[on]]+1e-9)
                if len(d)<8: continue
                h=d>np.quantile(d,r.uniform(.25,.75)); A=[np.sort(np.r_[i[on[z]],i[on[z]+1]]) for z in(h,~h)]
            else: j=r.integers(W.q); x=W.z[i,j].copy(); 
            if not(S==2 and u<.5):                                                                                       # by how it looks
                for s in range(S): x[w==s]-=np.median(x[w==s])
                if S==2: x[1:][w[1:]==1]=x[:-1][w[1:]==1]
                h=x>np.quantile(x,r.uniform(.25,.75)); A=[i[h],i[~h]]
            f=[fit(W,z,cur[3][z],S) for z in A]
            if None in f: continue
            C.c[k]=f[0]; C.c.append(f[1])
        elif K>1 and a<.3:
            m="join"; j,k=r.choice(K,2,replace=False)
            if C.c[j]["S"]!=C.c[k]["S"]: continue
            i=np.flatnonzero((cur[2]==j)|(cur[2]==k)); f=fit(W,i,cur[3][i],C.c[j]["S"])
            if f is None: continue
            C.c[j]=f; del C.c[k]
        elif K and a<.36: m="drop"; del C.c[r.integers(K)]
        else:
            if K>=most: continue
            m="new"; e=propose(W,cur[2],r)
            if e is None: continue
            i=np.concatenate([x for x in e if x is not None]); k_=np.concatenate([np.full(len(x),s) for s,x in enumerate(e) if x is not None]); o=np.argsort(i,kind="stable"); f=fit(W,i[o],k_[o],1+(e[1] is not None))
            if f is None: continue
            C.c.append(f)
        tried[m]+=1; new=settle(W,C,2,B)
        if new and new[0]>cur[0]+1: cur=new; kept[m]+=1; log.append((round(time.process_time()-T,2),round(cur[0]),len(cur[1].c),m)); say and say(log[-1])
    return cur,dict(tried=tried,kept=kept,log=log)
def stand(W,V,C,B=24):
    """machines that do not pay on experience they have not seen are taken out, the worst first; the rest is made anew from everything. W: what they were made from, V: all of it"""
    C=C.copy(); a=int(np.searchsorted(V.t,W.t[-1],"right")); L_=V.part(a,V.n,1.); out=0
    while C.c:
        g=deal(L_,C,B)[0]; h=[g-deal(L_,Causes(C.c[:k]+C.c[k+1:]),B)[0] for k in range(len(C.c))]; k=int(np.argmin(h))
        if h[k]>=6: break
        del C.c[k]; out+=1
    return settle(V,C,2,B),out
def by_pair(tol=(.05,.12,.25),free=.8):
    """a new machine from one example: an event, another that could undo it soon after, and all that look like them"""
    def f(W,who,r):
        i=int(r.choice(np.flatnonzero(who<0)) if r.random()<free and (who<0).any() else r.integers(W.n)); j=np.arange(i+1,min(W.n,i+60)); j=j[W.seg[j]==W.seg[i]]
        if W.sign[i]<=0 or not len(j): return None
        d=np.abs(W.size[j]+W.size[i]).max(1); j=j[d<=.25*np.abs(W.size[i]).max()+8]
        if not len(j): return None
        j=int(j[min(int(r.geometric(.5))-1,len(j)-1)]); e=r.choice(tol); a=np.flatnonzero((np.abs(W.size-W.size[i])<=e*np.abs(W.size[i]).max()+5).all(1)); b=np.flatnonzero((np.abs(W.size-W.size[j])<=e*np.abs(W.size[j]).max()+5).all(1)); return a,b
    return f
