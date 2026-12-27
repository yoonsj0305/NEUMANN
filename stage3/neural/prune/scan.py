"""A new form: an operation with something carried along, from the front and from the back. Given by people: that something is carried from element to element. Formed: what is carried, when it changes, what it makes the operation write.
`each`: when renaming the symbols changes nothing but the names (an invariance read from the table), one symbol can be looked at alone: every symbol keeps its own small machine that sees only `me again` or `somebody else`.
What a learner has learned (carry.py) is asked out of it and turned into the same kind of machine; it must answer the real table exactly. Only then it is an operation."""
import functools,itertools; from rule import *
KM=ct.CDLL(H+"/mach.so"); MK,MJ=16,8
class MachC(ct.Structure): _fields_=[("kf",ct.c_int32),("kb",ct.c_int32),("each",ct.c_int32),("nf",ct.c_uint8*(MK*4)),("nb",ct.c_uint8*(MJ*4)),("el",ct.c_uint8*(MK*MJ*4)),("es",ct.c_uint8*(MK*MJ*8))]
assert KM.machsize()==ct.sizeof(MachC)==L.machsize2()
class Scan:
    def __init__(s,c): s._c=MachC.from_buffer_copy(bytes(c)); s.kf,s.kb,s.each=c.kf,c.kb,c.each; s.map=np.arange(4)
    def c(s): return s._c
    def __call__(s,x): o=(ct.c_uint8*4096)(); n=KM.machraw(ct.byref(s._c),bytes(x),len(x),o,4000); return None if n<0 else tuple(o[:n])
    def parts(s):
        nf,nb=[np.array(a).reshape(-1,4) for a in(s._c.nf,s._c.nb)]; el=np.array(s._c.el).reshape(MK,MJ,4); es=np.array(s._c.es).reshape(MK,MJ,4,2); A=1 if s.each else 4; return dict(carried=[s.kf,s.kb],each=bool(s.each),front=nf[:s.kf,:2 if s.each else 4].tolist(),back=nb[:s.kb,:2 if s.each else 4].tolist(),writes=[[[int(el[f,b,0])] if s.each else ["".join(map(str,es[f,b,a,:el[f,b,a]])) if el[f,b,a]<3 else "?" for a in range(4)] for b in range(s.kb)] for f in range(s.kf)])
    def size(s): return 1+s.kf*s.kb if s.each else 2*(s.kf*s.kb)+s.kf+s.kb-1
def dump(m): return dict(machine=bytes(m.c()).hex())
def undump(d): return Scan(MachC.from_buffer_copy(bytes.fromhex(d["machine"])))
def flat(T): xs=[a for a,_ in T]; ys=[b for _,b in T]; return b"".join(map(bytes,xs)),I32(np.cumsum([0]+[len(a) for a in xs])),b"".join(map(bytes,ys)),I32(np.cumsum([0]+[len(a) for a in ys]))
SHAPES=I32(sorted([(a,b) for a in range(1,9) for b in range(1,9) if a*b<=12],key=lambda z:(z[0]*z[1],z[0]+z[1],z))); SH1=I32(sorted([(a,b) for a in range(1,5) for b in range(1,5) if a*b<=6],key=lambda z:(z[0]*z[1],z[0]+z[1],z)))
def same_names(T):
    """does renaming symbols only rename the answer?"""
    D=dict(T); n=0
    for p in((1,0,2,3),(0,2,1,3),(0,1,3,2)):
        for x,y in T:
            z=D.get(tuple(p[a] for a in x))
            if z is not None:
                n+=1
                if z!=tuple(p[a] for a in y): return False
    return n>=60
def find(T,each,shapes,budget,cap=40):
    T=sorted([z for z in T if z[0]],key=lambda z:(len(z[0]),z[0])); o=(MachC*cap)(); nod=ct.c_int64(0); X,xs,Y,ys=flat(T); n=KM.smallest(X,P(xs),Y,P(ys),len(T),int(each),P(shapes),len(shapes),ct.c_int64(budget),o,cap,ct.byref(nod)); find.nodes=nod.value; return [Scan(q) for q in o[:n]]
def plausible(T):
    """order kept, at most two written for each: necessary signs only"""
    if len({y for _,y in T})<4: return False
    D=dict(T)
    return all(len(y)<=2*len(x) for x,y in T) and all(D.get((a,))is None or len(D[a,])<=2 for a in range(4))
class Exact:
    """the smallest machine that answers everything"""
    name="exact"; batch=1
    def __init__(s,budget=60000): s.budget=budget
    def __call__(s,tables):
        out=[]
        for T in tables:
            c=[]
            if plausible(T):
                if same_names(T): c=find(T,True,SH1,s.budget)
                c+=find(T,False,SHAPES,s.budget)
            out.append(c)
        return out
SH2=I32([(1,1),(2,1),(1,2),(2,2),(3,1),(1,3),(3,2),(2,3)])
def inside(row,op,budget=40000,cap=40):
    """the smallest machine that gives this table when a known operation comes after it"""
    o=(MachC*cap)(); n=L.inner(P(row),int(op),P(SH2),len(SH2),ct.c_int64(budget),o,cap); return [Scan(q) for q in o[:n]]
