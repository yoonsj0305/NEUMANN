"""Worlds the system makes for itself. It hides a law in several problems, peels them with its own tools, and knows what it hid. Different from loop2.make_world on purpose: sizes, numbers and callers are spread wide, and one world in three hides nothing.
Never reads a stored world or its answers."""
import random
from peel import *
U,B=list(G.UNARY),list(G.BINARY)
def prog(r,n,hole=None):
    """random program with n operations; if hole is given it is placed once and replaces an input"""
    if n==0: return hole if hole is not None else "x"
    if r.random()<.2 and n>=1:
        k=r.randint(0,n-1); a=(hole,None) if r.random()<.5 else (None,hole); return (r.choice(B),prog(r,k,a[0]),prog(r,n-1-k,a[1]))
    return (r.choice(U),prog(r,n-1,hole))
def ev(p,x,law):
    if p=="x": return x
    if p[0]=="P": y=ev(p[2],x,law); return None if y is None else ev(law[p[1]],y,law)
    a=[ev(c,x,law) for c in p[1:]]
    if None in a: return None
    y=(G.UNARY if len(a)==1 else G.BINARY)[p[0]](*a); return None if len(y)>48 else y
def good(f,Q):
    o=[f(x) for x in Q]; return None not in o and len(set(o))>=20 and any(a!=b for a,b in zip(o,Q))
def make(seed,X):
    r=random.Random(f"i0:{seed}"); Q=[tuple(r.randrange(4) for _ in range(r.randint(1,30))) for _ in range(40)]; law=[]; probs=[]; callers=[]
    for k in range(0 if r.random()<1/3 else r.randint(1,4)):
        for _ in range(2000):
            p=prog(r,r.randint(3,9))
            if good(lambda x:ev(p,x,[]),Q): law.append(p); break
        c=r.randint(1,5); m=[]
        for _ in range(c):
            for _ in range(500):
                n=r.randint(1,4); a=r.randint(0,n); f=prog(r,a,("P",len(law)-1,prog(r,n-a)))
                if good(lambda x:ev(f,x,law),Q): m.append(len(probs)); probs.append(f); break
        callers.append(m)
    want=max(len(probs)+r.randint(1,4),r.randint(8,13))
    while len(probs)<want:
        f=prog(r,r.randint(3,10))
        if good(lambda x:ev(f,x,law),Q): probs.append(f)
    o=list(range(len(probs))); r.shuffle(o); probs=[probs[i] for i in o]; callers=[[o.index(i) for i in m] for m in callers]
    return law,callers,[[ev(f,x,law) for x in X] for f in probs]
def forms(p,law,Z):
    """the law and the law with one unary operation on either side, tabulated on the places Z"""
    h=lambda u:None if u is None else ev(p,u,law); ap=lambda o,v:None if v is None else (lambda y:None if len(y)>48 else y)(G.UNARY[o](v)); return [[h(u) for u in Z]]+[[ap(o,h(u)) for u in Z] for o in U]+[[h(ap(o,u)) for u in Z] for o in U]
def mark(d,rows):
    """which middles agree everywhere with one of the rows"""
    ix={v:i for i,v in enumerate(d["vals"])}; A=d["table"]; ok=np.zeros(len(A),bool)
    for f in rows: q=np.array([ix.get(v,-7) for v in f],np.int32); ok|=((A==q)|(A<0)).all(1)
    return ok
def labelled(P,seed,bank):
    Z=P.S.dom[:NZ]; law,callers,ans=make(seed,P.S.X[:FIRST]); d=P.world(ans,sum(map(ord,str(seed))))
    if d is None: return None
    y=np.zeros(len(d["own"]),np.int8); F=[forms(p,law,Z) for p in law]
    for k,m in enumerate(callers):
        if len(m)>=2: q=mark(d,F[k])&np.isin(d["own"],m); y[q&(y==0)]=k+1
    if y.any() and bank: q=np.zeros(len(y),bool); [np.logical_or(q,mark(d,b),out=q) for b in bank]; y[q]=0       # agrees with laws of other worlds too: says nothing
    d["y"]=y; bank+=F; del bank[:-16]; d.pop("table"); d.pop("vals"); return d
