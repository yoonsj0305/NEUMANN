"""What do all the laws that were understood have in common? Not a term and not a number: a relation that each of them obeys whatever its numbers are. Hold all quantities but one still; then the quantity and the answer stand in a relation, and the question is which plain one it is: sums of u^i w^k with i<=a, k<=1, in which coordinate u of the quantity and w of the answer. Such a relation is looked for in every law, slice by slice (no number of the law is asked for). What most laws obey is an axiom: a hypothesis about all that is still to come, with its counter-examples kept beside it.
What follows from it is not a hint where to search first but another kind of work: if every quantity stands once in the relation with the answer, all stand once in one relation together, and that one is not searched for, it is solved (one.py). Where the axiom fails, everything else is still there."""
import math,itertools,time,numpy as np
from core import value
from one import One,col,ANS,sought,plainly,numbers
BLIND=False
KINDS=(("p",1),("p",2),("e",1),("s",1),("p",3),("e",2)); ANSWERS=("1","0","2")
def null(x,W,kind,a,p):
    """how nearly do all these slices obey a relation of this kind, each with its own numbers? -> the worst of their smallest directions"""
    C=col(x,kind,p,a)[0]; C=C/(np.linalg.norm(C,axis=0)+1e-300); o=0.
    if not np.all(np.isfinite(C)): return 1.
    for w in W:
        w=w/(np.linalg.norm(w)/math.sqrt(len(w))+1e-300); A=np.c_[C,C*w[:,None]]; z=np.linalg.norm(A,axis=0); 
        if not np.all(np.isfinite(A)) or np.any(z==0): return 1.
        o=max(o,float(np.linalg.svd(A/z,compute_uv=False)[-1]))
    return o
def trivial(x,w): return np.ptp(w)<=1e-9*np.abs(w).max()
def obeys(x,W,kind,a,eps=1e-6):
    """-> the number of the coordinate with which the relation holds, or None"""
    if kind=="p":
        for p in (1.,2.,3.,4.,.5,0.,1.5): # the plain ones, known to everybody
            if null(x,W,kind,a,p)<eps: return p
        if a>1: return None
        g=np.r_[np.arange(.1,5,.35),6.,8.]; f=lambda p:null(x,W,kind,a,p)
    else: g=np.array([-4,-2,-1,-.5,-.2,.2,.5,1,2,4.])/np.std(x) if kind=="e" else np.array([.3,.6,1,1.6,2.5,4])*1.5/np.std(x); f=lambda p:null(x,W,kind,a,p)
    v=[f(p) for p in g]; i=int(np.argmin(v)); lo,hi=g[max(i-1,0)],g[min(i+1,len(g)-1)]
    for _ in range(34): # nearer and nearer
        m=lo+.382*(hi-lo); n=lo+.618*(hi-lo); lo,hi=(lo,n) if f(m)<f(n) else (m,hi)
    p=(lo+hi)/2; return float(p) if p!=0 and f(p)<eps else None
def nature(e,span,slices=5,points=26,seed=0):
    """a law: in which coordinates does each of its quantities stand in a plain relation with the answer? -> (answer's coordinate, [(kind, degree, number) or None for each]) the plainest"""
    d=len(span); g=np.random.default_rng(seed); lo,hi=np.array(span,float).T; best=None
    for w in ANSWERS:
        T=[]
        for j in range(d):
            x=np.linspace(lo[j],hi[j],points); W=[]
            for _ in range(slices*3):
                X=np.tile(lo+(hi-lo)*g.random(d),(points,1)); X[:,j]=x; y=value(X,e)
                if w!="1" and not np.all(y>0) or not np.all(np.isfinite(y)): continue
                v=ANS[w][0](y)
                if not trivial(x,v): W.append(v)
                if len(W)>=slices: break
            if len(W)<2: T.append(("p",0,1.) if len(W)==0 and np.all(np.isfinite(y)) and w=="1" else None); continue
            T.append(next(((k,a,p) for k,a in KINDS for p in [obeys(x,W,k,a)] if p is not None),None))
        c=sum(9 if t is None else {("p",1):0,("e",1):2,("s",1):2,("p",2):3}.get(t[:2],0 if t[1]==0 else 4)+(t[2] not in(1.,)) for t in T)+ANSWERS.index(w)*.5
        if best is None or c<best[0]: best=(c,w,T)
    return best[1],best[2]
def joint(e,span,w,T,seed=1):
    """does what was found slice by slice hold for the whole, all quantities at once? -> the smallest direction of the one relation in which each stands as it was found"""
    d=len(span); g=np.random.default_rng(seed); lo,hi=np.array(span,float).T; m=2*int(np.prod([(3 if k=="s" else a+1) for k,a,_ in T])); X=lo+(hi-lo)*g.random((3*m+40,d)); y=value(X,e)
    if not np.all(np.isfinite(y)) or w!="1" and not np.all(y>0): return 1.
    s=One(X/np.median(np.abs(X),0),y/np.median(np.abs(y)),1.,[k for k,_,_ in T],[p if k=="p" else p*np.median(np.abs(X[:,j])) for j,(k,_,p) in enumerate(T)],[a for _,a,_ in T],w); A=np.c_[s.B,s.w[:,None]*s.B]; z=np.linalg.norm(A,axis=0)+1e-300; return float(np.linalg.svd(A/z,compute_uv=False)[-1])
def ponder(store):
    """every law that was not yet thought about is asked for its nature -> the axioms: how many laws obey what, and who does not"""
    A=store.facts.setdefault("axioms",dict(laws={},tries={}))
    for z in store.facts.get("sayings",[]):
        for j,e in enumerate(z["laws"]):
            if z.get("one") and e and f"{z['seen']}|{j}" not in A["laws"]: A["laws"][f"{z['seen']}|{j}"]=dict(w=z["one"][0],T=z["one"][1],whole=True,by=1); continue # it was found as one
            k=f"{z['seen']}|{j}"
            if not e or k in A["laws"] or " F" in e or "span" not in z: continue
            use=sorted({int(t[1:]) for t in e.split() if t[0]=="x" and t[1:].isdigit()}); f=" ".join(f"x{use.index(int(t[1:]))}" if t[0]=="x" and t[1:].isdigit() else t for t in e.split()); sp=[z["span"][i] for i in use]
            if not use or any(h<=l for l,h in sp): continue
            w,T=nature(f,sp); whole=all(t is not None for t in T) and joint(f,sp,w,T)<1e-7; A["laws"][k]=dict(w=w,T=T,whole=bool(whole))
    return A
def believed(store):
    """-> (how often the answer stands in each coordinate, how often a quantity does, by kind and degree): over all laws that are one relation"""
    A=store.facts.get("axioms") if store else None; W={}; K={}
    for z in (A or {"laws":{}})["laws"].values():
        if not z["whole"]: continue
        W[z["w"]]=W.get(z["w"],0)+1
        for t in z["T"]:
            if t[1]: K[tuple(t[:2])]=K.get(tuple(t[:2]),0)+1
    return W,K
def relate(X,Y,sg,W,K,log=None,most=400,rounds=4):
    """supposing that the law is one relation: it is solved for. Every quantity begins in the coordinate that is the most common; where that does not tell the rows, one quantity after another may stand in another one that has been met. W,K: what is believed (how often) -> [(score, misses in scatters squared per row, formula)], the cheapest first"""
    n,d=X.shape; i=np.unique(np.linspace(0,n-1,min(n,most)).astype(int)); X,Y=X[i],Y[i]; sg=(np.broadcast_to(sg,(n,))[i]).astype(float); n=len(Y)
    if not W or d>6: return []
    sx=np.median(np.abs(X),0)+1e-300; sy=float(np.median(np.abs(Y)))+1e-300; x,y,g=X/sx,Y/sy,sg/sy; ln=.5*math.log(n); NW,NK=sum(W.values()),sum(K.values()); base=max(K,key=K.get); out=[]
    rare=lambda s:math.log(NW/W[s.ans])+sum(math.log(NK/K[(k,a)]) for k,a in zip(s.kinds,s.degs)); score=lambda s:n*(.5*s.chi() if s.chi()<1 else .5*(1+math.log(s.chi())))+ln*numbers(s)+rare(s)
    for w in sorted(W,key=W.get,reverse=True):
        if w!="1" and not np.all(y>4*g): continue
        if BLIND: # nobody says which kind is the common one: all are tried
            s=None
            for k,a in KINDS:
                if 2*(a+1+(k=="s"))**d>.5*n: continue
                u=1/(np.std(x,0)+1e-300); t=sought(x,y,g,[k]*d,[a]*d,w,[1.]*d if k=="p" else list((.5 if k=="e" else 1.5)*u)); s=t if s is None or t.f<s.f else s
                if s.chi()<1.15: break
        else: s=sought(x,y,g,[base[0]]*d,[base[1]]*d,w,log=log)
        for _ in range(rounds): # not told yet: who stands in another coordinate?
            if s.chi()<1.15 or len(K)<2: break
            C=[]
            for j in range(d):
                for k,a in sorted(K,key=K.get,reverse=True)[:5]:
                    if (k,a)==(s.kinds[j],s.degs[j]) or len(s.c)*(a+1)/(s.degs[j]+1)>.5*n: continue
                    kk=list(s.kinds); aa=list(s.degs); kk[j],aa[j]=k,a; u=1/(np.std(x[:,j])+1e-300)
                    for q in ((1.,) if k=="p" else (-1.5*u,-.5*u,.5*u,1.5*u) if k=="e" else (.7*u,1.5*u,3*u)): p=s.p.copy(); p[j]=q; t=One(x,y,g,kk,p,aa,w); t=t.flat() if s.torn() else t.start(); t.settle(6,[j] if k!="p" else ()); C.append(t)
            if not C: break
            t=min(C,key=lambda t:t.f); t=sought(x,y,g,t.kinds,t.degs,w,t.p,log) if t.f<.8*s.f else None
            if t is None or t.f>.8*s.f: break
            s=t
        if s.chi()<.85: q=math.sqrt(s.chi()); s.sg=g=g*q; s.h=s.h/q; s.f=s.f/q/q # the scatter was taken for larger than it is: a relation this stiff cannot follow it
        if s.chi()<1.6: s=plainly(s,ln)
        out.append((score(s),s))
        if s.chi()<1.2 and not s.torn(): break
    return [(v,s.chi(),s.said(sx,sy),[s.ans,[(k,a,float(p)) for k,a,p in zip(s.kinds,s.degs,s.p)]]) for v,s in sorted(out,key=lambda z:z[0])]
def first_of_all(X,Y,sg,store,log=None):
    """is this law, too, one relation? Asked only when experience says so: what it cost and how often it came true stays with the axioms -> [(score, misses, formula)]"""
    W,K=believed(store); A=store.facts.get("axioms") if store else None
    if not A or not W or not worth_it(store): return []
    t=time.process_time(); R=relate(X,Y,sg,W,K,log); store.facts["axioms"]["last"]=time.process_time()-t; return R
def came_true(store,yes,what="one relation"):
    """one more case for, or against"""
    A=store.facts.get("axioms") if store else None
    if A and "last" in A: z=A["tries"].setdefault(what,[0,0,0.]); z[0]+=1; z[1]+=bool(yes); z[2]+=A.pop("last")
def search_pays(store):
    """where the axiom fails there is still the whole search. Is it worth its price now? As long as a law found by it costs no more than eight times what a law costs altogether. What is left out is left for sleep"""
    T=store.facts["axioms"]["tries"] if store and store.facts.get("axioms") else {}; s=T.get("search after it",[0,0,0.]); r=T.get("one relation",[0,0,0.])
    return s[0]<8 or s[2]/(s[1]+1)<=8*(s[2]+r[2])/(s[1]+r[1]+1)
def worth_it(store):
    """does it pay to ask? It does as long as a law found so costs no more than one found by search"""
    z=store.facts["axioms"]["tries"].get("one relation",[0,0,0.]); D=store.facts.get("depths of tables")
    return z[0]<12 or not D or z[2]/(z[1]+1)<=sum(d[2] for d in D)/(1+sum(d[1] for d in D))
SAID={} # what it costs to say a law that is one relation: it is not made of words
def ratio(N,D):
    """N/(1+D) as one term with an amount before it. N, D: [(product, how much)]"""
    b=N[0][1]; plus=lambda L:" ".join(f"{t} {float(v)!r} *"+(" +" if i else "") for i,(t,v) in enumerate(L)); n=N[0][0]+("" if len(N)<2 else " "+" ".join(f"{t} {float(v/b)!r} * +" for t,v in N[1:])); return f"{n} {plus(D)} 1.0 + inv *",float(b)
def alike(X,dX,store):
    """if the change of every quantity is one relation, as the laws that are known are: which products of quantities may stand in it, above the line and below (there the change itself multiplies them) -> (names, values, price of each), or None"""
    W,K=believed(store); 
    if not K or X.shape[1]>6: return None
    d=X.shape[1]; n=sum(K.values()); two=K.get(("p",2),0)/n; M=[()]+[c for k in range(1,min(d,4)+1) for c in itertools.combinations(range(d),k)]; L=[(m,()) for m in M]
    if two>.01: L+=[(m,(i,)) for m in M for i in m if len(m)<4]
    if two>.01 or K.get(("p",3),0): L+=[((i,),(i,i)) for i in range(d)]
    x=X/(np.median(np.abs(X),0)+1e-300); N=[];V=[];C=[]
    for m,q in L:
        e=[f"x{i}"+(" sq" if q.count(i)==1 else " cube" if q.count(i)==2 else "") for i in m]; N.append(" ".join(z+(" *" if i else "") for i,z in enumerate(e)) or "1.0"); V.append(np.prod(np.stack([X[:,i]**(1+q.count(i)) for i in m],1),1) if m else np.ones(len(X))); C.append(.7*len(m)-(math.log(two) if q else 0.))
    return N,np.stack(V,1),np.array(C)
