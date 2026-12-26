"""Things whose inside is not known. A box: a table, where it came from, where it is known, where it was contradicted. It stands only if another problem agrees with it on answers it was not made from."""
import sys,os; B_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[B_+"/../bundle",B_+"/.."]
from plan import *; import collections; KIN,NST=1500,300
class Seen:
    """an unknown thing used as a word: it answers only what was seen"""
    def __init__(s,T): s.T=dict(T); s.p="x"
    def __call__(s,x): return s.T.get(tuple(x))
def tell2(hidden=()):
    L.clearrules()
    for r in MADE.values():
        if isinstance(r,Seen): a=[(vid(u),vid(v)) for u,v in r.T.items()]; L.addtable(P(I32([u for u,_ in a])),P(I32([v for _,v in a])),len(a))
        elif isinstance(r,Word): c=I32(code(r.p)); assert L.addword(P(c),len(c))>=0
        else: L.addmach(ct.byref(r.c()))
    L.setdead(np.array([f"R{k}" in hidden for k in range(NR)],np.uint8).ctypes.data_as(ct.c_void_p))
import lang; lang.tell=tell2
r_a=random.Random("anchors"); SH=[t for n in(1,2,3) for t in itertools.product(range(4),repeat=n)]; ANCH=np.array([[vid(q) for q in r_a.sample(SH if k%3 else SH[:20],3)] for k in range(48)],np.uint16)
def states(B,row,depth=2,cap=NST):
    B.row0=I32(row); B.root=L.root(P(B.row0),0); B.path[B.root]=(); S=[(0.,B.root)]; F=S; seen={L.hash(B.root)}
    for _ in range(depth):
        N=[]
        for c,st in F:
            a,b,p,_=B.kids(st)
            for k,j,q in zip(a,b,p):
                h=L.hash(int(j))
                if h not in seen: seen.add(h); N.append((c+float(q),int(j)))
        F=sorted(N)[:cap-len(S)]; S+=F
        if len(S)>=cap: break
    return S
def relations(B,rows,mino=30,mind=8,cap=400000):
    """rows: problem -> its answers. -> every agreement between holes of two problems"""
    L.reset(); B.kc={}; B.hc={}; B.path={}; L.rclear(); pb=np.array(B.lp[:KIN],np.float32); t=time.process_time()
    for n,row in rows.items():
        for c,st in states(B,row): assert L.rgather(st,n,ct.c_float(c),P(pb),KIN,mino,mind)>=0
    t1=time.process_time(); o=np.empty(5*cap,np.int32); k=ct.c_int64(); n=L.rmatch(P(ANCH),len(ANCH),mino,mind,2000,P(o),cap,ct.byref(k)); o=o[:5*n].reshape(-1,5); o=np.unique(o,axis=0) if n else o; s=dict(holes=L.rcount(),tests=k.value,agree=len(o),gather=round(t1-t,1),match=round(time.process_time()-t1,1)); return o,s
def hole(i): a=(ct.c_int*4)(); p=ct.c_float(); L.rhole(int(i),a,ct.byref(p)); return a[0],a[1],a[2],a[3],p.value
def table_(i): U=np.empty(WW,np.int32); Y=U.copy(); n=L.rtable(int(i),P(U),P(Y)); return {val(int(u)):val(int(y)) for u,y in zip(U[:n],Y[:n])}
