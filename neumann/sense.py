"""What a law is likely to say, given what is known of the rest. A small network that lives as long as the store does.
A term is a set of pieces said of quantities. The network reads a piece as the tree it is (no list of features: every way from the root is a token with a vector of its own), and a term by how it stands to the law it would be in and to every term of the system that is known already: the same term elsewhere with the other sign, the same quantities, the quantity whose law this is. So what is learned of one system is learned for all that are built alike, whatever its quantities are called.
It is taught by laws that proved themselves, against what counting alone would have said in their place and against rivals that a later record refuted. What it learned is kept only if it foretells laws it was not taught better than before; otherwise the old one stays.
It says two things: what to try first (a hundred terms instead of thousands), and what new words are worth making."""
import math,zlib,itertools,ast,numpy as np
from sayings import Tongue,summed,pieces,blank,who,PLAIN,grown,filled,loose
H,D,OWN,REL=256,12,13,14
def read(e):
    """a law -> [(term, sign)], a term: ((piece, its quantities), ...)"""
    o=[]
    for m,c in summed(e).items():
        T=[]
        for q in pieces(m): b,n=blank(q); T.append((b,tuple(n)))
        o.append((tuple(sorted(T,key=repr)),1 if c>0 else -1))
    return o
def flat(L): return [(i,T,z) for i,e in enumerate(L) for T,z in e or ()]
def tokens(p):
    o=[]
    def b_(b,w):
        if isinstance(b,str): o.append(w+"."); return
        o.append(w+b[0])
        for m,c in b[1]: o.append(w+b[0]+("1" if c==1. else "-1" if c==-1. else str(c))); m_(m,w+b[0]+"/")
    def m_(m,w):
        if m==(): o.append(w+"0")
        for b,e in m: o.append(w+("w" if not isinstance(b,str) else "x")+f"^{e}"); b_(b,w+("-" if isinstance(e,(int,float)) and e<0 else "")+">")
    m_(p,""); return [zlib.crc32(t.encode())%H for t in o]
class Terms:
    """many terms side by side, as numbers: which quantities each is said of, what it is made of"""
    ids={}; seen={}
    def __init__(s,F):
        n=s.ids; s.T=list(F); s.id=np.array([n.setdefault(t,len(n)) for t in s.T],int); s.m=np.array([sum(1<<int(v[1:]) for _,Q in t for v in Q) for t in s.T],int); s.k=np.array([bin(v).count("1") for v in s.m],int); s.p=np.array([n.setdefault(tuple(sorted(repr(b) for b,_ in t)),len(n)) for t in s.T],int); s.G=None
    def g(s):
        if s.G is None:
            s.G=np.zeros((len(s.T),H),np.float32)
            for a,t in enumerate(s.T):
                for b,_ in t:
                    if b not in s.seen: s.seen[b]=tokens(b)
                    for q in s.seen[b]: s.G[a,q]+=1
        return s.G
def own(i,t,z):
    o=(t.m>>i&1)==1; al=t.m==(1<<i); u=z>0; two=o&(t.k==2); far=~o&(t.k==1); return np.stack([np.ones(len(t.m)),o,al,u,o&u,al&u,t.k==2,t.k>2,t.k==0,two,two&u,far,far&u],-1).astype(np.float32)
def rel(i,t,z,j,c,w):
    """how terms t (sign z) in the law of i stand to terms c (sign w), each in the law of its j -> t x c x REL"""
    a=lambda v:v[:,None]; b=lambda v:v[None]; same=a(t.id)==b(c.id); f=np.stack([np.ones(same.shape),same,same&(a(z)!=b(w)),(a(t.m)&b(c.m))>0,a(t.m)==b(c.m)],-1); here=b(j)==i; q=np.where(here,False,(a(t.m)>>b(j)&1)==1); r=np.where(here,a(t.p)==b(c.p),(b(c.m)>>i&1)==1); f=np.concatenate([f,np.stack([q,r],-1)],-1); h=np.broadcast_to(here[...,None],f.shape); return np.concatenate([np.where(h,f,0),np.where(h,0,f)],-1).astype(np.float32)
def score(P,e,O,R,c,M,np_): # e: t x D, O: t x OWN, R: t x c x REL, c: c x D
    q=O@P["o"]+(e*(O@P["U"])).sum(-1); b=((R@P["B"])*(e[...,None,:]*c[...,None,:,:])).sum(-1)+R@P["r"]; return q+(b*M[...,None,:]).sum(-1)
class Sense:
    def __init__(s,tongue,systems=(),P=None):
        """tongue: counted pieces; systems: the laws that were understood, [[formula, ...], ...]"""
        s.t,s.P=tongue,P; n=np.array([.5,2,1.5,.5,.1]); n0=n/n.sum()
        for L in systems:
            for e in L:
                for T,_ in e or (): n[min(len(T),4)]+=1
        s.k=np.log(.5*n/n.sum()+.5*n0); s.U={}; s.neg={}; s.W=sorted([p for p in set(tongue.n)|set(PLAIN)|{(("x0",-1),)} if p!=() and loose(p)<5],key=lambda p:(tongue.cost(p),repr(p)))
    def base(s,T,d,more=None):
        """what counting alone makes of a term: how many pieces, which, of what"""
        a=0.; f=d
        for p,Q in T:
            a+=more.get(p,99.) if more and p in more else s.t.cost(p)
            for _ in Q: a+=math.log(max(f,1)); f-=1
        return s.k[min(len(T),4)]-a+math.lgamma(len(T)+1)
    def draw(s,r,d):
        w=np.exp(-np.array([s.t.cost(p) for p in s.W])) if not hasattr(s,"w") else s.w; s.w=w=w/w.sum(); T=[]; free=list(range(d)); r.shuffle(free)
        for _ in range(min(int(r.choice(5,p=np.exp(s.k))),d)):
            p=s.W[r.choice(len(s.W),p=w)]; m=len(who(p))
            if m<=len(free): T.append((p,tuple(f"x{free.pop()}" for _ in range(m))))
        return tuple(sorted(T,key=repr)),1 if r.random()<.5 else -1
    def universe(s,d,new=False,most=6000):
        """every term that could be said of d quantities, the plainest first -> (Terms, what counting makes of each)"""
        if (d,new) not in s.U:
            more=dict((p,c) for c,p in grown(s.t,d)) if new else {}; A=[]
            for p in s.W+list(more): 
                c=more.get(p,None) if p in more else s.t.cost(p); k=len(who(p)); A+=[(c,((p,tuple(f"x{i}" for i in q)),)) for q in itertools.permutations(range(d),k) if k<3]
            A.sort(key=lambda z:(z[0],repr(z[1]))); q=lambda T:{v for _,Q in T for v in Q}; Z=[(t,q(t)) for _,t in A]; O=[()]+[t for t,_ in Z]; O+=[tuple(sorted(a+b,key=repr)) for (a,x),(b,y) in itertools.combinations(Z[:260],2) if not x&y]
            if d>2: O+=[tuple(sorted(a+b+c,key=repr)) for (a,x),(b,y),(c,z) in itertools.combinations(Z[:44],3) if not x&y and not x&z and not y&z]
            O=list(dict.fromkeys(O)); c=np.array([s.base(t,d,more) for t in O]); i=np.argsort(-c,kind="stable")[:most]; s.U[d,new]=(Terms([O[k] for k in i]),c[i])
        return s.U[d,new]
    def says(s,i,t,ctx,both=True):
        """how much more (or less) likely than counting makes it is each term in the law of i, when the terms ctx = [(j, term, sign)] are known"""
        if s.P is None: return np.zeros(len(t.T))
        e=np.tanh(t.g()@s.P["E"]); c=Terms([T for _,T,_ in ctx]); w=np.array([z for *_,z in ctx],int); j=np.array([j for j,*_ in ctx],int); ce=np.tanh(c.g()@s.P["E"]) if ctx else np.zeros((0,D)); v=[]
        for z in (1,-1): z=np.full(len(t.T),z); v.append(score(s.P,e,own(i,t,z),rel(i,t,z,j,c,w) if ctx else np.zeros((len(e),0,REL)),ce,np.ones(len(ctx)),np))
        return np.logaddexp(*v)-math.log(2)
    def likely(s,i,d,ctx=(),new=False):
        """the terms that may stand in the law of i, the likeliest first -> (terms, price of each in nats)"""
        t,b=s.universe(d,new); v=b+s.says(i,t,list(ctx)); v=v-np.log(np.exp(v-v.max()).sum())-v.max(); return t.T,-v
    def first(s,d,n=60):
        """what it would try first in a system of d quantities of which nothing is known yet"""
        t,c=s.likely(0,d); return {repr(t[k]) for k in np.argsort(c,kind="stable")[:n]}
    # ---- learning
    def lessons(s,systems,seed=0,neg=30,orders=2,refuted=None):
        r=np.random.default_rng(seed); o=[]; F_=[]
        def ix(T): F_.append(T); return len(F_)-1
        for a,L in enumerate(systems):
            F=flat(L); d=len(L)-(L[0] is None) # the answer of a table is not among the quantities its law may speak of
            if len(F)>30: continue
            for _ in range(orders):
                p=r.permutation(len(F))
                for n,k in enumerate(p):
                    i,T,z=F[k]; no=[(U,w) for j,U,w in (refuted[a] if refuted else ()) if j==i][:6]; C=[(T,z)]+no+[s.draw(r,d) for _ in range(neg-len(no))]; c=[F[q] for q in p[max(0,n-24):n]]; o.append((i,[ix(U) for U,_ in C],[w for _,w in C],[j for j,*_ in c],[ix(U) for _,U,_ in c],[w for *_,w in c]))
        t=Terms(F_); n=len(o); K=neg+1; pick=lambda q:type("T",(),dict(id=t.id[q],m=t.m[q],k=t.k[q],p=t.p[q])); O=np.zeros((n,K,OWN),np.float32); R=np.zeros((n,K,24,REL),np.float32); M=np.zeros((n,24),np.float32); I=np.zeros((n,K),int); J=np.zeros((n,24),int)
        for a,(i,q,z,j,c,w) in enumerate(o):
            q=np.array(q); z=np.array(z); I[a]=q; O[a]=own(i,pick(q),z)
            if c: c=np.array(c); m=len(c); R[a,:,:m]=rel(i,pick(q),z,np.array(j),pick(c),np.array(w)); M[a,:m]=1; J[a,:m]=c
        return t.g(),I,O,R,J,M
    def better(s,systems,P=None,seed=1):
        """nats for each term by which laws are foretold better than by counting"""
        P=P or s.P
        if P is None or not systems: return 0.
        g,I,O,R,J,M=s.lessons(systems,seed,neg=100,orders=1); e=np.tanh(g@P["E"]); v=score(P,e[I],O,R,e[J],M,np); return float(np.mean(v[:,0]-np.log(np.mean(np.exp(v),1))))
    def learn(s,systems,refuted=None,seed=0,steps=400,l2=1e-2,lr=5e-3,met=0):
        """what it learns is believed only if laws kept aside, of systems met since it last learned (after the first so many), are foretold better than by what it was -> (nats before, nats now) on them"""
        import jax,jax.numpy as jnp,optax; r=np.random.default_rng(seed); n=len(systems)
        if n<6: return None
        def fit(ix,steps,P):
            g,I,O,R,J,M=s.lessons([systems[i] for i in ix],seed,refuted=[refuted[i] for i in ix] if refuted else None); g=jnp.array(g); m=len(I); B=min(128,m)
            P=P or dict(E=r.normal(size=(H,D))*.1,o=np.zeros(OWN),U=np.zeros((OWN,D)),r=np.zeros(REL),B=r.normal(size=(REL,D))*.01); P={k:jnp.array(v,jnp.float32) for k,v in P.items()}; opt=optax.adam(lr); st=opt.init(P)
            def loss(P,I,O,R,J,M): e=jnp.tanh(g@P["E"]); v=score(P,e[I],O,R,e[J],M,jnp); return jnp.mean(-v[:,0]+jax.nn.logsumexp(v,1)-math.log(v.shape[1]))+l2*sum(jnp.sum(v**2) for v in P.values())
            @jax.jit
            def up(P,st,*a): q=jax.grad(loss)(P,*a); u,st=opt.update(q,st); return optax.apply_updates(P,u),st
            for _ in range(steps): i=r.integers(0,m,B); P,st=up(P,st,I[i],O[i],R[i],J[i],M[i])
            return {k:np.array(v,np.float32) for k,v in P.items()}
        o=r.permutation(n); h=[i for i in o if i>=met][:max(2,n//5)]; aside=[systems[i] for i in h]; q=fit([i for i in o if i not in set(h)],steps,None); a,b=s.better(aside),s.better(aside,q)
        if b<=max(.02,a): return a,b # nothing that holds beyond what it was taught: the old one stays
        s.P=fit(o,steps,None); return a,b
def feel(store):
    """the sense that goes with a store: counted pieces of all its laws, and the network that its sleep has taught"""
    from sayings import learned
    if store is None: return Sense(Tongue())
    T=learned(store,True); q=getattr(store,"sense",None); P=store.facts.get("sense")
    if q and q[0] is T and q[1] is P: return q[2]
    s=Sense(T,understood(store),{k:np.array(v,np.float32) for k,v in P["P"].items()} if P else None); store.sense=(T,P,s); return s
def understood(store,refuted=False):
    """the laws of whole systems that proved themselves -> [[terms of each law]]; refuted: and beside each the terms that rivals had and it has not"""
    o=[];no=[]
    for z in store.facts.get("sayings",[]):
        if not z.get("laws"): continue
        try: L=[read(e) if e else None if z.get("table") else [] for e in z["laws"]]
        except Exception: continue
        if not 0<len(flat(L))<=30: continue
        o.append(L); b=[]
        for r in z.get("refuted",[]):
            for j,c in enumerate(r[:len(L)]):
                try: b+=[(j,T,w) for e in c for T,w in read(e) if L[j] and T not in {t for t,_ in L[j]}]
                except Exception: pass
        no.append(list(dict.fromkeys(b)))
    return (o,no) if refuted else o
def taught(store,grow=.25,log=None):
    """asleep: once a quarter more is understood than when it last learned, the network learns again. What it was is kept until what it is now has foretold more -> what came of it, or None"""
    L,no=understood(store,True); P=store.facts.get("sense"); n=len(L)
    if n<8 or P and n<(1+grow)*P["of"] or store.facts.get("sense_tried",0)*(1+grow)>n: return None
    s=feel(store); a=Sense(s.t,L,s.P); store.facts["sense_tried"]=n; q=a.learn(L,no,met=P["of"] if P else 0)
    if q is None or a.P is s.P: return None
    store.facts["sense_before"]=P; store.facts["sense"]=dict(P={k:np.round(v,4).tolist() for k,v in a.P.items()},of=n,gain=q[1]); return f"of {n} systems understood, {q[1]:.2f} nats a term are foretold beyond counting"
