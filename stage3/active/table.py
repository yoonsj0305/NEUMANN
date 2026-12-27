"""Situations and experiments. Two beginnings are one situation if everything that may follow has the same effect; two endings are one if they do the same to everything that came before.
It only ever asks: ask(list of lists) -> answers (None: cannot be known). Nothing about the inside is given. What it returns is a guess until lists it never asked bear it out.
Endings are told apart by growth: the same ending class changes only a bounded piece at the end of the answer, however long the beginning; a different class changes what was written long before (Reutenauer and Schutzenberger, 1991). Beginnings are told apart exactly."""
import random
def lcp(a,b):
    n=min(len(a),len(b)); i=0
    while i<n and a[i]==b[i]: i+=1
    return i
def quo(a,b): k=lcp(a,b); return a[k:],b[k:]                                                      # a^-1 b, reduced
def times(a,q):
    u,v=q
    if u and a[len(a)-len(u):]!=u: return None
    return a[:len(a)-len(u)]+v
SHORT=[()]+[(a,) for a in range(4)]+[(a,b) for a in range(4) for b in range(4)]
class Table:
    def __init__(s,ask,most=32,seed=0,rounds=4,long_=16,nlong=20):
        s.raw=ask; s.most=most; s.c={}; s.r=random.Random(f"table {seed}"); s.why=""; s.asked=0; r=s.r; s.P=[tuple(r.randrange(4) for _ in range(long_ if k%3 else long_//2)) for k in range(nlong)]+[tuple([k]*long_) for k in range(4)]+[tuple(r.choice(c) for _ in range(long_)) for _ in range(12) for c in [r.sample(range(4),2)]]+[tuple(r.randrange(4) for _ in range(4))+tuple([k]*(long_-4)) for k in range(4) for _ in range(2)]; s.E=list(SHORT); s.rounds=rounds; s.ok=False
    def ask(s,X):
        new=[x for x in dict.fromkeys(X) if x not in s.c]
        if new: s.asked+=len(new); s.c.update(zip(new,s.raw(new)))
        return [s.c[x] for x in X]
    def ends(s):
        """classes of endings, from the empty one, one symbol in front at a time"""
        w=max([1.]+[len(y)/max(len(x),1) for x,y in s.c.items() if y is not None and len(x)>=4]); R=[()]; D={}; col={}
        def column(e):
            if e not in col: col[e]=s.ask([p+e for p in s.P])
            return col[e]
        def same(e,f):
            b=w*(len(e)+len(f))+2; n=0
            for x,y in zip(column(e),column(f)):
                if x is None or y is None: continue
                n+=1; k=lcp(x,y)
                if len(x)+len(y)-2*k>b: return False
            return n>=12
        i=0
        while i<len(R):
            for a in range(4):
                e=(a,)+R[i]; j=next((j for j,f in enumerate(R) if same(e,f)),None)
                if j is None:
                    if sum(v is not None for v in column(e))<12: s.why="cannot be asked"; return False
                    if len(R)==s.most: s.why="endings do not close"; return False
                    R.append(e); j=len(R)-1
                D[a,i]=j
            i+=1
        s.R,s.D=R,D; return True
    def cls(s,e):
        i=0
        for a in reversed(e): i=s.D[a,i]
        return i
    def begins(s):
        F=[(e,s.R[s.cls(e)]) for e in s.E if e!=s.R[s.cls(e)]]+[((a,)+f,s.R[s.D[a,i]]) for i,f in enumerate(s.R) for a in range(4)]; F=list(dict.fromkeys(z for z in F if z[0]!=z[1])); s.F=F; sig={}
        def row(p):
            if p not in sig: x=s.ask([p+e for e,_ in F]); y=s.ask([p+f for _,f in F]); sig[p]=[None if u is None or v is None else quo(v,u) for u,v in zip(x,y)]
            return sig[p]
        def same(p,q):
            n=0
            for u,v in zip(row(p),row(q)):
                if u is None or v is None: continue
                if u!=v: return False
                n+=1
            return n>=min(12,len(F))
        Q=[()]; T={}; i=0
        while i<len(Q):
            for a in range(4):
                p=Q[i]+(a,); j=next((j for j,q in enumerate(Q) if same(p,q)),None)
                if j is None:
                    if len(Q)==s.most: s.why="beginnings do not close"; return False
                    Q.append(p); j=len(Q)-1
                T[i,a]=j
            i+=1
        s.Q,s.T=Q,T; ix={z:k for k,z in enumerate(F)}; s.out={}
        for i in range(len(Q)):
            for r,f in enumerate(s.R):
                for a in range(4):
                    z=((a,)+f,s.R[s.D[a,r]])
                    if z[0]==z[1]: s.out[i,a,r]=((),())
                    else: s.out[i,a,r]=next((v for v in [row(Q[i])[ix[z]]] if v is not None),None)
        s.first=dict(zip(range(len(s.R)),s.ask(list(s.R)))); return True
    def run(s,x):
        """what the table foretells for any list"""
        r=[0]
        for a in reversed(x): r.append(s.D[a,r[-1]])
        r.reverse(); y=s.first[r[0]]; i=0
        for k,a in enumerate(x):
            q=s.out[i,a,r[k+1]]
            if y is None or q is None: return None
            y=times(y,q); i=s.T[i,a]
        return y
    def learn(s):
        r=s.r; s.ask([tuple(r.randrange(4) for _ in range(6)) for _ in range(20)])
        for k in range(s.rounds):
            if not s.ends() or not s.begins(): return False
            X=[tuple(r.randrange(4) for _ in range(r.randint(3,12))) for _ in range(60)]; Y=s.ask(X); bad=[x for x,y in zip(X,Y) if y is not None and s.run(x)!=y]
            if sum(y is not None for y in Y)<20: s.why="cannot be asked"; return False
            if not bad: s.ok=True; return True
            x=min(bad,key=len)                                                                      # a counterexample brings new experiments
            for q in range(len(x)): s.E.append(x[q:]) if x[q:] not in s.E and len(x)-q<=6 else None; s.P.append((s.P[k]+x[:q+1])[-16:]) if q>=2 else None
        s.why="counterexamples do not end"; return False
    def size(s): return (len(s.Q),len(s.R)) if s.ok else None
