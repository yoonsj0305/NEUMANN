"""One loop. What the eye finds is written as histories; the old engine says them with its programs; what they say goes back to where the events are looked for, and the whole is told again. One yardstick decides whether the new telling stays: the bits of everything, the programs paid for."""
from law import *; import one
from one import *
from law import law as lawof
class Rule:
    """a law bound to a cause: for the present telling, what to expect after every event"""
    def __init__(s,laws,near,price): s.laws,s.near,s.price=laws,near,price
    def __call__(s,Sc,c,others):
        if c.n<6*c.S: return None
        L=Life(Sc.t,c.kind,c.S,[Sc.t[z.kind==0] for z in others if z.kind is not None],Sc.seg); o=[]
        for j,i in enumerate(L.i):
            l=s.laws.get(int(L.k[j]))
            if l is None or j<L.S*2: continue
            mu,sd=l.say(L,j); o.append((int(L.k[j]),slice(max(0,i-s.near),i+s.near+1),mu,sd))
        return o
def think(Sc,st,T,near,known=None,price=5.,wrong=None,stat=None):
    """histories of the present causes -> programs. known: programs that other scenes found; tried first, and alone if they do. -> the telling with laws, if it is shorter"""
    LV=[Life(Sc.t,c.kind,c.S,[Sc.t[z.kind==0] for z in st.C if z is not c],Sc.seg) for c in st.C]; t0=time.process_time(); z=st.copy(); n=0
    if wrong is not None:
        for L in LV: L.w=L.w.copy(); [L.w.__setitem__(np.flatnonzero(L.k[:-1]==q),wrong.permutation(L.w[L.k[:-1]==q])) for q in range(L.S)]
    for c,L in zip(z.C,LV):
        laws={}; pr=0.
        for q in range(c.S):
            F=form(T,[L],q,price,only=known.get((c.S,q)) if known else None); l=lawof(T,L,q,F)
            if l: laws[q]=l; pr+=price*float(np.mean([T.costs[p[1][0]] for p in l.parts])); c.found=getattr(c,"found",{}); n+=1
        if laws: c.rule=Rule(laws,near,pr)
    if stat is not None: stat["laws"]=stat.get("laws",0)+n; stat["think"]=stat.get("think",0)+time.process_time()-t0
    return z if n else None
def one_or_two(Sc,st,T,near,r,price=5.,stat=None,wrong=None):
    """a cause whose waits follow no single length looks like several regular ones. Two that do the same thing are taken as one life; if the engine finds a law for that life and all of it is shorter so, they were one"""
    K=len(st.C); best=st; t0=time.process_time(); done=0
    for i in range(K):
        for j in range(i+1,K):
            if max(i,j)>=len(best.C) or best is not st: break
            a,b=st.C[i],st.C[j]; c=Sc.join(a,b,st.rest) if a.S==b.S else None
            if c is None: continue
            done+=1; k=np.where(a.kind>=0,a.kind,b.kind) if a.S==1 else woven(Sc,a,b); L=Life(Sc.t,k,a.S,[Sc.t[z.kind==0] for z in st.C if z is not a and z is not b],Sc.seg); laws={}; pr=0.
            if wrong is not None: L.w=L.w.copy(); [L.w.__setitem__(np.flatnonzero(L.k[:-1]==q),wrong.permutation(L.w[L.k[:-1]==q])) for q in range(L.S)]
            for q in range(a.S):
                F=form(T,[L],q,price); l=lawof(T,L,q,F)
                if l: laws[q]=l; pr+=price*float(np.mean([T.costs[p[1][0]] for p in l.parts]))
            if not laws: continue
            for q in range(a.S):                                                                      # when no state fits, any wait this life has shown
                w=L.w[(L.k[:-1]==q)&L.ok]
                if len(w)>5: c.lm[q]=np.median(w); c.ls[q]=max(np.std(w),.05)
            z=st.copy(); u,v=z.C[i],z.C[j]; [Sc.take(z.rest,y,-1) for y in(u,v)]; z.C=[y for y in z.C if y is not u and y is not v]; c.rule=Rule(laws,near,pr); c.drift=None; c.kind=k; c.there=c.rule(Sc,c,z.C); th=c.there
            c.kind=np.full(Sc.n,-1,np.int8); z.C.append(c)
            if not z.again(len(z.C)-1,3): continue
            z.sweep(r,1)
            if total(z)>total(best)+1: best=z
    if stat is not None: stat["pairs"]=stat.get("pairs",0)+done; stat["became one"]=stat.get("became one",0)+(best is not st); stat["think"]=stat.get("think",0)+time.process_time()-t0
    return best
def woven(Sc,a,b):
    k=a.kind.copy(); k[(k<0)&(b.kind>=0)]=b.kind[(k<0)&(b.kind>=0)]; return k
def total(st): return st.bits()-sum(c.rule.price for c in st.C if c.rule is not None)
def whole(Sc,propose,limit,T=None,near=8,two=True,seed=0,most=6,known=None,wrong=None,rounds=2):
    """T None: the eye alone. two False: the laws are formed but nothing goes back"""
    t0=time.process_time(); stat={}; r=np.random.default_rng(seed)
    if T is None: st,info=explain(Sc,propose,limit,seed=seed,most=most); return st,dict(bits=st.bits(),cpu=time.process_time()-t0,stat=stat)
    st,info=explain(Sc,propose,limit*.6,seed=seed,most=most); took=[]
    for q in range(rounds):
        while two and len(st.C)>1:
            y=one_or_two(Sc,st,T,near,r,stat=stat,wrong=None if wrong is None else np.random.default_rng(wrong+9+q))
            if y is st: break
            st=y
        z=think(Sc,st,T,near,known,wrong=None if wrong is None else np.random.default_rng(wrong+q),stat=stat)
        if z is None: break
        if not two: st.C=[(setattr(a,"rule",b.rule),a)[1] for a,b in zip(st.C,z.C)]; break
        old=total(st); before=[c.n for c in st.C]
        for c in z.C: c.there=None if c.rule is None else c.rule(Sc,c,[y for y in z.C if y is not c])
        z.sweep(r,2); new=total(z); took.append((round(old),round(new)))
        if new>old+1:
            st=z
            for _ in range(10):                                                                     # an event that is newly seen says where the next should be
                y=st.copy().sweep(r,1)
                if total(y)<=total(st)+1: break
                st=y
        else: break                                                                                 # the proven way stays
        left=limit*.4/rounds
        if left>.05: y,_=explain(Sc,propose,left,seed=seed+50+q,most=most,start=st); st=y if total(y)>total(st) else st
    if not two:
        left=limit*.4; keep=[c.rule for c in st.C]
        for c in st.C: c.rule=None
        st,_=explain(Sc,propose,left,seed=seed+50,most=most,start=st)
    stat["took"]=took; return st,dict(bits=total(st),cpu=time.process_time()-t0,stat=stat)
