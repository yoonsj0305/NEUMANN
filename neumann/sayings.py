"""How laws are usually said. Every law that was understood is taken to pieces: sums into terms, terms into what is said of one quantity or of two that cannot be told apart. The pieces are counted, and with them the language itself is learned:
  held still   a law of five quantities is, for whoever holds four of them still, a law of one: so a table of physics also teaches what may stand in a record of nerves
  plain cores  what is said of a product, a share or a square is something said of one thing, and that thing: the two are counted apart, and can meet again in ways never seen
  worth        how much a piece costs to say (its surprise) decides between laws that retell scattered numbers equally well, and what is tried first"""
import math,itertools,functools,ast,numpy as np
from core import value,tree
lit=functools.lru_cache(None)(ast.literal_eval)
R=lambda v:float(f"{v:.9g}")
W=lambda p:int(round(p)) if abs(p-round(p))<1e-6 else R(p) # a power, whole where it is whole
# ---------------------------------------------------------------- one form for everything: a sum is {product: number}, a product is a sorted tuple of (thing, power), a thing is a quantity or (word, sum)
def _s(d): return tuple(sorted(((m,R(c)) for m,c in d.items()),key=repr))
def add(a,b,k=1.):
    o=dict(a); top=max([abs(v) for v in list(a.values())+list(b.values())]+[1e-300])
    for m,c in b.items(): o[m]=o.get(m,0.)+k*c
    return {m:c for m,c in o.items() if abs(c)>1e-9*top or len(o)==1}
def times1(m,n):
    d=dict(m)
    for b,p in n: d[b]="p" if isinstance(p,str) or isinstance(d.get(b),str) else d.get(b,0)+p
    return tuple(sorted(((b,p if isinstance(p,str) else W(p)) for b,p in d.items() if isinstance(p,str) or abs(p)>1e-6),key=repr))
def mul(a,b):
    if len(a)*len(b)>60: raise ValueError
    o={}
    for m,c in a.items():
        for n,k in b.items(): q=times1(m,n); o[q]=o.get(q,0.)+c*k
    top=max(abs(v) for v in o.values()); return {m:c for m,c in o.items() if abs(c)>1e-9*top} or {():0.}
def power(a,p):
    if len(a)==1: (m,c),=a.items(); return {tuple((b,W(q*p)) for b,q in m):(abs(c)**p*(1 if c>0 or p%2==0 else -1) if c or p>0 else math.inf)}
    if p in(2,3): r=mul(a,a); return r if p==2 else mul(r,a)
    k=a.get((),None) or max(a.values(),key=abs); return {((("S",_s({m:c/k for m,c in a.items()})),W(p)),):abs(k)**p*(1 if k>0 or p%2==0 else -1)}
def word(w,a):
    if set(a)=={()}: v=float(value(np.zeros((1,1)),f"{a[()]!r} {w}")[0]); return {():v}
    if w=="exp": k=a.get((),0.); return {((("exp",_s({m:c for m,c in a.items() if m!=()})),1),):math.exp(k)}
    if w=="tanh": return add({():1.},power(add({():1.},word("exp",{m:2*c for m,c in a.items()})),-1),-2.)
    if w=="log" and len(a)==1: (m,c),=a.items(); o={((("log",_s({((b,1),):1.})),1),):float(p) for b,p in m}; return add(o,{():math.log(abs(c))}) if abs(abs(c)-1)>1e-12 else o
    if w in("sin","cos"):
        k=a.get((),0.); q=k/(math.pi/2); b={m:c for m,c in a.items() if m!=()}; s=1.
        if abs(q-round(q))<1e-6: j=(round(q)+(0 if w=="cos" else -1))%4; b=b; w,s=[("cos",1.),("sin",-1.),("cos",-1.),("sin",1.)][j]; a=b
        c0=a[min(a,key=repr)] if () not in a else 1.
        if c0<0: a={m:-c for m,c in a.items()}; s=s*(-1 if w=="sin" else 1)
        return {(((w,_s(a)),1),):s}
    return {(((w,_s(a)),1),):1.}
def summed(e):
    """a formula as a sum of products"""
    def go(n):
        if isinstance(n,float): return {():n}
        if isinstance(n,str): return {((n,1),):1.}
        o=n[0]
        if o=="+": return add(go(n[1]),go(n[2]))
        if o=="*": return mul(go(n[1]),go(n[2]))
        if o=="/": return mul(go(n[1]),power(go(n[2]),-1))
        if o=="^":
            if isinstance(n[2],float): p=n[2]; return power(go(n[1]),int(p) if p==round(p) else p)
            return word("exp",mul(word("log",go(n[1])),go(n[2])))
        if o in("sq","cube","sqrt","inv"): return power(go(n[1]),dict(sq=2,cube=3,sqrt=.5,inv=-1)[o])
        if o=="abs": return go(n[1])
        if o[0]=="F": raise ValueError
        return word(o,go(n[1]))
    return lowered(go(tree(e)))
def lowered(a):
    """x^2/(1+kx) is x/k less x/k/(1+kx): what stands above is brought down until nothing plain can be split off"""
    for _ in range(8):
        hit=False
        for m,c in list(a.items()):
            S=[(b,p) for b,p in m if b[0]=="S" and p==-1]
            for b,_ in S:
                T={q:k for q,k in b[1]}; lead=[q for q in T if q!=() and all(z[0]!="S" for z,_ in q)]
                if () not in T or len(lead)!=1 or len(T)!=2: continue
                n=times1(tuple(z for z in m if z[0]!=b),tuple((z,-p) for z,p in lead[0]))
                if any(p<0 for _,p in n) or not any(not isinstance(z,tuple) for z,_ in n): continue # nothing plain would be left over
                k=T[lead[0]]; a={q:v for q,v in a.items() if q!=m}; a=add(a,{n:c/k}); a=add(a,{times1(n,((b,-1),)):-c/k}); hit=True; break
            if hit: break
        if not hit: break
    return a
def who(t): # quantities in a thing or product
    if isinstance(t,str): return {t} if t[0]=="x" else set()
    if isinstance(t,tuple): return set().union(*[who(q) for q in t]) if t else set()
    return set()
def pieces(m):
    """a product, taken apart into what has no quantity in common -> [piece]"""
    G=[]
    for z in m:
        w=who(z[0]); near=[g for g in G if g[0]&w]; G=[g for g in G if not(g[0]&w)]; G.append((set.union(w,*[g[0] for g in near]),sum([g[1] for g in near],[])+[z]))
    return [tuple(sorted(g[1],key=repr)) for g in G]
def blank(p):
    """the piece without its own numbers: plain ones stay, others only keep their sign; quantities by the order they come in -> (piece, which quantity is which)"""
    names={}
    def nm(x): return names.setdefault(x,f"x{len(names)}")
    def n_(c): return c if abs(c-1)<1e-6 or abs(c+1)<1e-6 and False else ("+" if c>0 else "-")
    def go(b):
        if isinstance(b,str): return nm(b)
        w,a=b; o=[]
        for m,c in a: o.append((prod(m),1.0 if m==() and w=="S" else n_(c)))
        return (w,tuple(o))
    def prod(m): return tuple((go(b),e_(p)) for b,p in m)
    def e_(p): return p if abs(2*p-round(2*p))<1e-6 and abs(p)<7 else "p"
    o=[]
    for order in itertools.permutations(sorted(who(p),key=lambda v:int(v[1:]))) if len(who(p))<3 else [()]: # of the ways to name them always the same one
        names={v:f"x{i}" for i,v in enumerate(order)}; o.append((prod(tuple(p)),list(order)))
    q,n=min(o,key=lambda z:repr(z[0])); return again(q),n
def again(p): # sums and products in their usual order, after the names have changed
    def s_(b): return b if isinstance(b,str) else (b[0],tuple(sorted(((again(m),c) for m,c in b[1]),key=repr)))
    return tuple(sorted(((s_(b),e) for b,e in p),key=repr))
def loose(p): # numbers of its own
    return sum(1 for z in repr(p).replace("(","").replace(")","").split(",") if z.strip() in("'+'","'-'","'p'"))
def still(e,X=None):
    """the law as those see it who hold all but one or two quantities still -> formulas"""
    t=e.split(); V=sorted({z for z in t if z[0]=="x" and z[1:].isdigit()},key=lambda z:int(z[1:])); size={v:float(X[int(v[1:])]) if X is not None else 1. for v in V}; o=[(tuple(V),e)]
    for k in(1,2):
        for keep in itertools.combinations(V,k):
            if len(keep)<len(V): o.append((keep," ".join(z if z not in size or z in keep else repr(size[z]*1.0371) for z in t)))
    return o
def taught(e,size=None,held=True):
    """what this law teaches: which pieces it is made of, as it stands and with quantities held still -> {piece: 1}"""
    o={}
    for keep,q in still(e,size) if held else [((),e)]:
        try: a=summed(q)
        except (ValueError,OverflowError,ZeroDivisionError,TypeError,RecursionError): continue
        if len(a)>12: continue
        for m,c in a.items():
            if not np.isfinite(c): continue
            for p in pieces(m) or [()]:
                b,n=blank(p)
                if len(n)<3 and loose(b)<3 and "'p'" not in repr(b): o[b]=1
    return o
def bulk(p): # how much there is to say, before anything is known
    if isinstance(p,(int,float)): return .7*max(abs(p)-1,0)+(.8 if p<0 else 0)+(.9 if p!=round(p) else 0)
    if isinstance(p,str): return 1. if p[0]=="x" else 1.
    if p==(): return .6
    if isinstance(p,tuple) and isinstance(p[0],str) and p[0] in("S","exp","sin","cos","log"): return (1.6 if p[0]!="S" else .8)+sum((bulk(m) if m else .3)+(bulk(c) if isinstance(c,str) else 0) for m,c in p[1])
    return sum(bulk(b)+bulk(e) for b,e in p)
PLAIN={():1.,(("x0",1),):1.,(("x0",2),):1.,(("x0",3),):1.}
class Tongue:
    """what may be said, and what it costs to say"""
    def __init__(s,counts=None,odd=0.): s.odd=odd; s.n=dict(counts or {}); s.N=sum(s.n.values())+4.; s.memo={}
    def cost(s,p):
        if p not in s.memo: a=math.exp(-1.3*bulk(p)); s.memo[p]=-math.log(.5*(s.n.get(p,0)+4*a)/s.N+.5*a+1e-300) # half of what it expects is what one expects who has met nothing: however much it learns, nothing that was plain becomes odd by more than that
        return s.memo[p]
    def known(s,k): return sorted([p for p in s.n if len(who(p))==k],key=s.cost)
def learned(store,change=False):
    """the language as all laws in the store teach it (each law counts once for each piece); made anew when there are new laws"""
    S=store.facts.get("sayings",[]); H={z["seen"] for z in S}; L=[l for D in store.laws.values() for l in D if l["on"] and l["seen"][0] not in H]; key=(len(L),len(S)); q=getattr(store,"tongue",None)
    if q and q[0]==key: return q[1+change]
    n={}
    for l in L:
        for p in l.setdefault("teaches",None) or []: n[lit(p)]=n.get(lit(p),0)+1
        if l["teaches"] is None:
            o=taught(l["e"],l["size"]); l["teaches"]=[repr(p) for p in o]
            for p in o: n[p]=n.get(p,0)+1
    c={}
    for z in S:
        for p in z["teaches"]: p=lit(p); c[p]=c.get(p,0)+1
    for a,b in ((n,dict(c)),(c,dict(n))): [a.__setitem__(p,a.get(p,0)+.3*v) for p,v in b.items()] # what is said of tables tells a little of what is said of changes, and the other way round
    a,b=Tongue(n),Tongue(c); b.odd=max([sum(sum(b.cost(lit(p)) for p in t) for t in z["terms"]) for z in S if z.get("terms")],default=0.) # the oddest thing that was ever law
    store.tongue=(key,a,b); return store.tongue[1+change]
def heard(store,laws,frm,refuted=(),table=0,X=None,one=None):
    """X: where they were seen, so that their forms can be laid on other things (met.py). laws that were understood teach how laws are said. Those of changes stand each in the place of its quantity; the law of a table of so many quantities stands after them, whose own laws nobody asked for"""
    laws=[None]*table+list(laws)
    S=store.facts.setdefault("sayings",[]); S[:]=[z for z in S if z["seen"]!=frm]; first={}
    for z in S:
        for p in z["teaches"]: first.setdefault(p,z)
    A=[]
    for e in laws:
        if not e: A.append((None,[])); continue
        try: T=[[repr(blank(p)[0]) for p in pieces(m) or [()]] for m in summed(e)]
        except Exception: continue
        A.append((e,T) if len(T)<12 else (e,[]) if one else (None,[])) # a law that is one relation need not be made of words
    if not any(e for e,_ in A): return
    if X is not None:
        from met import keep
        for e,_ in A: e and keep(store,e,X,frm)
    P={p for _,T in A for t in T for p in t if loose(lit(p))<3}
    if table: P|={repr(p) for p in taught(A[-1][0])} # a law of five quantities is a law of one for whoever holds four of them still
    P=sorted(P); L=[first[p] for p in P if p in first and lit(p) not in PLAIN] # which earlier discoveries gave it a word
    S.append(dict(seen=frm,teaches=P,terms=[t for _,T in A for t in T],laws=[e for e,_ in A],whole=all(e for e,_ in A[table:]),table=table,depth=1+max([z.get("depth",0) for z in L],default=0),owes=sorted({z["seen"] for z in L}),refuted=[[[f"{t} {float(b)!r} *" for t,b in c] for c in r] for r in refuted][:3],**({} if X is None else dict(span=[[float(a),float(b)] for a,b in np.quantile(X,[.02,.98],0).T])),**(dict(one=one) if one else {})))
# ---------------------------------------------------------------- from pieces back to formulas
def pw(e,p):
    a=abs(p); q=e if a==1 else f"{e} sq" if a==2 else f"{e} cube" if a==3 else f"{e} sq sq" if a==4 else f"{e} sq sq {e} *" if a==5 else f"{e} cube sq" if a==6 else f"{e} abs sqrt" if a==.5 else f"{e} abs {float(a)!r} ^"; return q+" inv" if p<0 else q
def filled(p,cols,names,fine=1):
    """a piece with numbers put in: such that what they stand before is about one somewhere in the rows -> [(formula, values)]"""
    def product(m):
        o=[("",1.)]
        for b,e in m:
            B=[(names[int(b[1:])],cols[int(b[1:])])] if isinstance(b,str) else thing(b); N=[]
            if e=="p": o=[((t+" " if t else "")+f"{u} abs {q!r} ^"+(" *" if t else ""),v*np.abs(w)**q) for t,v in o for u,w in B for q in(.33,.67,1.4,2.5)][:120]; continue
            for t,v in o:
                for u,w in B:
                    with np.errstate(all="ignore"): z=(np.abs(w)**e if e!=round(e) else w**int(e) if e>0 else 1/w**int(-e))
                    N.append(((t+" " if t else "")+pw(u,e)+(" *" if t else ""),v*z))
            o=N[:120]
        return o
    def thing(b):
        w,a=b; o=[("",0.)]; one=fine if len(a)<3 else 1
        for m,c in a:
            if m==(): T=[("1.0",1.)] if c==1. else [(repr(q),q) for q in ((.8,-.8,2.3,-2.3) if w in("sin","cos") else (1.,-1.))]
            else:
                T=[]
                for t,v in product(m):
                    if isinstance(c,float): T.append((t,v)); continue
                    v_=np.abs(v[np.isfinite(v)]) if isinstance(v,np.ndarray) else np.array([1.])
                    if not len(v_): continue
                    s=1. if c=="+" else -1.; big=float(np.max(v_))+1e-300
                    if "exp" in t: K=[1/max(float(np.quantile(v_,q)),1e-300) for q in(.05,.25,.5,.75,.95)]
                    elif w=="exp": K=[q/(float(np.std(v))+1e-3*big+1e-300) for q in((.3,1.,3.,8.) if one<2 else np.geomspace(.1,20,16))]+([1/max(float(np.quantile(v_,.2)),1e-300)] if np.quantile(v_,.2)<.02*big else [])
                    elif w in("sin","cos"): K=[1.]+[q/big for q in((1.5,3.,6.,12.) if one<2 else np.r_[.7:80:.8])]
                    elif s<0: K=[q/big for q in ((.3,.7,.9) if one<2 else (.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,.98))]
                    else: low=float(np.quantile(v_,.04))+1e-300; top=max(40./big,min(3./low,1e5/big)); K=list(np.geomspace(.3/big,top,(5 if top<=41./big else min(9,3+int(np.log2(top*big/.3)/1.6)))*one)) # it may matter anywhere in the range that was seen
                    T+=[(f"{t} {float(s*k)!r} *",s*k*v) for k in K]
            o=[(f"{t} {u} +" if t else u,v+x) for t,v in o for u,x in T][:160]
        if w=="S": return o
        with np.errstate(all="ignore"): return [(f"{t} abs log" if w=="log" else f"{t} {w}",np.log(np.abs(v)+1e-300) if w=="log" else getattr(np,w)(np.clip(v,-700,700) if w=="exp" else v)) for t,v in o]
    return product(p)
def swap(p,to):
    """the same thing said of something else: every quantity in a piece replaced -> piece"""
    def b_(b): return to if b=="x0" else b if isinstance(b,str) else (b[0],tuple((m_(m),c) for m,c in b[1]))
    def m_(m):
        o=()
        for b,e in m: o=times1(o,tuple((z,q*e) for z,q in to) if b=="x0" and not isinstance(e,str) else ((to[0][0],e),) if b=="x0" else ((b_(b),e),))
        return o
    return again(m_(p))
@functools.lru_cache(None)
def small(most=44):
    """every small tree that the alphabet allows, the smallest first: what can be imagined of one thing before anything was ever met"""
    X=(("x0",1),); Q=[X,(("x0",2),),(("x0",3),)]; o={}
    for deep in range(2):
        N=[]
        for m in Q:
            for w,cs in (("S","+-"),("exp","+-"),("sin","+1"),("cos","+1"),("log","1")):
                for c in cs:
                    b=(w,((m,1. if c=="1" else c),)+(((( ),1.),) if w=="S" else ()))
                    if c=="1" and m!=X: continue # a number of its own costs little; a fixed one is only plain where the thing is
                    for e in ((-1,-2) if w=="S" else (1,-1) if w=="log" else (1,2) if w in("sin","cos") else (1,)): N+=[((b,e),)]+([times1(X,((b,e),))]+([times1(m,((b,e),))] if m!=X else []) if m[0][0]=="x0" else [])
        for n in N: n=again(n); o.setdefault(n,bulk(n))
        Q=[(z,) for n in N for z in n if len(n)==1 and z[1]==1 and not isinstance(z[0],str) and z[0][0] in("exp","sin","cos","log")]; Q=[tuple(q) for q in dict.fromkeys(Q) if bulk(again(q))<4.2]
    for e in (-1,-2,.5,4,5): o.setdefault((("x0",e),),bulk((("x0",e),)))
    return tuple(sorted(o,key=lambda p:(o[p],repr(p)))[:most])
def grown(tongue,d,most=26):
    """what was said of one thing may be said of its square, of a product, of a sum; and what was said may be turned over or squared. Nothing of this was ever met: it costs more, and is tried when what is known does not do"""
    o={}; U=[p for p in tongue.known(1) if any(not isinstance(b,str) for b,_ in p)][:most]; U+=[p for p in small() if p not in tongue.n]; [o.setdefault(p,tongue.cost(p)) for p in U if p not in tongue.n]
    for p in U:
        c=tongue.cost(p)
        if any(b[0] in("S","log") for b,_ in p if not isinstance(b,str)):
            for q in (2,3,4,5): z=swap(p,(("x0",q),)); o.setdefault(z,c+1.5+.5*q)
        elif len(p)==1 and "+" not in repr(p) and "-'" not in repr(p): [o.setdefault(swap(p,(("x0",q),)),c+1.+q) for q in (2,3)]
        if d>1:
            for z in ((("x0",1),("x1",1)),(("x0",1),("x1",-1))): o.setdefault(swap(p,z),c+3.)
            def also(b): # a second quantity beside the first one
                if isinstance(b,str): return b
                a=b[1]; k=[(m,c_) for m,c_ in a if m==(("x0",1),) and isinstance(c_,str)]; return (b[0],tuple(sorted(tuple((tuple((also(z),e) for z,e in m),c_) for m,c_ in a)+tuple(((("x1",1),),g) for m,c_ in k for g in [sg]),key=repr)))
            for sg in "+-":
                z=again(tuple((also(b),e) for b,e in p))
                if z!=p: o.setdefault(z,c+3.)
        if len(p)==1 and p[0][1] in(1,-1) and p[0][0][0] in("sin","cos","exp","log"): o.setdefault(((p[0][0],2),),c+2.); o.setdefault(((p[0][0],-p[0][1]),),c+2.)
    return [(c,p) for p,c in o.items() if p not in tongue.n]
def phrases(X,T,Y,total=1500,each=3):
    """terms (pieces said of quantities) with numbers put in. A number of its own is not guessed: the term is tried with many, and those are kept with which it tells most of what plain terms leave of the changes Y -> for each term [(formula, values, how many numbers of its own)]"""
    n=len(X); d=X.shape[1]; H={}; o=[]; N=0; i=np.unique(np.linspace(0,n-1,min(n,700)).astype(int)); Z=X[i]/(np.abs(X).max(0)+1e-300); P=np.c_[np.ones(len(i)),Z,np.stack([Z[:,a]*Z[:,b] for a in range(d) for b in range(a,d)],1)]; Q=np.linalg.svd(np.nan_to_num(P/np.linalg.norm(P,axis=0),posinf=0.,neginf=0.),full_matrices=False)[0]; Y=Y[i]; s_=np.median(np.abs(Y),0)*4+1e-300; Y=np.clip(Y,-3*s_,3*s_); Y=Y-Q@(Q.T@Y)
    cols=[X[i,j] for j in range(d)]; full=[X[:,j] for j in range(d)]
    for t in T:
        if N>total: o.append([]); continue
        F=[("",np.ones(len(i)))]; k=0
        for p,q in t:
            q=[int(v[1:]) for v in q]; h=(p,tuple(q))
            if h not in H: H[h]=[(e,v) for e,v in filled(p,[cols[j] for j in q],[f"x{j}" for j in q],3) if np.all(np.isfinite(v)) and np.abs(v).max()<1e9*(np.median(np.abs(v))+1e-300)]
            B=H[h]; F=[(f"{a} {e} *" if a else e,u*v) for a,u in F for e,v in B[::1+len(B)*len(F)//900]]; k+=loose(p)
        if len(F)>1:
            V=np.stack([v for _,v in F],1); V=V/(np.linalg.norm(V,axis=0)+1e-300); R=V-Q@(Q.T@V); g=(Y.T@R)**2/(np.maximum((R*R).sum(0),1e-9)); best=[]
            for r in g: # those that stand out from their neighbours
                w=np.argsort(-r,kind="stable"); c=[]
                for a in w[:60]:
                    if all(abs(float(V[:,a]@V[:,b]))<.9995 for b in c): c.append(a)
                    if len(c)>=each: break
                best+=c
            F=[F[a] for a in dict.fromkeys(best)]
        z=[]
        for e,_ in F:
            v=np.broadcast_to(value(X,e),(n,)).astype(float) if e else np.ones(n)
            if np.all(np.isfinite(v)) and 0<np.linalg.norm(v)<1e300: z.append((e or "1.0",v,sum(1 for u in e.split() if (u[0].isdigit() or u[0]=="-" and len(u)>1) and u not in("1.0","-1.0"))))
        o.append(z); N+=len(z)
    return o
def vocabulary(X,tongue,most=700,dear=13.,new=False,ln=3.8):
    """terms that may stand in a law of these quantities, the cheapest to say first, every number of its own counted -> [(formula, values, cost, its numbers)]"""
    d=X.shape[1]; n=len(X); U=list(dict.fromkeys(list(PLAIN)[1:]+[(("x0",-1),)]+tongue.known(1))); B=tongue.known(2)[:20]
    P=[(tongue.cost(p),p,(i,)) for p in U for i in range(d)]+[(tongue.cost(p)+.7,p,q) for p in B for q in itertools.permutations(range(d),2)]+([(4.5,(("x0","p"),),(i,)) for i in range(d) if np.all(X[:,i]>0)])
    if new: P+=[(c,p,q) for c,p in grown(tongue,d) for q in itertools.permutations(range(d),len(who(p)))]
    P=sorted([(c+ln*loose(p),p,q) for c,p,q in P],key=lambda z:z[0]); P=[z for z in P if z[0]<dear] # what is said of one or two of them
    T=[(tongue.cost(()),())]+[(c,((p,q),)) for c,p,q in P]
    T+=[(a+b,((p,q),(r,s))) for (a,p,q),(b,r,s) in itertools.combinations(P[:160],2) if a+b<dear and not set(q)&set(s)]
    T+=[(a+b+.5,((p,q),(r,s))) for (a,p,q),(b,r,s) in itertools.combinations(P[:50*d],2) if a+b<dear and q==s and len(q)==1 and not(all(isinstance(z,str) for z,_ in p+r))] # two things said of the same
    if d>1: Q=[z for z in P if len(z[1])==1 and z[0]<9]; T+=[(a+b+c,((p,q),(r,s),(u,v))) for (a,p,q),(b,r,s),(c,u,v) in itertools.combinations(Q[:24],3) if a+b+c<dear and (len({q,s,v})==3 or len({q,s,v})==2 and not all(isinstance(z[0][0],str) for z in (p,r,u)))]
    T.sort(key=lambda z:z[0]-(3.8 if len(z[1])<2 else 0)); o=[]; H={} # one thing alone comes before things put together
    for c,t in T:
        if len(o)>=most: break
        F=[("",np.ones(n))]; k=0
        for p,q in t:
            if (p,q) not in H: H[p,q]=[(e,v) for e,v in filled(p,[X[:,i] for i in q],[f"x{i}" for i in q]) if np.all(np.isfinite(v)) and np.abs(v).max()<1e9*(np.median(np.abs(v))+1e-300)]
            F=[(f"{a} {e} *" if a else e,u*v) for a,u in F for e,v in H[p,q]]; k+=loose(p)
        if len(F)>(24 if len(t)<2 else 10): F=F[::1+len(F)//(24 if len(t)<2 else 10)]
        for e,v in F:
            z=np.linalg.norm(v)
            if np.isfinite(z) and z>0: o.append((e or "1.0",v,c-ln*k,sum(1 for k in (e or "").split() if (k[0].isdigit() or k[0]=="-" and len(k)>1) and k not in("1.0","-1.0"))))
    return o
def said(p):
    """a product with its numbers -> formula"""
    o=[]
    for b,e in p: o+=[pw(b if isinstance(b,str) else inner(b),e)]+(["*"] if len(o) else [])
    return " ".join(o) or "1.0"
def inner(b):
    w,a=b; o=[]
    for m,c in sorted(a,key=lambda z:z[0]==()): o+=[repr(float(c)) if m==() else said(m) if c==1 else f"{said(m)} {float(c)!r} *"]+(["+"] if o else [])
    return " ".join(o)+("" if w=="S" else " abs log" if w=="log" else f" {w}")
def simpler(t):
    """ways to say a term with one number less: the number is nothing, or a plain power -> [[(term, share)]]"""
    u=t.split(); o=[]
    for i,z in enumerate(u):
        if not(z[0].isdigit() or z[0]=="-" and len(z)>1) or z in("1.0","-1.0"): continue
        for q in ([0.] if i+1<len(u) and u[i+1]=="*" else sorted({float(round(2*float(z))/2)}) if i+1<len(u) and u[i+1]=="^" else []):
            v=u[:]; v[i]=repr(q)
            try: a=summed(" ".join(v))
            except Exception: continue
            if len(a)==1 or 0<len(a)<3: o.append([(said(m),c) for m,c in a.items() if c and np.isfinite(c)])
    return [z for z in o if z]
