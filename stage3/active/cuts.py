"""Check 0. For every problem the old loop left unsolved: is there a middle that experiments reveal?   f = A( T( B(x) ), x ),  A and B at most five known words each, T a table of at most 32 beginnings and 32 endings.
Looks at the hidden program (a ceiling, not an ability). Four steps, each counted apart:
  there      such a T closes when T itself could be asked, and it is right on 300 long lists it never saw
  seen       the same T, asked only through the problem: for a wanted question u some x with B(x)=u is asked and A is undone; a cell that cannot be undone to one value stays unknown
  alone      no hidden program at all: the problem itself, as it stands, closes (A and B empty). This is found, not given.
  pieces     (looser) several closed tables under a skeleton of known words"""
import sys,os,json,time,itertools; HA=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HA+"/../neural/deep"]
from engine import *; import worlds as WO; from table import *; from scan import undump
r_=random.Random("judge self"); LG=[tuple(r_.randrange(4) for _ in range(r_.randint(*a))) for a,n in(((6,20),200),((30,60),60),((100,200),40)) for _ in range(n)]
def names(p,a=None): a=[] if a is None else a; (p!="x" and (a.append(p[0]),[names(c,a) for c in p[1:]])); return a
def put(q,z): return z if q=="x" else (q[0],)+tuple(put(c,z) for c in q[1:])
def flat(p,hid,own):
    """laws are written out, but one the old loop had solved stays one known word"""
    if p=="x": return "x"
    if p[0]=="I": z=flat(p[2],hid,own); return (f"K{p[1]}",z) if p[1] in own else put(flat(hid[p[1]],hid,own),z)
    return (p[0],)+tuple(flat(c,hid,own) for c in p[1:])
# ---- undoing known words. None: more than can be listed
def back(o,v):
    if o=="rev": return {v[::-1]}
    if o=="rotl": return {v[-1:]+v[:-1]}
    if o=="rotr": return {v[1:]+v[:1]}
    if o=="inc": return {tuple((a+3)%4 for a in v)}
    if o=="dup": return {v[::2]} if len(v)%2==0 and v[::2]==v[1::2] else set()
    if o=="tail": return {(a,)+v for a in range(4)}|({()} if not v else set())
    if o=="init": return {v+(a,) for a in range(4)}|({()} if not v else set())
    if o=="sort": return set(itertools.permutations(v)) if list(v)==sorted(v) and len(v)<=4 else None if list(v)==sorted(v) else set()
    if o in("head","last","dedup"): return {()} if not v else None
    if o in("evens","odds"):
        k=len(v); out=set()
        for m in((k-1,k) if o=="evens" else (k,k+1)):
            if m<0: continue
            if m>2: return None
            for z in itertools.product(range(4),repeat=m): a,b=(v,z) if o=="evens" else (z,v); out.add(tuple(c for i in range(max(len(a),len(b))) for q in(a,b) for c in q[i:i+1]))
        return out
    return None
def rest(o,side,y,g):
    m=len(y)-len(g)
    if m<0: return None
    if o=="cat": return (y[:m] if y[m:]==g else None) if side==0 else (y[len(g):] if y[:len(g)]==g else None)
    a,b=[],[]; n=[m,len(g)] if side==0 else [len(g),m]; it=iter(y)
    for i in range(max(n)):
        for z,t in((0,a),(1,b)):
            if i<n[z]: t.append(next(it))
    u,v=(a,b) if side==0 else (b,a); return tuple(u) if tuple(v)==g else None
def some(p,u,k=6):
    """a few questions x that the known program p turns into u"""
    if p=="x": return [u]
    out=[]
    if len(p)==2:
        o=p[0]; c=back(o,u)
        if c is None: c={"head":[u+z for z in((),(0,),(1,2))],"last":[z+u for z in((),(0,),(1,2))],"dedup":[u],"sort":[u],"evens":[tuple(a for b in u for a in(b,z))[:n] for z in(0,1) for n in(2*len(u)-1,2*len(u))],"odds":[tuple(a for b in u for a in(z,b)) for z in(0,1)]}.get(o,[])
        for v in sorted(c,key=len)[:8]: out+=some(p[1],v,2)
    else:
        for n in range(len(u)+1):
            for q,part in((p[1],u[:n] if p[0]=="cat" else u[0:2*n:2]+u[2*n:] if n<=len(u)-n else u[0:2*(len(u)-n):2]+u[2*(len(u)-n):]),): out+=some(q,part,2)
            if len(out)>40: break
    good=[]
    for x in dict.fromkeys(out):
        if G.safe(p,x,[])==u: good.append(x)
        if len(good)==k: break
    return good
def through_A(out,x,y):
    """what the middle must have answered, as a set; None if that is too much to list"""
    S={y}
    for o in out:
        N=set()
        for v in S:
            if isinstance(o,str): q=back(o,v)
            else: g=G.safe(o[2],x,[]); z=rest(o[0],o[1],v,g) if g is not None else None; q=set() if z is None else {z}
            if q is None: return None
            N|=q
        S=N
        if len(S)>256: return None
    return S
class Prob:
    def __init__(s,f,unknown): s.f,s.U=f,unknown; s.memo={}
    def table(s,T):
        """can T, if it could be asked itself, be held? -> Table"""
        if T not in s.memo:
            t=Table(lambda X:[G.safe(T,x,[]) for x in X])
            if t.learn() and not all(t.run(x)==G.run(T,x,[]) for x in LG): t.ok=False; t.why="wrong on long lists"
            s.memo[T]=t
        return s.memo[T]
    def cuts(s):
        """(words of A, words of B, steps of A from the outside, T over x, B)"""
        out=[]; p=s.f; A=[]; un=lambda q:any(n in s.U for n in names(q)); wa=0
        while True:
            subs=set()
            def walk(q):
                if q=="x": return
                if not un(q): subs.add(q)
                [walk(c) for c in q[1:]]
            walk(p); subs.add("x")
            def over(q,b): return "x" if q==b else None if q=="x" else (lambda z:None if None in z else (q[0],)+tuple(z))([over(c,b) for c in q[1:]])
            for b in subs:
                T=over(p,b)
                if T is not None and T!="x" and len(names(b))<=5: out.append((wa,len(names(b)),list(A),T,b))
            if p[0] in s.U: break
            if len(p)==2: A.append(p[0]); wa+=1; p=p[1]
            else:
                l,r=un(p[1]),un(p[2])
                if l and r: break
                k=1 if l else 2; A.append((p[0],k-1,p[3-k])); wa+=1+len(names(p[3-k])); p=p[k]
            if wa>5: break
        return sorted(out,key=lambda z:(z[0]+z[1],len(names(z[3]))))
    def pieces(s):
        """fewest known words that must stand outside closed tables, and how many tables"""
        @functools.lru_cache(None)
        def best(q):
            if q=="x": return (0,0)
            if any(n in s.U for n in names(q)) and s.table(q).ok: return (0,1)
            z=[best(c) for c in q[1:]]; own=(sum(a for a,_ in z)+(q[0] not in s.U),sum(b for _,b in z)+(q[0] in s.U)); return own if q[0] not in s.U or s.table((q[0],"x")).ok else (99,99)
        return best(s.f)
KP={}                                                                                                   # what the solved answers are, written out
def spell(p): return "x" if p=="x" else put(KP[p[0]],spell(p[1])) if p[0] in KP else (p[0],)+tuple(spell(c) for c in p[1:])
def asked_through(f,out,b):
    """answers of the middle, only by asking the problem"""
    b=spell(b); o2=[]
    for o in out:                                                                                       # a solved answer outside can be undone if it is a chain
        if isinstance(o,str) and o in KP:
            q=spell((o,"x")); c=[]
            while q!="x" and len(q)==2: c.append(q[0]); q=q[1]
            o2+=c if q=="x" else [o]
        else: o2.append(o)
    out=o2
    n=[0]; seen=set()
    def ask(X):
        R=[]
        for u in X:
            S=None
            for x in some(b,u,4):
                seen.add(x); y=G.safe(f,x,[]); q=None if y is None else through_A(out,x,y)
                if q is None: continue
                S=q if S is None else S&q
                if len(S)==1: break
            R.append(next(iter(S)) if S and len(S)==1 else None)
        return R
    return ask,seen
def whole(out,t,b,x):
    u=G.run(b,x,[]) if b!="x" else x; v=t.run(u)
    if v is None: return None
    for o in reversed(out):
        if isinstance(o,str): v=G.UNARY[o](v)
        else: g=G.run(o[2],x,[]) if o[2]!="x" else x; v=G.BINARY[o[0]](v,g) if o[1]==0 else G.BINARY[o[0]](g,v)
    return tuple(v)
def world(fold,w,res):
    WO.F=lambda n:f"{fold}/{n}.json"; d,M,C,hid=WO.build(w); po=[i for i,c in enumerate(C) if c[1]]; q=json.load(open(res)); right={int(n) for n,v in q["solved"].items() if v is True or (isinstance(v,dict) and v["right"])}; own={po[n] for n in right}; G.UNARY.update(M); found=set()
    for m in q.get("made",[]):                                                                  # a hidden operation the old loop had made is known
        try:
            z=eval(m["parts"]) if isinstance(m["parts"],str) else m["parts"]
            for h,r in M.items():
                if z.get("carried") and r.parts()==z: found.add(h)
        except Exception: pass
    K={i:flat(hid[i],hid,set()) for i in own}
    for i,p in K.items(): G.UNARY[f"K{i}"]=lambda x,p=p:G.run(p,x,[]); KP[f"K{i}"]=p
    U=set(M)-found; P={}
    for n,i in enumerate(po): f=flat(C[i][2],hid,own-{i}); P[n]=(f,flat(C[i][2],hid,set()),n in right)
    return M,U,found,P
def small(t): return t.size() is not None and max(t.size())<=3
if __name__=="__main__":
    fold,res,outf=sys.argv[1:4]; OUT=[]
    for w in sys.argv[4:]:
        t0=time.process_time(); M,U,found,P=world(fold,w,res.replace("{w}",w))
        for n,(f,ff,solved) in P.items():
            hidden=any(q in M for q in names(ff)); r=dict(world=w,n=n,solved=solved,hidden=hidden,words=len(names(ff)),said=len(names(f)))
            a=Table(lambda X:[G.safe(f,x,[]) for x in X]); a.learn(); r["alone"]=dict(ok=a.ok and all(a.run(x)==G.run(f,x,[]) for x in LG),closed=a.ok,size=a.size(),asked=a.asked,why=a.why)
            if hidden and not solved:
                p=Prob(f,U if any(q in U for q in names(f)) else set(M)); r["unknown calls"]=sum(q in p.U for q in names(f)); r["there"]=None; r["seen"]=None; k=0
                if r["unknown calls"]:
                    for wa,wb,A,T,b in p.cuts():
                        k+=1; t=p.table(T)
                        if not t.ok: continue
                        z=dict(A=wa,B=wb,T=len(names(T)),size=t.size(),old=small(t),asked=t.asked)
                        if r["there"] is None: r["there"]=z
                        ask,sn=asked_through(f,A,b); t2=Table(ask); t2.learn(); ok=t2.ok and all(whole(A,t2,b,x)==G.run(f,x,[]) for x in LG)
                        if ok: r["seen"]=dict(z,size=t2.size(),asked=len(sn),old=small(t2)); break
                        r.setdefault("not seen",[]).append(t2.why if not t2.ok else "wrong on long lists")
                    r["cuts"]=k; r["pieces"]=p.pieces()
            OUT.append(r)
        L=[r for r in OUT if r["world"]==w and r["hidden"] and not r["solved"]]; print(w,"unsolved",len(L),"known by now",sorted(found),"| there",sum(r["there"] is not None for r in L),"seen",sum(r["seen"] is not None for r in L),"alone",sum(r["alone"]["ok"] for r in L),"| cpu",round(time.process_time()-t0,1),flush=True)
        KP.clear(); [G.UNARY.pop(q) for q in [q for q in G.UNARY if q[0] in "MK"]]
    json.dump(OUT,open(outf,"w"),default=str)
