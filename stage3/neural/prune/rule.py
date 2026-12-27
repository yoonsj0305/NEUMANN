"""A made operation as plain data. What an element can say of itself: its symbol and whether it stands on an even place from the front and from the back. Then:
  relations      is there anyone before (after) me with whom ... holds?          yes/no tables; a second layer may ask about what the first found
  stay           how many copies of me are written (0, 1, 2)
  order          of two elements, who is written first
  rewrite        what is written instead of my symbol
Every table has a fixed number of cells, whatever the length of the list. `shrink` keeps throwing parts away while the table is still answered: what is left is the smallest rule found."""
from space import *
class RuleC(ct.Structure): _fields_=[("nb1",ct.c_int32),("nb2",ct.c_int32),("side",ct.c_int32*8),("rel1",ct.c_uint8*(8*256)),("rel2",ct.c_uint8*(4*65536)),("cnt",ct.c_uint8*4096),("cls",ct.c_uint8*4096),("ord",ct.c_uint8*65536),("map",ct.c_uint8*4)]
assert L.rulesize()==ct.sizeof(RuleC)
HASH=np.random.default_rng(0).integers(1,1<<40,256); ST=np.arange(4096); PAIR=np.arange(65536)
class Rule:
    def __init__(s,nb1,nb2,side,rel1,rel2,cnt,cls,ord_,map_): s.nb1,s.nb2=nb1,nb2; s.side=list(side)+[0]*(8-len(side)); s.rel1=np.zeros((8,256),np.uint8); s.rel1[:nb1]=rel1; s.rel2=np.zeros((4,65536),np.uint8); s.rel2[:nb2]=rel2 if nb2 else 0; s.cnt,s.cls,s.ord,s.map=[np.array(a,np.uint8) for a in(cnt,cls,ord_,map_)]; s._c=None
    def copy(s): r=Rule.__new__(Rule); r.nb1,r.nb2,r.side=s.nb1,s.nb2,list(s.side); r.rel1,r.rel2,r.cnt,r.cls,r.ord,r.map=[a.copy() for a in(s.rel1,s.rel2,s.cnt,s.cls,s.ord,s.map)]; r._c=None; return r
    def c(s):
        if s._c is None:
            q=RuleC(); q.nb1,q.nb2=s.nb1,s.nb2; q.side[:]=s.side
            for n in("rel1","rel2","cnt","cls","ord","map"): a=np.ascontiguousarray(getattr(s,n)); ct.memmove(getattr(q,n),a.ctypes.data,a.size)
            s._c=q
        return s._c
    def __call__(s,x): o=(ct.c_uint8*4096)(); n=L.ruleraw(ct.byref(s.c()),bytes(x),len(x),o,4000); return None if n<0 else tuple(o[:n])
    def parts(s):
        """what the rule still depends on"""
        nb=s.nb1+s.nb2; out=[]
        cu=[t for t in range(nb) if (s.cnt[ST]!=s.cnt[ST&~(16<<t)]).any()]; cp=[n for n,b in(("front",2),("back",1)) if (s.cnt!=s.cnt[ST&~b]).any()]; live=np.unique(s.cls); M=s.ord.reshape(256,256)[np.ix_(live,live)]; o="same" if M.all() else "reversed" if not M.any() else "by"
        ox=o; ou=[]
        if o=="by":
            z=s.ord.reshape(256,256)[np.ix_(np.arange(256),live)]@HASH[:len(live)]; y=HASH[:len(live)]@s.ord.reshape(256,256)[live]; K,K2=z[s.cls[ST]],y[s.cls[ST]]; dep=lambda m:(K!=K[ST&~m]).any() or (K2!=K2[ST&~m]).any(); ou=[t for t in range(nb) if dep(16<<t)]+[n for n,b in(("front",2),("back",1)) if dep(b)]
        used=set(cu)|{t for t in ou if isinstance(t,int)}; d2=[t for t in used if t>=s.nb1]
        for t in d2:
            q=s.rel2[t-s.nb1]
            for u in range(s.nb1):
                m=(16<<u)
                if (q!=q[PAIR&~m]).any() or (q!=q[PAIR&~(m<<8)]).any(): used.add(u)
        return dict(relations=sorted(used),stay="all" if (s.cnt==1).all() else "some",stay_parity=cp,order=o,order_uses=ou,rewrite=s.map.tolist()!=[0,1,2,3])
    def size(s):
        if getattr(s,"_z",None) is None: s._z=s.size_()
        return s._z
    def size_(s): p=s.parts(); return 2*len(p["relations"])+(p["stay"]!="all")+2*len(p["stay_parity"])+dict(same=0,reversed=1,by=2)[p["order"]]+len(p["order_uses"])+p["rewrite"]
class Data:
    """a table of examples, packed for the exact part"""
    def __init__(s,xs,ys): s.n=len(xs); s.x=b"".join(map(bytes,xs)); s.y=b"".join(map(bytes,ys)); s.xs=I32(np.cumsum([0]+[len(a) for a in xs])); s.ys=I32(np.cumsum([0]+[len(a) for a in ys]))
    def fit(s,r,stop=1): return L.fits(ct.byref(r.c()),s.x,P(s.xs),s.y,P(s.ys),s.n,stop)
    def all(s,r): return s.fit(r)==s.n
def shrink(r,D):
    """throw parts away while everything is still answered"""
    if not D.all(r): return None
    def tries(r):
        nb=r.nb1+r.nb2; z=r.copy(); z.map=np.arange(4,dtype=np.uint8); yield z
        z=r.copy(); z.cnt[:]=1; yield z
        z=r.copy(); z.ord[:]=1; yield z
        z=r.copy(); z.ord[:]=0; yield z
        for b in(2,1):                                                              # parity, everywhere at once
            for keep in(0,b):
                f=lambda i,m:(i&~m)|(m if keep else 0); z=r.copy(); z.cnt=r.cnt[f(ST,b)]; z.cls=r.cls[f(ST,b)]; k=np.arange(256); z.rel1=r.rel1[:,f(f(k,b),b*16)]; z.rel2=r.rel2[:,f(f(PAIR,b),b*256)]; yield z
        for t in range(nb-1,-1,-1):
            for on in(0,1): m=16<<t; f=lambda i,m=m:(i|m) if on else (i&~m); z=r.copy(); z.cnt=r.cnt[f(ST)]; z.cls=r.cls[f(ST)]; z.rel2=(r.rel2[:,(PAIR|m|(m<<8)) if on else (PAIR&~m&~(m<<8))]) if t<r.nb1 and r.nb2 else z.rel2; yield z
        x=ST&12                                                                      # the order by the symbol alone
        z=r.copy(); z.cls=r.cls[x]; yield z
        z=r.copy(); z.cnt=r.cnt[x]; yield z
    go=True
    while go:
        go=False; base=r.size()
        for z in tries(r):
            if D.all(z) and z.size()<base: r=z; go=True; break
    return r
def atoms(r):
    """a rule falls apart exactly: who stays, then in which order, then what is written. Order can stand alone only when it depends on the symbol alone"""
    p=r.parts(); out=[]; one=lambda **k:(lambda z:[setattr(z,a,b) for a,b in k.items()] and z)(r.copy()); I=np.arange(4,dtype=np.uint8); free=p["order"]=="reversed" or (p["order"]=="by" and (r.cls==r.cls[ST&12]).all())
    if p["stay"]!="all" and (free or p["order"]=="same"):
        out.append(("stay",one(ord=np.ones(65536,np.uint8),map=I)))
        if p["order"]!="same": out.append(("order",one(cnt=np.ones(4096,np.uint8),map=I)))
    elif p["stay"]!="all" or p["order"]!="same": out.append(("order" if p["stay"]=="all" else "stay and order",one(map=I)))
    if p["rewrite"]: out.append(("rewrite",one(cnt=np.ones(4096,np.uint8),ord=np.ones(65536,np.uint8))))
    return out
def made(r):
    """give the rule a place among the operations of the language"""
    n=f"R{len(MADE)}"; assert len(MADE)<NR; MADE[n]=r; G.UNARY[n]=r; return n
def forget():
    for n in list(MADE): del MADE[n]; del G.UNARY[n]
def install():
    """tell the exact part about all made operations (their inverses are tabulated by running them)"""
    L.clearrules()
    for r in MADE.values(): (L.addrule if isinstance(r,Rule) else L.addmach)(ct.byref(r.c()))
