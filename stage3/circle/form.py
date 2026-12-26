"""What becomes of the best holes: the exact part makes machines, every answer of the problem may refute them, rivals that differ elsewhere are not said."""
from look import *
def settle(B,E,out,ex,most=10**9):
    """-> best explanation (price, machine, wrap) or None; counts; cpu"""
    t=time.process_time(); n=dict(holes=0,no_machine=0,refuted=0,rivals=0,explained=0); best=None; first=None
    Z=sorted((h for o in out for h in o["holes"]),key=lambda z:z[1])[:most]
    for v,c,st,b,i in Z:
        T=B.pairs(B.holes(st)[0],i); n["holes"]+=1; w=B.wrap(st,b); C=ex([T])[0]
        if not C: n["no_machine"]+=1; continue
        ok=[m for m in C if check(w,m,E)]
        if not ok: n["refuted"]+=1; continue
        if not one_answer(ok,w): n["rivals"]+=1; continue
        n["explained"]+=1; p=c+3*ok[0].size()
        if best is None or p<best[0]: best=(p,ok[0],w,c,T)
    return best,n,time.process_time()-t
def known(B,E,out):
    """a state on the way that the language can already finish"""
    o=np.empty(16,np.int32); r=np.empty(WW,np.int32); seen=set()
    for d in out:
        for st in d["states"]:
            if st in seen: continue
            seen.add(st); L.single(int(st),P(r)); L.slim(int(st))
            if (r>=0).sum()<60: continue
            for h in o[:L.onshelf(P(np.ascontiguousarray(r)),P(o),16)].tolist():
                p=through(list(B.path[st]),shelf_prog(h))
                if all(y is None or G.safe(p,x,[])==y for x,y in E): return p
    return None
def strict_p(W_,M,z,p):
    with WO.On(M): Y=[G.run(z["flat"],x,[]) for x in LG]
    return all(G.safe(p,x,[])==y for x,y in z["final"]) and all(G.run(p,x,[])==y for x,y in zip(LG,Y))
def check(w,m,E):
    G.UNARY["T0"]=m; p=w(("T0","x")); r=all(y is None or G.safe(p,x,[])==y for x,y in E); G.UNARY.pop("T0"); return r
def strict(B,W_,M,z,w,m):
    with WO.On(M): Y=[G.run(z["flat"],x,[]) for x in LG]
    G.UNARY["T0"]=m; p=w(("T0","x")); r=all(G.safe(p,x,[])==y for x,y in z["final"]) and all(G.run(p,x,[])==y for x,y in zip(LG,Y)); G.UNARY.pop("T0"); return r
