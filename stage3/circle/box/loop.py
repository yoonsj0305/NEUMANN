"""Relations -> boxes -> their insides -> words -> what they open. The hidden programs are never used here; judging is elsewhere."""
from relate2 import *; ex=Exact()
def wrapx(steps,Bk): q=shelf_prog(int(Bk)); return lambda m:through(list(steps),sub(m,q))
def fits(p,E): return all(y is None or G.safe(p,x,[])==y for x,y in E)
def inside(B,H,beam=20):
    """a table is taken as a problem of its own -> (program over T0, machine or None) or None. Finished by the language, or an operation is made; everything seen of it may refute it"""
    row=[vid(H[x]) if x in H else -1 for x in B.X]; E=list(H.items())
    if sum(v>=0 for v in row)<40: return None
    B.start(row); o=np.empty(64,np.int32)
    if sum(v>=0 for v in row)>=60:
        for h in o[:L.onshelf(P(B.row0),P(o),64)].tolist():
            q=shelf_prog(h)
            if fits(q,E): return q,None
    q,_=search(B,Follow(),beam=beam); p=known(B,E,q) or middle(B,E,q)
    if p is not None: return p,None
    z,_,_=settle(B,E,q,ex); return (z[2](("T0","x")),z[1]) if z else None
def middle(B,E,out):
    """a hole that the language can already fill (both sides taken off, the middle on the shelf)"""
    pl={int(k):i for i,k in enumerate(Sp.PL_)}; o=np.empty(8,np.int32)
    for d in out:
        for v,c,st,b,i in d["holes"]:
            T=B.holes(st)[0]; r=np.full(WW,-1,np.int32); n=0
            for u,y in zip(T.U[T.off[i]:T.off[i+1]],T.Y[T.off[i]:T.off[i+1]]):
                if int(u) in pl: r[pl[int(u)]]=y; n+=1
            if n<60: continue
            for h in o[:L.onshelf(P(r),P(o),8)].tolist():
                p=B.wrap(st,b)(shelf_prog(h))
                if fits(p,E): return p
    return None
def boxes(out,St,most=6,each=2,least=100.):
    """the best relations, at most two for each pair of problems; the evidence of both sides is one table"""
    c=collections.Counter(); Z=[]
    for r in out:
        k=frozenset((r["a"],r["b"]))
        if r["score"]-r["price"]<least or c[k]>=each or (c[k]==0 and len(c)>=most): continue
        H={}; bad=0
        for q,s,Bk in((r["a"],r["sa"],r["Ba"]),(r["b"],r["sb"],r["Bb"])):
            _,steps,row=St[q][s]; R0=np.empty(WW,np.int32); L.shelfrow(Bk,P(R0))
            for x in range(WW):
                if row[x]>=0 and R0[x]>=0: u=val(int(R0[x])); v=val(int(row[x])); bad+=H.setdefault(u,v)!=v
        if bad: continue
        c[k]+=1; Z.append(dict(r,H=H,wa=(St[r["a"]][r["sa"]][1],r["Ba"]),wb=(St[r["b"]][r["sb"]][1],r["Bb"])))
    return Z
def sw(p,a,b): return p if p=="x" else ((b if p[0]==a else p[0]),)+tuple(sw(c,a,b) for c in p[1:])
def keep(m):
    """a machine that was made gets a name; the same one only once"""
    b=tuple(m(x) for x in LG[:120]); return next((n for n,r in MADE.items() if not isinstance(r,Word) and tuple(r(x) for x in LG[:120])==b),None) or made(m)
