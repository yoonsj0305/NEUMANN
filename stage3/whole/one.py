"""The substrate. An observation is the sum of what several causes make, and a rest. A cause is a program that can be run: a round of events, what each of them does to the observation, how long until the next.
  explain   every cause is dealt with exactly while the others are held, again and again; causes are born from the rest, cut, joined, dropped. One yardstick for all: the bits by which everything together gets shorter
A `Scene` knows the observation: what is left when some causes are taken away, and what an event would win there. Nothing here knows what kind of observation it is."""
import numpy as np,ctypes as ct,os,time
HERE=os.path.dirname(os.path.abspath(__file__)); LT=ct.CDLL(HERE+"/turn.so"); LT.turn.restype=ct.c_double; p_=lambda a:a.ctypes.data_as(ct.c_void_p)
class Cause:
    def __init__(s,S,make,lm,ls): s.S,s.make,s.lm,s.ls=S,make,np.asarray(lm,float),np.asarray(ls,float); s.kind=None; s.law=0.; s.drift=None; s.amp=None; s.pre=20; s.parts=[]; s.rule=None; s.there=None
    def copy(s): c=Cause(s.S,s.make,s.lm.copy(),s.ls.copy()); c.kind=None if s.kind is None else s.kind.copy(); c.law=s.law; c.drift=s.drift; c.amp=s.amp; c.pre=s.pre; c.parts=list(s.parts); c.rule=s.rule; c.there=s.there; return c
    @property
    def n(s): return int((s.kind>=0).sum())
def solve(Sc,c,rest,first=16.,miss=5.):
    G=np.ascontiguousarray(Sc.gain(c,rest),np.float32); lm=np.empty((c.S,Sc.n),np.float32); lm[:]=c.lm[:,None]
    if c.drift is not None: lm[0]=c.drift
    ls=np.empty((c.S,Sc.n),np.float32); ls[:]=np.asarray(c.ls,float)[:,None]
    if c.there is not None:
        for k,at,mu,sd in c.there: lm[k,at]=mu; ls[k,at]=sd
    w=None if not hasattr(Sc,"places") else Sc.places(G); t,seg,n=(Sc.t,Sc.seg,Sc.n) if w is None else (Sc.t[w],Sc.seg[w],len(w))
    if w is not None: G,lm,ls=np.ascontiguousarray(G[:,w]),np.ascontiguousarray(lm[:,w]),np.ascontiguousarray(ls[:,w])
    c.kind=np.full(Sc.n,-1,np.int8)
    if n==0: c.law=0.; return 0.
    k=np.empty(n,np.int8); l=ct.c_double(); g=LT.turn(p_(t),p_(seg),n,c.S,p_(G),p_(lm),p_(ls),ct.c_double(Sc.lr),ct.c_double(first),ct.c_double(miss),p_(k),ct.byref(l)); c.kind[slice(None) if w is None else w]=k; c.law=l.value; return g
HUMAN=True                                                                                           # may a rhythm drift? a word given by people
def law(Sc,c):
    """how long until the next, learned from what it did. A beat may drift slowly; it does so only if that is shorter"""
    i=np.flatnonzero(c.kind>=0); k=c.kind[i]; ok=Sc.seg[i[1:]]==Sc.seg[i[:-1]]; x=np.log(np.maximum(Sc.t[i[1:]]-Sc.t[i[:-1]],1e-6))
    for s in range(c.S):
        d=x[ok&(k[:-1]==s)&(k[1:]==(s+1)%c.S)]
        if len(d)<3: return False
        a=np.median(d); m=1.48*np.median(np.abs(d-a)); c.lm[s]=a; c.ls[s]=max(np.sqrt((len(d)*m*m+2*.3**2)/(len(d)+2)),.03)
        if HUMAN and c.S==1 and len(d)>20:
            from scipy.ndimage import median_filter; at=np.flatnonzero(ok); f=np.where(np.abs(x-a)<.45,x,a); f=median_filter(f,9,mode="nearest"); e=(x-f)[ok]; m2=max(np.sqrt((len(e)*(1.48*np.median(np.abs(e)))**2+2*.1**2)/(len(e)+2)),.02)
            if m2<.8*c.ls[0]: c.drift=np.interp(np.arange(Sc.n),i[:-1],f).astype(np.float32); c.ls[0]=m2
            else: c.drift=None
    return True
class State:
    """causes, the rest, and the bits of all of it"""
    def __init__(s,Sc,C=()): s.Sc=Sc; s.C=list(C); s.rest=Sc.whole(); [Sc.take(s.rest,c,1) for c in s.C]
    def copy(s): z=State.__new__(State); z.Sc=s.Sc; z.C=[c.copy() for c in s.C]; z.rest=s.Sc.dup(s.rest); return z
    def bits(s): return s.Sc.won(s.rest)+sum(c.law for c in s.C)-sum(s.Sc.price(c) for c in s.C)
    def again(s,k,times=1):
        """one cause anew, the others held"""
        c=s.C[k]; s.Sc.take(s.rest,c,-1); solve(s.Sc,c,s.rest)
        for _ in range(times):
            if c.n<4*c.S or not s.Sc.learn(c,s.rest) or not law(s.Sc,c): del s.C[k]; return False
            c.there=None if c.rule is None else c.rule(s.Sc,c,[z for z in s.C if z is not c])
            solve(s.Sc,c,s.rest)
        if c.n<4*c.S: del s.C[k]; return False
        s.Sc.take(s.rest,c,1); return True
    def sweep(s,r,times=1):
        for _ in range(times):
            for c in [s.C[j] for j in r.permutation(len(s.C))]:
                k=next((q for q,z in enumerate(s.C) if z is c),None)
                if k is not None: s.again(k)
        return s
    def born(s,c): s.C.append(c); c.kind=np.full(s.Sc.n,-1,np.int8); return s.again(len(s.C)-1,4)
def explain(Sc,propose,limit,seed=0,most=20,start=None,full=6):
    r=np.random.default_rng(seed); T=time.process_time(); cur=start or State(Sc); best=cur.bits(); stat={}; log=[(0.,round(best),len(cur.C))]; dry=0
    while time.process_time()-T<limit and dry<2500:
        z=cur.copy(); K=len(z.C); a=r.random(); m="new"
        if K and a<.12: m="drop"; k=r.integers(K); Sc.take(z.rest,z.C[k],1*-1); del z.C[k]; ok=True
        elif K and a<.27:
            m="cut"; k=int(r.integers(K)); two=Sc.cut(z.C[k],z.rest,r)
            if two is None: dry+=1; continue
            Sc.take(z.rest,z.C[k],-1); del z.C[k]; ok=all([z.born(c) for c in two])
        elif K>1 and a<.4:
            j,k=sorted(r.choice(K,2,replace=False)); m,f=("bind",Sc.bind) if hasattr(Sc,"bind") and r.random()<.5 else ("join",Sc.join); c=f(z.C[j],z.C[k],z.rest)
            if c is None: dry+=1; continue
            [Sc.take(z.rest,z.C[q],-1) for q in(j,k)]; del z.C[k]; del z.C[j]; ok=z.born(c)
        elif K>1 and a<.6:
            """what one cause could explain may be held by several wrong ones: take some out, let a new one be born there, then ask each of them back"""
            m="replace"; w=np.array([1/max(c.n,1) for c in z.C]); g=r.choice(K,int(r.integers(1,K)),replace=False,p=w/w.sum()); out=[z.C[q] for q in g]; [Sc.take(z.rest,c,-1) for c in out]; z.C=[c for q,c in enumerate(z.C) if q not in g]; c=propose(Sc,z.rest,r); ok=c is not None and z.born(c)
            if ok:
                for c in out:
                    y=z.copy()
                    if y.born(c.copy()) and y.bits()>z.bits(): z=y
        else:
            if K>=most: dry+=1; continue
            c=propose(Sc,z.rest,r); ok=c is not None and z.born(c)
        stat.setdefault(m,[0,0])[0]+=1
        if not ok: dry+=1; continue
        v=z.bits()
        if v>best-60:                                                                               # near enough: let the others move too before judging
            z.sweep(r); v=z.bits()
        if v>best+1: cur,best=z,v; stat[m][1]+=1; dry=0; log.append((round(time.process_time()-T,2),round(best),len(cur.C)))
        else: dry+=1
    for _ in range(2):
        z=cur.copy().sweep(r); v=z.bits()
        if v>best: cur,best=z,v
    return cur,dict(bits=round(best),stat=stat,log=log,cpu=round(time.process_time()-T,1))
def says(Sc,C,sweeps=2,seed=0,go_on=False):
    """learned causes, as they are, told a new stretch: each is dealt out in turn. Shapes and laws stay; only where a slow rhythm stands now is followed. go_on: the stretch begins where the last one ended -> causes, the rest"""
    r=np.random.default_rng(seed); rest=Sc.whole(); D=[c.copy() for c in C]
    for c in D:
        c.kind=np.full(Sc.n,-1,np.int8); c.amp=np.ones(Sc.n,np.float32); c.slow=c.drift is not None; c.tight=c.ls.copy()
        if c.slow: c.drift=np.full(Sc.n,c.drift[-1] if go_on else c.lm[0],np.float32); c.ls=np.maximum(c.ls,.05 if go_on else .12)
    for q in range(sweeps+1):
        for k in (np.argsort([-float(np.abs(c.make).sum()) for c in D]) if q==0 else r.permutation(len(D))):
            c=D[k]; Sc.take(rest,c,-1); solve(Sc,c,rest)
            if c.slow and c.n>5: c.drift=follow(Sc,c); c.ls=np.maximum(c.tight,.03); solve(Sc,c,rest)
            Sc.take(rest,c,1)
    return D,rest
def follow(Sc,c):
    from scipy.ndimage import median_filter
    i=np.flatnonzero(c.kind>=0); x=np.log(np.diff(Sc.t[i])); a=np.median(x); f=median_filter(np.where(np.abs(x-a)<.45,x,a),9,mode="nearest"); return np.interp(np.arange(Sc.n),i[:-1],f).astype(np.float32)
def worth(Sc,D,rest,k):
    """bits everything loses if this cause had not been there (the others stay as they are)"""
    c=D[k]; r=Sc.dup(rest); Sc.take(r,c,-1); return Sc.won(rest)-Sc.won(r)+c.law
def full(Sc,c):
    """what the law says must also have happened: events between two that are two or three waits apart"""
    i=np.flatnonzero(c.kind>=0); t=Sc.t[i]; 
    if c.S>1 or len(i)<3: return t
    m=c.lm[0] if c.drift is None else c.drift[i[:-1]]; w=np.diff(t); r=np.round(w/np.exp(m)).astype(int); more=[t[k]+w[k]*np.arange(1,r[k])/r[k] for k in range(len(w)) if 2<=r[k]<=4 and abs(np.log(w[k]/r[k])-(m if np.isscalar(m) or np.ndim(m)==0 else m[k]))<.15]; return np.sort(np.concatenate([t]+more))
def stories(Sc,propose,limit,starts=3,same=None,**k):
    """several beginnings; the shortest story is told, and of each cause how many of the others tell it too"""
    S=sorted((explain(Sc,propose,limit,seed=q,**k) for q in range(starts)),key=lambda z:-z[1]["bits"]); best=S[0][0]
    for c in best.C: c.support=float(np.mean([max([same(Sc,c,d) for d in s.C] or [0])>=.8 for s,_ in S[1:]])) if starts>1 else 1.
    return best,S
