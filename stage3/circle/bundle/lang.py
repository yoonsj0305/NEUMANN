"""A language with more words in it. A word is an operation: a machine that was made, an answer that was found, or something given. Words can be taken off a table (outside) and stand on the shelf, like the 13 human operations."""
import sys,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+"/.."]
from form import *; HB=os.path.dirname(os.path.abspath(__file__))
class Word:
    """a program of operations the language already has, under one name"""
    def __init__(s,p): s.p=p
    def __call__(s,x):
        if len(x)<=12: return G.safe(s.p,x,[])
        try: return G.run(s.p,x,[])                                                                    # long lists only judge; the search never sees them
        except Exception: return None
def tell(hidden=()):
    """put every made operation into the exact part; the ones in `hidden` can be run inside a word but never used by themselves"""
    L.clearrules()
    for r in MADE.values():
        if isinstance(r,Word): c=I32(code(r.p)); assert L.addword(P(c),len(c))>=0
        else: L.addmach(ct.byref(r.c()))
    L.setdead(np.array([f"R{k}" in hidden for k in range(NR)],np.uint8).ctypes.data_as(ct.c_void_p))
class Bench2(Bench):
    def __init__(s,X,hidden=()):
        L.reset(); places(X[85:]); L.setplaces(P(Sp.PL_)); L.clearlaws(); tell(hidden); s.nshelf=L.shelf(100000,8); L.reset(); operands(); s.X=X; s.mark=L.nvals(); s.lp=np.array([math.log2(i+1) for i in range(100001)])
def answers(W_,n,X): return [vid(W_.ask(n,x)) for x in X]
def solve(B,W_,n,ex,beam=20,form=True):
    """as in after.py: said by the shelf | finished on the way | an operation is made"""
    B.start(answers(W_,n,B.X)); E=evidence(W_,n); o=np.empty(64,np.int32); f=None
    p=next((q for h in o[:L.onshelf(P(B.row0),P(o),64)].tolist() for q in [shelf_prog(h)] if all(y is None or G.safe(q,x,[])==y for x,y in E)),None)
    if p is not None: f=dict(p=p,m=None,how="said")
    else:
        q,_=search(B,Follow(),beam=beam); p=known(B,E,q)
        if p is not None: f=dict(p=p,m=None,how="finished")
        elif form:
            z,_,_=settle(B,E,q,ex)
            if z: f=dict(p=z[2](("T0","x")),m=z[1],how="made")
    if L.nvals()>B.mark+3000000: L.reset(); L.trimv(B.mark); [Sp._c.pop(k) for k in [k for k,v in Sp._c.items() if v>=B.mark]]
    return f
def right(W_,M,z,f):
    if f["m"] is not None: G.UNARY["T0"]=f["m"]
    try: return strict_p(W_,M,z,f["p"])
    except Exception: return False
    finally: G.UNARY.pop("T0",None)
def name(f):
    """what an answer becomes when it is kept: the machine first, if there is one, then the program over it"""
    if f["m"] is None: return f["p"]
    b=tuple(f["m"](x) for x in LG[:120]); n=next((n for n,r in MADE.items() if not isinstance(r,Word) and tuple(r(x) for x in LG[:120])==b),None) or made(f["m"])
    def sw(p): return p if p=="x" else ((n if p[0]=="T0" else p[0]),)+tuple(sw(c) for c in p[1:])
    return sw(f["p"])
