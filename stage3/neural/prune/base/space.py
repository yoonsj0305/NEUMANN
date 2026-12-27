"""Python side of sub.c: programs as trees (the base's own notation), the exact part's calls, and the turning of a find back into one whole program."""
import sys,os,ctypes as ct,subprocess,atexit
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../../.."; sys.path[:0]=[S_]
import loop2 as G; G.set_domain("list")
UN=list(G.UNARY); BI=list(G.BINARY); W,WW,NF=85,128,60; MIN=8
assert UN==["rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","head","last","inc"] and BI==["cat","il"]
MADE={}                     # name -> rule: operations the system made. They live in the base's own table of operations, so the base runs them like any other
OPND=[]                      # the operands of this round, as programs
def lib():
    so=f"/tmp/loop_{os.getpid()}.so"; subprocess.run(["gcc","-O3","-w","-march=native","-shared","-fPIC","-I"+H,H+"/sub.c","-o",so],check=True); L=ct.CDLL(so); os.remove(so)
    for f,r in dict(hash=ct.c_uint64,verified=ct.c_int64,nsteps=ct.c_int64).items(): getattr(L,f).restype=r
    L.init(); return L
P=lambda a:a.ctypes.data_as(ct.c_void_p); I32=lambda a:np.ascontiguousarray(a,np.int32)
L=lib(); _c={}; _z=(ct.c_int*3)(); L.sizes(_z); NU,NG,NR=_z; NSX=L.nstepsx()
def vid(t):
    if t is None: return -1
    if t not in _c: _c[t]=L.intern(bytes(t),len(t))
    return _c[t]
def rewind(n,mid=False):
    (L.trimv if mid else L.rewindv)(int(n))
    for t in [t for t,k in _c.items() if k>=n]: del _c[t]
def places(lists):
    """the 43 longer places of a world"""
    global PL_; PL_=I32(list(range(W))+[vid(t) for t in lists]); assert len(PL_)==WW and PL_.max()<21845; L.setplaces(P(PL_))
def wide(row): r=np.full(WW,-1,np.int32); r[:len(row)]=row; return r
def val(k): b=(ct.c_uint8*64)(); n=L.getv(int(k),b); return tuple(b[:n])
_r=__import__("random").Random("places"); places([t for t in dict.fromkeys(tuple(_r.randrange(4) for _ in range(_r.randint(4,5))) for _ in range(99))][:43])
def code(p):
    if p=="x": return [-1]
    if p[0]=="I": return code(p[2])+[200+p[1]]
    return code(p[1])+[13+int(p[0][1:]) if p[0] in MADE else UN.index(p[0])] if len(p)==2 else code(p[1])+code(p[2])+[100+BI.index(p[0])]
def run_ids(p,ids): c=I32(code(p)); x=I32(ids); o=np.empty(len(x),np.int32); L.evalmany(P(c),len(c),P(x),len(x),P(o)); return o
def sub(p,q):
    """p with its input replaced by q"""
    if p=="x": return q
    return (p[0],p[1],sub(p[2],q)) if p[0]=="I" else (p[0],)+tuple(sub(c,q) for c in p[1:])
def shelf_prog(r):
    o=(ct.c_int32*3)(); L.shelfprog(int(r),o); a,b,c=o
    if a==-1: return "x"
    if a>=200: return ("I",a-200,shelf_prog(b))
    return (UN[a] if a<13 else f"R{a-13}",shelf_prog(b)) if a<100 else (BI[a-100],shelf_prog(b),shelf_prog(c))
def steps_of(s): o=(ct.c_int*32)(); n=L.steps(int(s),o); return list(o[:n])
OP=lambda o:UN[o] if o<13 else f"R{o-13}"
def through(steps,p):
    """the function whose peeled remainder is p"""
    for s in reversed(steps):
        if s<NU: p=(OP(s),p)
        elif s<2*NU: p=sub(p,(OP(s-NU),"x"))
        else: z=s-2*NU; g=OPND[z%NG]; p=(BI[z//(2*NG)],p,g) if z//NG%2==0 else (BI[z//(2*NG)],g,p)
    return p
def ops_in(p,acc=None):
    """made operations a program names"""
    acc=set() if acc is None else acc
    if p!="x": (p[0] in MADE and acc.add(p[0])); [ops_in(c,acc) for c in (p[2:] if p[0]=="I" else p[1:])]
    return acc
def operands():
    n=(ct.c_int*NG)(*range(NG)); k=L.operands(n,min(NG,L.shelfn())); OPND[:]=[shelf_prog(i) for i in range(k)]
class Ctx:
    """how a middle was seen: outside path (outermost first; a name or (operation, side, known program)) and the program below"""
    def __init__(s): s.c=[]; s.pr={}; L.clearctx()
    def prog(s,g):
        if g not in s.pr: c=I32(code(g)); s.pr[g]=(L.addprog(P(c),len(c)),len(c))
        return s.pr[g]
    def add(s,prob,path,below):
        a=[(code((o,"x"))[1],0,0,0) if isinstance(o,str) else (100+BI.index(o[0]),o[1])+s.prog(o[2]) for o in path]; a=(np.array(a,np.int32).reshape(-1,4)).T.copy(); g=s.prog(below); k=L.ctx(prob,g[0],g[1],len(path),*[P(np.ascontiguousarray(q)) for q in a]); s.c.append((prob,path,below)); return k
    def whole(s,k,mid):
        _,path,below=s.c[k]; p=sub(mid,below)
        for o in reversed(path): p=(o,p) if isinstance(o,str) else (o[0],p,o[2]) if o[1]==0 else (o[0],o[2],p)
        return p
