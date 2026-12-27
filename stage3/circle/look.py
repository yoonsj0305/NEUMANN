"""Open explanations and their judges. A state: outside steps taken off. A hole: a state and a known program before the hidden call, and what the hole must then do.
The search sees only answers of the problem. `truth` knows the hidden program and is used for scoring the search afterwards, never inside it."""
from hole import *
import zlib,math; WIDE=100; NOG,KB,DEPTH,BEAM=1024,1000,3,20
FL=ct.CDLL(H0+"/eng/follow.so"); NQ=L.nq(); FSH=I32([(1,1),(2,1),(1,2),(2,2),(3,1),(1,3),(1,1),(2,1),(1,2),(2,2)]); FNB=6
f32=lambda n:np.empty(n,np.float32)
class Table:
    """many tables in one block: which[i] is the program before the hole, off[i]:off[i+1] its places"""
    def __init__(s,which,off,wide,U,Y): s.which,s.off,s.wide,s.U,s.Y,s.n=which,off,wide,U,Y,len(which)
class Bench:
    def __init__(s,X,shelf=True): s.X=X; places(X[85:]); L.setplaces(P(Sp.PL_)); (L.clearlaws(),L.clearrules(),setattr(s,"nshelf",L.shelf(100000,8)),L.reset(),operands(),setattr(s,"mark",L.nvals())) if shelf else None; s.lp=np.array([math.log2(i+1) for i in range(100001)])
    def start(s,row): L.reset(); s.row0=I32(row); s.root=L.root(P(s.row0),0); s.kc={}; s.hc={}; s.path={s.root:()}; return s.root
    def kids(s,st):
        """(steps, states, price in bits of each step, cpu)"""
        if st not in s.kc:
            t=time.process_time(); a=np.empty(4200,np.int32); b=a.copy(); n=L.kids(int(st),MIN,NOG,P(a),P(b),4200); a,b=a[:n].copy(),b[:n].copy(); c=np.where(a<NU,math.log2(17),math.log2(17)+s.lp[np.maximum(a-2*NU,0)%NG]); s.kc[st]=(a,b,c,time.process_time()-t); [s.path.__setitem__(int(j),s.path[st]+(int(k),)) for k,j in zip(a,b)]
        return s.kc[st]
    def holes(s,st):
        if st not in s.hc:
            t=time.process_time(); cap=KB*WW; w=np.empty(KB,np.int32); o=np.empty(KB+1,np.int32); wd=w.copy(); U=np.empty(cap,np.int32); Y=U.copy(); n=L.holes(int(st),KB,MIN,P(w),P(o),P(wd),P(U),P(Y),KB); m=int(o[n]); s.hc[st]=(Table(w[:n].copy(),o[:n+1].copy(),wd[:n].copy(),U[:m].copy(),Y[:m].copy()),time.process_time()-t)
        return s.hc[st]
    def own(s,S):
        """the states themselves as tables, only what is known for sure"""
        o=[0]; U=[]; Y=[]; r=np.empty(WW,np.int32)
        for st in S: L.single(int(st),P(r)); L.slim(int(st)); q=np.nonzero(r>=0)[0]; U.append(Sp.PL_[q]); Y.append(r[q]); o.append(o[-1]+len(q))
        return Table(np.zeros(len(S),np.int32),I32(o),np.zeros(len(S),np.int32),I32(np.concatenate(U)) if U else I32([]),I32(np.concatenate(Y)) if Y else I32([]))
    def pairs(s,T,i): return [(val(int(u)),val(int(y))) for u,y in zip(T.U[T.off[i]:T.off[i+1]],T.Y[T.off[i]:T.off[i+1]])]
    def wrap(s,st,b): a=list(s.path[st]); q=shelf_prog(int(b)); return lambda m:through(a,sub(m,q))
# ---------------------------------------------------------------- judges: bits still to pay, smaller is better. T: tables, c: bits already paid for the surroundings, hole: is it a hole or a state on the way
def lens(T): p=(ct.c_void_p*3)(); L.bytes_of(ct.byref(p,0),ct.byref(p,8),ct.byref(p,16)); return p
def ylen(T): p=lens(T); a=np.ctypeslib.as_array(ct.cast(p[2],ct.POINTER(ct.c_uint8)),(L.nvals(),)); return a[T.U].astype(int),a[T.Y].astype(int)
def seg(v,T): c=np.concatenate([[0.],np.cumsum(v)]); return c[T.off[1:]]-c[T.off[:-1]]
class Order:                                                                                            # the engine's own order: only how many ways there were
    name="order now"
    def __call__(s,T,c,u,hole): return u
class Short:
    name="short first"
    def __call__(s,T,c,u,hole): return c
class Size:
    name="size"
    def __call__(s,T,c,u,hole): lu,ly=ylen(T); n=np.maximum(np.diff(T.off),1); return c+2*WW*seg(ly,T)/n+2*(WW-n)
class Zip:
    name="compress"
    def __call__(s,T,c,u,hole):
        Y=[val(int(y)) for y in T.Y]; U=[val(int(y)) for y in T.U]; out=[]
        for a,b in zip(T.off[:-1],T.off[1:]):
            q=b"".join(bytes(z)+b"\x05" for z in U[a:b]); w=b"".join(bytes(x)+b"\x06"+bytes(z)+b"\x05" for x,z in zip(U[a:b],Y[a:b])); out.append(8*(len(zlib.compress(w,6))-len(zlib.compress(q,6)))*WW/max(b-a,1))
        return c+np.array(out)
class Follow:
    """the exact part, with partial credit: bits of the answers no small machine follows, and the size of the machine"""
    name="exact, partial"
    def __init__(s,budget=1500): s.b=budget
    def __call__(s,T,c,u,hole):
        if not T.n: return np.zeros(0)
        p=lens(T); f=np.empty(T.n,np.int32); z=f.copy(); FL.follow(ct.c_void_p(p[0]),ct.c_void_p(p[1]),ct.c_void_p(p[2]),P(T.U),P(T.Y),P(T.off),T.n,P(FSH),len(FSH),FNB,ct.c_int64(s.b),P(f),P(z)); lu,ly=ylen(T); out=np.empty(T.n)
        for i in range(T.n): a,b=T.off[i],T.off[i+1]; o=np.lexsort((T.U[a:b],lu[a:b])); y=ly[a:b][o][lu[a:b][o]>0]; out[i]=(2*y[f[i]:]+1).sum()*WW/max(b-a,1)+3*z[i]
        s.far=f; return c+out
class Whole(Follow):
    """the same part and the same work, but no partial credit: a table is followed to the end or it is worth nothing"""
    name="exact, all or nothing"
    def __call__(s,T,c,u,hole):
        if not T.n: return np.zeros(0)
        super().__call__(T,c,u,hole); lu,_=ylen(T); return c+np.where(s.far>=seg(lu>0,T),0,1e4)
def facts_(T): F=f32((len(T.U),NQ)); L.lookmany(P(T.U),P(T.Y),P(T.off),T.n,P(F)); return F
def extra(T,c,u,hole): n=np.diff(T.off); return np.stack([c/10,u/10,n/64.,T.wide/64.,np.full(T.n,float(hole)),np.log2(T.which+1)/10],1).astype(np.float32)
class Learned:
    """one value for each table. kind: linear (averages of the facts by length of the question, no nonlinearity) | network | untaught network (only its last layer was fitted)"""
    def __init__(s,kind,W): s.name=kind; s.W=W
    def rep(s,F,T):
        n=np.maximum(np.diff(T.off),1)[:,None]
        if s.name=="linear":
            lu,_=ylen(T); return np.concatenate([np.add.reduceat(np.concatenate([F*m[:,None],np.zeros((1,F.shape[1]),np.float32)]),T.off[:-1],0)/n for m in(lu>=0,lu<=2,lu>=4)],1)
        h=np.tanh(F@s.W["A"]+s.W["a"]); h=np.tanh(h@s.W["B"]+s.W["b"]); z=np.concatenate([h,np.zeros((1,h.shape[1]),np.float32)]); return np.concatenate([np.add.reduceat(z,T.off[:-1],0)/n,np.maximum.reduceat(z,T.off[:-1],0),np.minimum.reduceat(z,T.off[:-1],0)],1)
    def __call__(s,T,c,u,hole):
        if not T.n: return np.zeros(0)
        z=np.concatenate([s.rep(facts_(T),T),extra(T,c,u,hole)],1); k="h" if hole else "s"
        if s.name=="network": z=np.tanh(z@s.W["C"+k]+s.W["c"+k])
        return -(z@s.W["D"+k])[:,0]
class Mix:
    """a sum of ranks of two judges"""
    def __init__(s,a,b): s.a,s.b,s.name=a,b,a.name+" + "+b.name
    def __call__(s,*z): r=lambda v:np.argsort(np.argsort(v,kind="stable")); return r(s.a(*z))+r(s.b(*z)) if z[0].n else np.zeros(0)
# ---------------------------------------------------------------- the search
def search(B,J,beam=BEAM,depth=DEPTH,seen_far=False):
    """states kept at every depth and the best holes at every depth, with the cpu this judge would have needed alone"""
    cpu=0.; keep=[(0.,0.,B.root)]; out=[]
    for d in range(depth+1):
        H=[]; 
        for c,u,st in keep:
            T,t=B.holes(st); cpu+=t; t=time.process_time(); 
            if T.n:
                cc=c+B.lp[T.which]; uu=u+math.log(T.n+1); uu=np.full(T.n,uu); v=J(T,cc,uu,True); H+=[(float(v[i]),float(cc[i]),st,int(T.which[i]),i) for i in (np.argsort(v,kind="stable")[:beam] if T.n>beam else range(T.n))]
            cpu+=time.process_time()-t
        H.sort(key=lambda z:z[:2]); K=[]; dup=set()
        for h in H:
            T=B.holes(h[2])[0]; a,b=T.off[h[4]],T.off[h[4]+1]; key=(T.U[a:b].tobytes(),T.Y[a:b].tobytes())
            if key in dup: continue
            dup.add(key); K.append(h)
            if len(K)==beam: break
        out.append(dict(states=[st for _,_,st in keep],holes=K))
        if d==depth: break
        N=[]; hs=set()
        for c,u,st in keep:
            a,b,pr,t=B.kids(st); cpu+=t
            for k,j,p in zip(a,b,pr):
                h=L.hash(int(j))
                if h not in hs: hs.add(h); N.append((c+p,u+math.log(len(a)+1),int(j)))
        if not N: break
        t=time.process_time(); T=B.own([j for _,_,j in N]); v=J(T,np.array([c for c,_,_ in N]),np.array([u for _,u,_ in N]),False); o=np.argsort(v,kind="stable")[:beam]; keep=[N[i] for i in o]; cpu+=time.process_time()-t
    return out,cpu
def truth(B,flat,M):
    """the right way in these terms: [state hashes by depth], the program before the hole; or why it cannot be written down"""
    out,below,h=true_path(flat,M); st=B.root; way=[L.hash(st)]
    if len(out)>DEPTH: return None,"outside too deep"
    r=I32([vid(v) if (v:=G.safe(below,x,[])) is not None else -1 for x in B.X]); o=np.empty(64,np.int32); k=o[:L.onshelf(P(r),P(o),64)]
    if not len(k) or min(k)>=KB: return None,"inside out of reach"
    inside=int(min(k))
    for q in out:
        if isinstance(q,str): s_=UN.index(q)
        else:
            r=I32([vid(v) if (v:=G.safe(q[2],x,[])) is not None else -1 for x in B.X]); k=o[:L.onshelf(P(r),P(o),64)]
            if not len(k) or min(k)>=NOG: return None,"operand out of reach"
            s_=2*NU+2*NG*BI.index(q[0])+NG*q[1]+int(min(k))
        st=L.peel(st,s_,MIN)
        if st<0: return None,"too little left"
        B.path[st]=(); way.append(L.hash(st))
    T,_=B.holes(st); i=np.nonzero(T.which==inside)[0]
    if not len(i): return None,"too little left"
    a,b=T.off[i[0]],T.off[i[0]+1]; return (way,(T.U[a:b].tobytes(),T.Y[a:b].tobytes()),(st,int(i[0]))),"written down"
def survive(B,out,way,hole):
    """is the right way there at every depth, and its hole among the best at the last one?"""
    for d,h in enumerate(way):
        if d>=len(out) or h not in {L.hash(int(s)) for s in out[d]["states"]}: return d,False
    d=len(way)-1
    for z in out[d]["holes"]:
        T=B.holes(z[2])[0]; a,b=T.off[z[4]],T.off[z[4]+1]
        if (T.U[a:b].tobytes(),T.Y[a:b].tobytes())==hole: return d+1,True
    return d+1,False
