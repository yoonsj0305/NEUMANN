"""The substrate. An observation is the sum of what several causes make, and a rest. A cause is a program that can be run: a round of events, what each of them does to the observation, how long until the next.
  explain   every cause is dealt with exactly while the others are held, again and again; causes are born from the rest, cut, joined, dropped. One yardstick for all: the bits by which everything together gets shorter
A `Scene` knows the observation: what is left when some causes are taken away, and what an event would win there. Nothing here knows what kind of observation it is."""
import numpy as np,ctypes as ct,os,time
HERE=os.path.dirname(os.path.abspath(__file__)); LT=ct.CDLL(HERE+"/turn.so"); LT.turn.restype=ct.c_double; p_=lambda a:a.ctypes.data_as(ct.c_void_p)
class Cause:
    def __init__(s,S,make,lm,ls): s.S,s.make,s.lm,s.ls=S,make,np.asarray(lm,float),np.asarray(ls,float); s.kind=None; s.law=0.; s.drift=None; s.amp=None
    def copy(s): c=Cause(s.S,s.make,s.lm.copy(),s.ls.copy()); c.kind=None if s.kind is None else s.kind.copy(); c.law=s.law; c.drift=s.drift; c.amp=s.amp; return c
    @property
    def n(s): return int((s.kind>=0).sum())
def solve(Sc,c,rest,first=16.,miss=5.):
    G=np.ascontiguousarray(Sc.gain(c,rest),np.float32); lm=np.empty((c.S,Sc.n),np.float32); lm[:]=c.lm[:,None]
    if c.drift is not None: lm[0]=c.drift
    k=np.empty(Sc.n,np.int8); l=ct.c_double(); g=LT.turn(p_(Sc.t),p_(Sc.seg),Sc.n,c.S,p_(G),p_(lm),p_(np.asarray(c.ls,np.float32)),ct.c_double(Sc.lr),ct.c_double(first),ct.c_double(miss),p_(k),ct.byref(l)); c.kind=k; c.law=l.value; return g
def law(Sc,c):
    """how long until the next, learned from what it did. A beat may drift slowly; it does so only if that is shorter"""
    i=np.flatnonzero(c.kind>=0); k=c.kind[i]; ok=Sc.seg[i[1:]]==Sc.seg[i[:-1]]; x=np.log(np.maximum(Sc.t[i[1:]]-Sc.t[i[:-1]],1e-6))
    for s in range(c.S):
        d=x[ok&(k[:-1]==s)&(k[1:]==(s+1)%c.S)]
        if len(d)<3: return False
        a=np.median(d); m=1.48*np.median(np.abs(d-a)); c.lm[s]=a; c.ls[s]=max(np.sqrt((len(d)*m*m+2*.3**2)/(len(d)+2)),.03)
        if c.S==1 and len(d)>20:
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
            m="join"; j,k=sorted(r.choice(K,2,replace=False)); c=Sc.join(z.C[j],z.C[k],z.rest)
            if c is None: dry+=1; continue
            [Sc.take(z.rest,z.C[q],-1) for q in(j,k)]; del z.C[k]; del z.C[j]; ok=z.born(c)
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
