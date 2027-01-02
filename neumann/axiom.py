"""What do all the laws that were understood have in common? Not a term and not a number: a relation that each of them obeys whatever its numbers are. Hold all quantities but one still; then the quantity and the answer stand in a relation, and the question is which plain one it is: sums of u^i w^k with i<=a, k<=1, in which coordinate u of the quantity and w of the answer. Such a relation is looked for in every law, slice by slice (no number of the law is asked for). What most laws obey is an axiom: a hypothesis about all that is still to come, with its counter-examples kept beside it.
What follows from it is not a hint where to search first but another kind of work: if every quantity stands once in the relation with the answer, all stand once in one relation together, and that one is not searched for, it is solved (one.py). Where the axiom fails, everything else is still there."""
import math,itertools,time,numpy as np
from core import value
from one import One,col,ANS,sought,plainly,numbers,price
BLIND=False; WITHOUT=() # only for experiments
MOST=1600 # so many rows are asked
KINDS=(("p",1),("p",2),("e",1),("s",1),("p",3),("e",2)); ANSWERS=("1","0","2","1t") # the answer itself, its logarithm, its square; 1t: the relation holds the answer and its square
def null(x,W,kind,a,p,twice=False):
    """how nearly do all these slices obey a relation of this kind, each with its own numbers? -> the worst of their smallest directions"""
    C=col(x,kind,p,a)[0]; C=C/(np.linalg.norm(C,axis=0)+1e-300); o=0.
    if not np.all(np.isfinite(C)): return 1.
    for w in W:
        w=w/(np.linalg.norm(w)/math.sqrt(len(w))+1e-300); A=np.c_[C,C*w[:,None],C*(w*w)[:,None]] if twice else np.c_[C,C*w[:,None]]; z=np.linalg.norm(A,axis=0); 
        if not np.all(np.isfinite(A)) or np.any(z==0): return 1.
        o=max(o,float(np.linalg.svd(A/z,compute_uv=False)[-1]))
    return o
def trivial(x,w): return np.ptp(w)<=1e-9*np.abs(w).max()
def obeys(x,W,kind,a,eps=1e-6,twice=False):
    """-> the number of the coordinate with which the relation holds, or None"""
    if kind=="p":
        for p in (1.,2.,3.,4.,.5,0.,1.5): # the plain ones, known to everybody
            if null(x,W,kind,a,p,twice)<eps: return p
        if a>1: return None
        g=np.r_[np.arange(.1,5,.35),6.,8.]; f=lambda p:null(x,W,kind,a,p,twice)
    else: g=np.array([-4,-2,-1,-.5,-.2,.2,.5,1,2,4.])/np.std(x) if kind=="e" else np.array([.3,.6,1,1.6,2.5,4])*1.5/np.std(x); f=lambda p:null(x,W,kind,a,p,twice)
    v=[f(p) for p in g]; i=int(np.argmin(v)); lo,hi=g[max(i-1,0)],g[min(i+1,len(g)-1)]
    for _ in range(34): # nearer and nearer
        m=lo+.382*(hi-lo); n=lo+.618*(hi-lo); lo,hi=(lo,n) if f(m)<f(n) else (m,hi)
    p=(lo+hi)/2; return float(p) if p!=0 and f(p)<eps else None
def nature(e,span,slices=5,points=26,seed=0):
    """a law: in which coordinates does each of its quantities stand in a plain relation with the answer? -> (answer's coordinate, [(kind, degree, number) or None for each]) the plainest"""
    d=len(span); g=np.random.default_rng(seed); lo,hi=np.array(span,float).T; best=None
    for w in ANSWERS:
        if best and best[0]<3: break
        T=[]
        for j in range(d):
            x=np.linspace(lo[j],hi[j],points); W=[]
            for _ in range(slices*3):
                X=np.tile(lo+(hi-lo)*g.random(d),(points,1)); X[:,j]=x; y=value(X,e)
                if w in("0","2") and not np.all(y>0) or not np.all(np.isfinite(y)): continue
                v=ANS[w.strip("t")][0](y)
                if not trivial(x,v): W.append(v)
                if len(W)>=slices: break
            if len(W)<2: T.append(("p",0,1.) if len(W)==0 and np.all(np.isfinite(y)) and w=="1" else None); continue
            T.append(next(((k,a,p) for k,a in KINDS for p in [obeys(x,W,k,a,twice=w=="1t")] if p is not None),None))
        c=sum(9 if t is None else {("p",1):0,("e",1):2,("s",1):2,("p",2):3}.get(t[:2],0 if t[1]==0 else 4)+(t[2] not in(1.,)) for t in T)+(0,.5,1.,4.)[ANSWERS.index(w)]
        if best is None or c<best[0]: best=(c,w,T)
    return best[1],best[2]
def joint(e,span,w,T,seed=1):
    """does what was found slice by slice hold for the whole, all quantities at once? -> the smallest direction of the one relation in which each stands as it was found"""
    d=len(span); g=np.random.default_rng(seed); lo,hi=np.array(span,float).T; m=(3 if w=="1t" else 2)*int(np.prod([(3 if k=="s" else a+1) for k,a,_ in T])); X=lo+(hi-lo)*g.random((3*m+40,d)); y=value(X,e)
    if not np.all(np.isfinite(y)) or w in("0","2") and not np.all(y>0): return 1.
    s=One(X/np.median(np.abs(X),0),y/np.median(np.abs(y)),1.,[k for k,_,_ in T],[p if k=="p" else p*np.median(np.abs(X[:,j])) for j,(k,_,p) in enumerate(T)],[a for _,a,_ in T],w.strip("t")); A=np.c_[tuple([s.B,s.w[:,None]*s.B]+([(s.w*s.w)[:,None]*s.B] if w=="1t" else []))]; z=np.linalg.norm(A,axis=0)+1e-300; return float(np.linalg.svd(A/z,compute_uv=False)[-1])
def ponder(store):
    """every law that was not yet thought about is asked for its nature -> the axioms: how many laws obey what, and who does not"""
    A=store.facts.setdefault("axioms",dict(laws={},tries={}))
    for z in store.facts.get("sayings",[]):
        for j,e in enumerate(z["laws"]):
            k=f"{z['seen']}|{j}"
            if e and "span" in z and " F" not in e and k not in A.setdefault("seen",[]):
                from fewer import counts; A["seen"].append(k); use=sorted({int(t[1:]) for t in e.split() if t[0]=="x" and t[1:].isdigit()}); c=counts(" ".join(f"x{use.index(int(t[1:]))}" if t[0]=="x" and t[1:].isdigit() else t for t in e.split()),[z["span"][i] for i in use]) if use and all(h>l for l,h in (z["span"][i] for i in use)) else None
                if c: F=A.setdefault("fewer",[0,0]); F[0]+=1; F[1]+=c[0]<c[1]
            if z.get("one") and e and k not in A["laws"]: A["laws"][k]=dict(w=z["one"][0],T=z["one"][1],whole=True,by=1); continue # it was found as one
            if not e or k in A["laws"] or " F" in e or "span" not in z: continue
            use=sorted({int(t[1:]) for t in e.split() if t[0]=="x" and t[1:].isdigit()}); f=" ".join(f"x{use.index(int(t[1:]))}" if t[0]=="x" and t[1:].isdigit() else t for t in e.split()); sp=[z["span"][i] for i in use]
            if not use or any(h<=l for l,h in sp): continue
            w,T=nature(f,sp); whole=all(t is not None for t in T) and joint(f,sp,w,T)<1e-7; A["laws"][k]=dict(w=w,T=T,whole=bool(whole))
    return A
def believed(store):
    """-> (how often the answer stands in each coordinate, how often a quantity does, by kind and degree): over all laws that are one relation"""
    A=store.facts.get("axioms") if store else None; W={}; K={}; sure=set(); who={}
    for i,z in (A or {"laws":{}})["laws"].items():
        if not z["whole"]: continue
        W[z["w"]]=W.get(z["w"],0)+1
        for t in z["T"]:
            if t[1]: K[tuple(t[:2])]=K.get(tuple(t[:2]),0)+1
            if t[1] and not z.get("by"): sure.add(tuple(t[:2]))
            if t[1]: who.setdefault(tuple(t[:2]),set()).add(i)
    return W,{k:n for k,n in K.items() if k in sure or len(who[k])>1} # a kind that was supposed, not seen, is believed when a second problem has confirmed it
def relate(X,Y,sg,W,K,log=None,most=MOST,rounds=4):
    """supposing that the law is one relation: it is solved for. Every quantity begins in the coordinate that is the most common; where that does not tell the rows, one quantity after another may stand in another one that has been met. W,K: what is believed (how often) -> [(score, misses in scatters squared per row, formula)], the cheapest first"""
    n,d=X.shape; i=np.unique(np.linspace(0,n-1,min(n,most)).astype(int)); X,Y=X[i],Y[i]; sg=(np.broadcast_to(sg,(n,))[i]).astype(float); n=len(Y)
    if not W or d>6: return []
    sx=np.median(np.abs(X),0)+1e-300; sy=float(np.median(np.abs(Y)))+1e-300; x,y,g=X/sx,Y/sy,sg/sy; ln=price(n,d); NW,NK=sum(W.values()),sum(K.values()); base=max(K,key=K.get); out=[]
    rare=lambda s:math.log(NW/W[s.ans+"t"*s.twice])+sum(math.log(NK/K[(k,a)]) for k,a in zip(s.kinds,s.degs)); score=lambda s:n*(.5*s.chi() if s.chi()<1 else .5*(1+math.log(s.chi())))+ln*numbers(s)+rare(s)
    for w in sorted(W,key=W.get,reverse=True):
        if w[0] in "02^" and not np.all(y>4*g) or w=="1t" and 3*(base[1]+1)**d>.45*n: continue
        tw=w=="1t"
        if BLIND: # nobody says which kind is the common one: all are tried
            s=None
            for k,a in KINDS:
                if 2*(a+1+(k=="s"))**d>.5*n: continue
                u=1/(np.std(x,0)+1e-300); t=sought(x,y,g,[k]*d,[a]*d,w.strip("t"),[1.]*d if k=="p" else list((.5 if k=="e" else 1.5)*u)); s=t if s is None or t.f<s.f else s
                if s.chi()<1.15: break
        else: s=sought(x,y,g,[base[0]]*d,[base[1]]*d,w.strip("t"),log=log,twice=tw)
        for _ in range(rounds): # not told yet: who stands in another coordinate?
            if s.chi()<1.15 or len(K)<2: break
            C=[]
            for j in range(d):
                for k,a in sorted(K,key=K.get,reverse=True)[:5]:
                    if (k,a)==(s.kinds[j],s.degs[j]) or len(s.c)*(a+1)/(s.degs[j]+1)>.5*n: continue
                    kk=list(s.kinds); aa=list(s.degs); kk[j],aa[j]=k,a; u=1/(np.std(x[:,j])+1e-300)
                    for q in ((1.,) if k=="p" else (-1.5*u,-.5*u,.5*u,1.5*u) if k=="e" else (.7*u,1.5*u,3*u)): p=s.p.copy(); p[j]=q; t=One(x,y,g,kk,p,aa,w.strip("t"),twice=tw); t=t.flat() if s.torn() else t.start(); t.settle(6,[j] if k!="p" else ()); C.append(t)
            if not C: break
            t=min(C,key=lambda t:t.f); t=sought(x,y,g,t.kinds,t.degs,w.strip("t"),t.p,log,twice=tw) if t.f<.8*s.f else None
            if t is None or t.f>.8*s.f: break
            s=t
        if s.chi()<.85: q=math.sqrt(s.chi()); s.sg=g=g*q; s.h=s.h/q; s.f=s.f/q/q # the scatter was taken for larger than it is: a relation this stiff cannot follow it
        if s.chi()<1.6: s=plainly(s,ln)
        if numbers(s)<=min(n/4,20+n/20): out.append((score(s),s)) # more numbers than that are not known by these rows, and with so many any curve can be followed
        if s.chi()<1.2 and not s.torn(): break
    return [(v,s.chi(),s.said(sx,sy),[s.ans+"t"*s.twice,[(k,a,float(p)) for k,a,p in zip(s.kinds,s.degs,s.p)]]) for v,s in sorted(out,key=lambda z:z[0])]
def wider(store):
    """a language a little wider than what has come true so far: each kind, and each place of the answer, that was never met counts as met once"""
    W,K=believed(store); return {**{w:1 for w in ANSWERS},**W},{**{k:1 for k in KINDS[:4]},**K}
ASKED=("one relation","fewer quantities","behind a veil","a wider relation")
def first_of_all(X,Y,sg,store,log=None,how=0,surely=False):
    """is this law, too, one relation? Asked only when experience says so: what it cost and how often it came true stays with the axioms. how: 0 in the coordinates that are believed; 1 after it was asked how many quantities count at all (fewer.py); 2 as one relation between the quantities and something inner, of which the answer is the outward look (veil.py); 3 in a language a little wider than what came true so far: what comes true there is an axiom's next kind -> [(score, misses, formula, coordinates)]"""
    W,K=believed(store); A=store.facts.get("axioms") if store else None
    if how in WITHOUT or not A or not W or not(surely or worth_it(store,ASKED[how])): return []
    t=time.process_time()
    if how==1:
        if not A.get("fewer",[0,0])[1]: return [] # no law it knows has such a symmetry
        from fewer import lesser
        def solve(x,y,g,log=None):
            R=relate(x,y,g,W,K,log)
            if x.shape[1]>1 and not(R and R[0][1]<1.3): from veil import behind; R=R+behind(x,y,g,*wider(store),log)
            if not(R and min(z[1] for z in R)<1.3): R=R+relate(x,y,g,*wider(store),log)
            return sorted(R,key=lambda z:(z[1]>1.3,z[0]))
        R=[z[:3]+(", ".join(z[3]) or "nothing but one product",) for z in lesser(X,Y,sg,solve,log)]
    elif how==2: from veil import behind; R=[z[:3]+(z[3][1],) for z in behind(X,Y,sg,*wider(store),log)]
    else: R=relate(X,Y,sg,*(wider(store) if how else (W,K)),log)
    A["last"]=(ASKED[how],time.process_time()-t); return R
def said_at(X,Y,e,sg):
    """the price of a law on its rows: what it misses, and its numbers"""
    from rough import own
    p=value(X,e); f=float(np.mean(((p-Y)/sg)**2)) if np.all(np.isfinite(p)) else np.inf; n=min(MOST,len(Y)); return n*(.5*f if f<1 else .5*(1+math.log(f)) if f<1e9 else np.inf)+price(n,X.shape[1])*max(own(e)-1,0)
def again(X,Y,sg,store):
    """rows that were met before, asked in every way that is known now -> (price, formula, coordinates) of the plainest that tells them, or None"""
    from rough import left,fit; o=[]
    for how in range(len(ASKED)):
        for _,_,e,T in first_of_all(X,Y,np.full(len(Y),float(sg)),store,None,how,True)[:2]:
            e=fit(X,Y,e,30)[1]; p=value(X,e)
            if np.all(np.isfinite(p)) and np.mean((p-Y)**2)<1.35*sg*sg and left(X,Y,e)<.045: o.append((said_at(X,Y,e,sg),e,T)); break
    store.facts["axioms"].pop("last",None); return min(o,key=lambda z:z[0]) if o else None
def of_few(X,Y,store,crossed,log=None):
    """so few rows that no look can say how much they scatter. Every way that is known is asked, first as if they scattered as it seems, then as if more; what foretells the rows it has not seen is taken -> (share of the spread it misses there, formula, is it a law, how much it misses, coordinates), or None"""
    from rough import fit,own; from apart import first
    if not store or not store.facts.get("axioms") or not believed(store)[0] or X.shape[1]>6: return None
    n,d=X.shape; s=float(np.std(Y)); O=[]
    try: g=first(X,Y)[2]
    except Exception: g=.01*s
    for sg in dict.fromkeys((max(g,1e-4*s),.01*s,.03*s)):
        for how in range(len(ASKED)):
            for _,_,e,T in first_of_all(X,Y,np.full(n,sg),store,log,how,True)[:2]:
                e=fit(X,Y,e,40)[1]; p=value(X,e); k=own(e)
                if not np.all(np.isfinite(p)) or k>n/3: continue
                c=float(np.mean((p-Y)**2))/s**2; v=crossed(lambda a:(lambda q:lambda z:value(z,q))(fit(X[a],Y[a],e,60)[1]),X,Y); O.append((v*(1+k/n),len(O),v,e,k,c,T)); break
            if O and min(O)[2]<2.2*min(O)[5] and min(O)[4]<d+5: break
        if O and min(O)[2]<2.2*min(O)[5]: break
    store.facts["axioms"].pop("last",None)
    if not O: return None
    _,_,v,e,k,c,T=min(O); return v,e,bool(v<2.2*c and k<=n/4 and v<.02),c,T
def came_true(store,yes,what=None):
    """one more case for, or against"""
    A=store.facts.get("axioms") if store else None
    if A and "last" in A: w,c=A.pop("last"); z=A["tries"].setdefault(what or w,[0,0,0.]); z[0]+=1; z[1]+=bool(yes); z[2]+=c
def search_pays(store):
    """where the axiom fails there is still the whole search. Is it worth its price now? As long as a law found by it costs no more than eight times what a law costs altogether. What is left out is left for sleep"""
    T=store.facts["axioms"]["tries"] if store and store.facts.get("axioms") else {}; s=T.get("search after it",[0,0,0.]); r=[sum(T.get(k,[0,0,0.])[i] for k in ASKED) for i in range(3)]
    return s[0]<8 or s[2]/(s[1]+1)<=8*(s[2]+r[2])/(s[1]+r[1]+1)
def again_pays(store):
    """is it worth asking known laws again? As long as one that is said better costs no more than three times what a law costs altogether"""
    T=store.facts["axioms"]["tries"]; z=T.get("what was known, said again",[0,0,0.]); r=[sum(T.get(k,[0,0,0.])[i] for k in(*ASKED,"search after it")) for i in range(3)]; D=store.facts.get("depths of tables") or []; return z[0]<12 or z[2]/(z[1]+1)<=3*(r[2]+sum(d[2] for d in D))/(r[1]+sum(d[1] for d in D)+1)
def worth_it(store,what="one relation"):
    """does it pay to ask? It does as long as a law found so costs no more than one found by search"""
    z=store.facts["axioms"]["tries"].get(what,[0,0,0.]); D=store.facts.get("depths of tables")
    T=store.facts["axioms"]["tries"]; r=[sum(T.get(k,[0,0,0.])[i] for k in(*ASKED,"search after it")) for i in range(3)]
    return z[0]<12 or not D or z[2]/(z[1]+1)<=sum(d[2] for d in D)/(1+sum(d[1] for d in D)) or z[2]/z[0]<=r[2]/(r[1]+1) # nor is a question ever closed that costs less than one law does: in another field it may be the one that counts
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
        e=[f"x{i}"+(" sq" if q.count(i)==1 else " cube" if q.count(i)==2 else "") for i in m]; N.append(" ".join(z+(" *" if i else "") for i,z in enumerate(e)) or "1.0"); V.append(np.prod(np.stack([X[:,i]**(1+q.count(i)) for i in m],1),1) if m else np.ones(len(X))); C.append(.7*len(m)-(math.log(max(two,.5/n)) if q else 0.))
    return N,np.stack(V,1),np.array(C)
def creed(store):
    """the axioms as they stand: what each says, in how many laws it was seen to hold, where it failed, over what range, and what it has foretold since -> lines. Seen in a law: a consequence of that law, checked slice by slice. That the next law will obey it is a supposition, and stays one"""
    A=(store.facts.get("axioms") or {}) if store else {}; L=A.get("laws",{}); T=A.get("tries",{}); W,K=believed(store); o=[]
    if not L: return o
    yes=sum(z["whole"] for z in L.values()); first=sum(z["whole"] and not z.get("by") for z in L.values()); S={z["seen"]:z for z in store.facts.get("sayings",[])}; r=[math.log10(h/l) for k,z in L.items() if z["whole"] for l,h in (S.get(k.split("|")[0],{}).get("span") or []) if l>0]
    o.append(f"AXIOM: hold all quantities but one still, and that one and the answer stand in one plain relation; all together they make one relation. Holds in {yes} laws of {len(L)} ({first} of them were found without supposing it), fails in {len(L)-yes}; quantities ranged over {np.median(r) if r else 0:.1f} powers of ten")
    name={"p":"a power of it","e":"its exponential","s":"its sine and cosine"}
    for (k,a),n in sorted(K.items(),key=lambda z:-z[1]): o.append(f"  a quantity stands in it as {name[k]}{'' if a==1 else ', up to the '+str(a)+'nd power of that' if a==2 else f', up to power {a}'}: {n} times -- {'firm' if n>=20 else 'a supposition from few cases'}")
    for w,n in sorted(W.items(),key=lambda z:-z[1]): o.append(f"  the answer stands in it as {dict([('1','itself'),('0','its logarithm'),('2','its square'),('1t','itself and its square')]).get(w,w)}: {n} times")
    if A.get("fewer"): o.append(f"INVARIANTS: in {A['fewer'][1]} of {A['fewer'][0]} laws some quantities can be stretched together and nothing else changes: fewer quantities count than were measured")
    for k,(n,c,t) in T.items(): o.append(f"  supposed beforehand ({k}): {n} times, came true {c} times, {t:.0f} CPU s")
    for f,z in list(A.get("inner",{}).items())[-8:]: o.append(f"  an inner quantity nobody measured, in {f}: {z}")
    return o
