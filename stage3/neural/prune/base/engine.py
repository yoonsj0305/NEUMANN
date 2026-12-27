"""A language that keeps looking for what lies under what it already explained. The loop of grow/, and four more things a table can meet:
  carried   a rule may carry something along the list (scan.py): the form of a rule grows, not only its content
  bridge    a middle nobody was shown: if something small came first, what must come after? that is a new problem
  shared    the same unknown step under two problems: their evidence is put together and it is explained once
  again     a solved problem is explained in every other way; parts that explain more than one thing enter the language on trial
What was there before stays as it was:
  a table nobody can explain yet  ->  say it with the language (shelf)  |  form a rule for it  |  form a rule for one half of it, and what is left is the next table  |  take off one step the language knows, and what is left is the next table
  a rule that holds on all the answers of a real problem  ->  taken apart; what the language cannot say yet becomes a new operation  ->  the shelf, the steps and the known halves all grow
Who forms rules is the only thing that differs between arms. The language starts with cat, il and the input. Never sees hidden laws or the judging inputs."""
import heapq,math,random,json,ast,time,itertools,functools
from rule import *
from scan import Scan,Exact,inside
import space as Sp
from space import OP
TREE=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p)
GIVEN=()                    # operations of people that this run may use
def give(names): global GIVEN; GIVEN=tuple(names); L.setban(np.array([o not in GIVEN for o in UN],np.uint8).ctypes.data_as(ct.c_void_p))
class World:
    def __init__(s,ask,tasks,seed): s.ask,s.tasks,s.seed,s.n=ask,tasks,seed,len(tasks); s.solved={}; s.inv=[]
ALL5=[t for n in range(6) for t in itertools.product(range(4),repeat=n)]
def questions(seed): r=random.Random(f"questions:{seed}"); return ALL5[:85]+[ALL5[i] for i in r.sample(range(85,len(ALL5)),43)]            # the same 128 questions as before
def writes(T):
    """what is written instead of each symbol, read from the lists made of one symbol; None if that is not one thing"""
    M={}
    for x,y in T:
        if y and len(set(x))==1 and (len(set(y))>1 or M.setdefault(x[0],y[0])!=y[0]): return None
    return M
def ok_table(T):
    """could one rule say it at all? necessary signs only: copies of one element stand together, at most two each"""
    M=writes(T)
    if M is None or len({y for _,y in T})<4: return False
    for x,y in T:
        if len(y)>2*len(x): return False
        if len(M)==4 and any(y.count(c)>2*sum(M[a]==c for a in x) for c in set(y)): return False
        if len(set(x))==len(x) and len(set(M.values()))==4 and sum(1 for _ in itertools.groupby(y))>len(set(y)): return False
    return True
def written(mp): return Rule(0,0,[],0,0,np.ones(4096),ST&15,np.ones(65536),mp)
class Grow:
    def __init__(s,w,cpu,search=None,learner=None,strike=None,M=100000,reuse=True,half=True,share=.5,give_back=True,log=lambda *a:None,never=(),factor=True,carry=None,bridge=True,shared=True,again=True):
        s.C=carry; s.bridge=bridge; s.shared=shared; s.again=again; s.trial={}; s.pool=None; s.rival={}; s.dead=set(); s.joint=[]; s.done_again={}; s.trows={}
        s.factor=factor; s.w,s.cpu,s.S,s.N,s.E,s.M,s.reuse,s.half,s.share,s.give_back,s.log,s.never=w,cpu,search,learner,strike,M,reuse,half,share,give_back,log,set(never); s.X=questions(w.seed); s.A=[[w.ask(i,x) for x in s.X] for i in range(w.n)]; s.found=[]; s.made=[]; s.private={}; s.hard=[]; s.hn=0; s.seen=set(); s.beh=set(); s.tN=s.tF=0.; s.taken=[]
        s.stat=dict(rounds=0,states=0,**{"formed on":0},tables=0,quick=0,full=0,struck=0,halves=0,learned=0,learned_fit=0,refuted=0,carried=0,unsure=0,bridged=0,shared=0,again=0); places(s.X[85:]); s.ids=[I32([vid(y) for y in a]) for a in s.A]; s.cx=Ctx(); s.whole=[s.cx.add(i,(),"x") for i in range(w.n)]
        for i in range(w.n): e=[z for k in("test","valid","train") for z in w.tasks[i][k]]+[(x,y) for x,y in zip(s.X,s.A[i]) if y is not None]; L.problem(i,P(I32([vid(a) for a,_ in e])),P(I32([vid(b) for _,b in e])),len(e))
        s.probe=random.Random("probe"); s.probe=[tuple(s.probe.randrange(4) for _ in range(s.probe.randint(5,22))) for _ in range(60)]; r_=random.Random("far"); s.far=s.probe+[tuple(r_.choice(c) for _ in range(r_.randint(6,40))) for _ in range(140) for c in [r_.sample(range(4),r_.randint(1,4))]]; s.base=L.nvals(); s.pl=Sp.PL_; s.materials()
    def t(s): return time.process_time()
    def materials(s): rewind(s.base); L.setplaces(P(s.pl)); s.S and s.S.shelf(); s.floor=L.nvals()
    def open_(s): o=np.zeros(64,np.uint8); o[[i for i in range(s.w.n) if i not in s.w.solved]]=1; return o
    # ---------------------------------------------------------------- a whole program is true if it answers everything its problem ever answered
    def holds(s,i,p): return G.verify(p,s.w.tasks[i],s.w.inv) and all(G.safe(p,x,s.w.inv)==y for x,y in zip(s.X,s.A[i]) if y is not None)
    def accept(s,i,p,how,via=()):
        if s.t()>s.cpu or i in s.w.solved or not s.holds(i,p) or not s.decided(i,p): return False
        s.w.solved[i]=p; s.found.append(dict(problem=i,how=how,at=round(s.t(),1),prog=repr(p),uses=sorted(s.deep(p)),via=sorted(via))); s.log("  +",i,how,round(s.t(),1),p); s.new=True
        if s.reuse and not any(o in s.private for o in s.deep(p)):
            b=tuple(G.safe(p,x,s.w.inv) for x in s.probe)
            if b not in s.beh: s.beh.add(b); s.w.inv.append(p)
        return True
    def decided(s,i,p):
        """an operation that one problem left undecided among rivals may be used elsewhere only if there no rival would do: then the second problem has decided what the first could not"""
        for o in [o for o in s.deep(p) if o in s.rival]:
            z=s.rival[o]
            if z["home"]==i or o in s.dead: return False
            y=[G.safe(p,x,s.w.inv) for x in s.far]
            for a in z["all"]:
                if a!=o and a not in s.dead: q=swap(p,o,a); q=q if s.holds(i,q) else None
                else: q=None
                if q is not None and [G.safe(q,x,s.w.inv) for x in s.far]!=y: return False
            s.joint.append(dict(operation=o,home=z["home"],decided_by=i,rivals=len(z["all"]),at=round(s.t(),1))); s.log("  ==",o,"left open by",z["home"],"decided by",i); s.dead|={a for a in z["all"] if a!=o}
            for a in z["all"]: s.rival.pop(a,None)
        return True
    def open_rivals(s,i,R,how,via):
        """what one problem cannot decide is kept as several operations on trial"""
        if not s.shared or not s.reuse or any(z["home"]==i for z in s.rival.values()) or len(MADE)>NR-9 or len({z["home"] for z in s.rival.values()})>=3: return
        D={}
        for r in R: b=tuple(r(x) for x in s.far); D.setdefault(b,r) if sum(v is None for v in b)<40 else None
        if len(D)<2: return
        N=[made(r) for r in list(D.values())[:5]]
        for n in N: s.rival[n]=dict(home=i,all=N); q=MADE[n]; s.made.append(dict(name=n,kind="carried",size=q.size(),parts=q.parts(),at=round(s.t(),1),problem=i,how=how,by="undecided",via=sorted(via)))
        s.log("  ??",N,"for",i,"undecided among",len(D)); s.new=True
    def deep(s,p,acc=None):
        """every made operation inside a program, through the laws it calls"""
        acc=set() if acc is None else acc
        if p=="x": return acc
        if p[0]=="I": s.deep(s.w.inv[p[1]],acc); return s.deep(p[2],acc)
        if p[0][0] in "RQ": acc.add(p[0])
        [s.deep(c,acc) for c in p[1:]]; return acc
    # ---------------------------------------------------------------- a formed rule enters the language
    def settle(s,r,prob,how,by,via):
        """taken apart exactly. A part the language can already say is derived. A part it cannot say becomes an operation"""
        mid="x"; A=atoms(r) if isinstance(r,Rule) else [("carried",r)]
        if isinstance(r,Rule) and s.S and s.factor: A=[q for kind,a in A for z in [s.S.split(a,s.probe)] for q in ([(kind,a)] if z is None else [w for b in z for w in atoms(b)])]
        for kind,a in A:
            row=I32([vid(a(x)) for x in s.X]); o=np.empty(64,np.int32); p=None; b=tuple(a(x) for x in s.probe)
            for h in o[:L.onshelf(P(row),P(o),64)]:
                q=shelf_prog(h)
                if all(G.safe(q,x,s.w.inv)==y for x,y in zip(s.probe,b)): p=q; break
            if p is None: p=next(((n,"x") for n,q in itertools.chain(MADE.items(),s.private.items()) if all(q(x)==y for x,y in zip(s.probe,b))),None)
            if p is None:
                shut=not s.reuse or b in s.never or len(MADE)>=NR
                if shut: n=f"Q{len(s.private)}"; s.private[n]=a; G.UNARY[n]=a                          # it answers this problem, but the language never gets it
                else: n=made(a)
                p=(n,"x"); s.made.append(dict(name=n,kind=kind,size=a.size(),parts=a.parts(),at=round(s.t(),1),problem=prob,how=how,by=by,via=sorted(via))); s.log("  **",n,kind,"by",by,"for",prob,"through",sorted(via),"at",round(s.t(),1),a.parts())
            mid=sub(p,mid)
        return mid
    def try_(s,i,wrap,pieces,how,by,via):
        """pieces: rules or programs. wrap turns their programs into a whole one. True only if every answer of the problem agrees"""
        nm=[]
        for k,q in enumerate(pieces):
            if isinstance(q,(Rule,Scan)): G.UNARY[f"T{k}"]=q; nm.append((f"T{k}","x"))
            else: nm.append(q)
        ok=i not in s.w.solved and s.t()<=s.cpu and s.holds(i,wrap(nm))
        for k in range(len(pieces)): G.UNARY.pop(f"T{k}",None)
        if not ok: s.stat["refuted"]+=1; return False
        via=set(via); [via.update(s.deep(q)) for q in pieces if not isinstance(q,(Rule,Scan))]
        return s.accept(i,wrap([s.settle(q,i,how,by,via) if isinstance(q,(Rule,Scan)) else q for q in pieces]),how,via)
    def sure(s,i,wrap,make,R,how,via):
        """several machines may answer all that is known and differ elsewhere. Then nothing is known yet, and nothing is said"""
        ok=[]; B=set()
        for r in R:
            G.UNARY["T"]=r; p=wrap([q if not isinstance(q,(Rule,Scan)) else None for q in ()] or [("T","x") if q is r else q if not isinstance(q,(Rule,Scan)) else s.temp(q) for q in make(r)])
            if i not in s.w.solved and s.t()<=s.cpu and s.holds(i,p): ok.append(r); B.add(tuple(G.safe(p,x,s.w.inv) for x in s.far))
            for k in [k for k in G.UNARY if k[0]=="T"]: del G.UNARY[k]
        if not ok: s.stat["refuted"]+=1; return False
        if len(B)>1 or None in next(iter(B)): s.stat["unsure"]+=1; s.open_rivals(i,ok,how,via); return False
        return s.try_(i,wrap,make(ok[0]),how,"carried",via)
    def temp(s,q): n=f"T{len(G.UNARY)}"; G.UNARY[n]=q; return (n,"x")
    # ---------------------------------------------------------------- one table
    def table(s,row): q=np.nonzero(row>=0)[0]; return [(s.X[u],val(int(row[u]))) for u in q]
    def plain(s,row,T):
        """essence first: when symbols are only written differently, take the writing off. -> (table with the symbols themselves, what was taken off)"""
        M=writes(T)
        if not M or len(M)<4 or len(set(M.values()))<4 or all(M[a]==a for a in M): return row,T,None
        inv={b:a for a,b in M.items()}; T=[(x,tuple(inv[c] for c in y)) for x,y in T]; r=row.copy(); r[np.nonzero(row>=0)[0]]=[vid(y) for _,y in T]; return r,T,written([M[a] for a in range(4)])
    def known(s,row,T,n=16):
        """ways to say a table with the language, up to writing the symbols differently: lists of pieces, the outermost first"""
        f=np.empty(n,np.int32); out=[[shelf_prog(g)] for g in f[:L.onshelf(P(row),P(f),n)]]; r,_,m=s.plain(row,T)
        if m is not None: r=np.ascontiguousarray(r); out+=[[m,shelf_prog(g)] for g in f[:L.onshelf(P(r),P(f),n)]]
        return out
    def forms(s,T):
        """rules that say a whole table: first from the listed materials, then from relations and orders formed by striking out"""
        r=s.S.one(T) if ok_table(T) else None; s.stat["full"]+=1
        if r is not None: yield "search",r
        if s.E and ok_table(T):
            s.stat["struck"]+=1
            for r in s.E.candidates(T,writes(T),4): yield "strike",r
    def explain(s,i,row,wrap,via,cost):
        """try to form a rule for a whole table, then for one half of it"""
        if (row>=0).sum()<40 or len(set(row.tolist()))<5: return False
        T=s.table(row); row,T,m=s.plain(row,T); row=np.ascontiguousarray(row); h=(i,row.tobytes())
        if h in s.seen: return False
        s.seen.add(h); s.stat["tables"]+=1; one=ok_table(T); pre=[] if m is None else [m]; put=(lambda z:wrap(chain(z))) ; k0=len(pre)
        def say(z,k): return put(z) if k is None else put(z[:k0]+[(BI[k//2],chain(z[k0+1:]),z[k0]) if k%2==0 else (BI[k//2],z[k0],chain(z[k0+1:]))])          # z: the writing taken off, one half, the pieces of the other half
        if m is not None:
            f=np.empty(16,np.int32)
            for g in f[:L.onshelf(P(row),P(f),16)]:
                if s.try_(i,put,pre+[shelf_prog(g)],"written differently","essence",via): return True
        if s.S and one:
            r=s.S.quick(row,T); s.stat["quick"]+=1
            if r is not None and s.try_(i,put,pre+[r],"whole","search",via): return True
            for by,r in s.forms(T):
                if s.try_(i,put,pre+[r],"whole",by,via): return True
        if s.S and s.C:
            s.stat["carried"]+=1
            if s.sure(i,put,lambda r:pre+[r],s.C([T])[0],"whole",via): return True
        if s.bridge and s.over(i,row,put,pre,via): return True
        if s.N and s.N.fits(T): s.push(cost,i,T,put,pre,"whole",via)
        if not s.S or not s.half: return False
        o=np.empty(3*3000,np.int32); R=np.empty((3000,WW),np.int32); n=L.halves(P(row),P(o),P(R),3000); o=o[:3*n].reshape(-1,3); rest=[]; dup=set()
        for k in np.argsort(-o[:,2],kind="stable"):                                                 # the half that says most first
            a,w,sh=o[k]; q=np.ascontiguousarray(R[k]); key=(w,q.tobytes())
            if key in dup or len(set(q.tolist()))<4: continue
            dup.add(key); s.stat["halves"]+=1; W_=lambda z,w=int(w):say(z,w); T2=s.table(q); A=pre+[s.S.small(a)]
            for z in s.known(q,T2):
                if s.try_(i,W_,A+z,"half and known","search",via): return True
            if ok_table(T2):
                r=s.S.quick(q,T2)
                if r is not None and s.try_(i,W_,A+[r],"two halves","search",via): return True
            elif not s.C and not s.bridge: continue
            rest.append((A,q,T2,W_,sh))
            if s.t()>s.cpu: return False
        for A,q,T2,W_,sh in rest[:10]:
            if (i,q.tobytes()) in s.seen or s.t()>s.cpu: continue
            s.seen.add((i,q.tobytes()))
            for by,r in s.forms(T2):
                if s.try_(i,W_,A+[r],"two halves",by,via): return True
            if s.C and s.sure(i,W_,lambda r:A+[r],s.C([T2])[0],"two halves",via): return True
            if s.bridge and s.over(i,q,W_,A,via,"half and a middle"): return True
            if s.N and s.N.fits(T2): s.push(cost+2+2*(1-sh/1000),i,T2,W_,A,"two halves",via)
        return False
    # ---------------------------------------------------------------- a middle nobody was shown
    def piece(s,k): return s.S.small(k) if k<s.S.nr else shelf_prog(k-s.S.nr)
    def over(s,i,row,wrap,pre,via,how="a middle"):
        """explain a row as something small and then something else: a small rule, a known program, or something carried"""
        s.stat["bridged"]+=1; o=np.empty(2*400,np.int32); n=L.bridge(P(row),3000,25,P(o),400); C=[]; cost=lambda k:L.shelfcost(int(k-s.S.nr)) if k>=s.S.nr else 1.5
        for f,g in sorted(o[:2*n].reshape(-1,2).tolist(),key=lambda z:cost(z[0])+cost(z[1]))[:24]:
            a,b=s.piece(f),s.piece(g)
            if a is None or b is None: continue
            if s.try_(i,wrap,pre+[b,a],how,"bridge",via): return True
        if s.C and s.t()<s.cpu:
            need=np.empty(WW,np.int32)
            for g in [k for k,n in enumerate(UN) if n in GIVEN]+[13+k for k in range(s.inst)]:          # something carried, seen only through what the language does after it
                if s.sure(i,wrap,lambda r:pre+[(OP(g),"x"),r],inside(row,g),"inside",via): return True
            for a,ra in s.first():
                if L.needrow(P(ra),P(row),P(need))<40: continue
                T=s.table(need)
                if len({y for _,y in T})<6: continue
                if s.sure(i,wrap,lambda r:pre+[r,a],s.C([T])[0],how,via): return True
        return False
    def first(s):
        """what may come first before something carried: the orders alone, and every operation of the language"""
        if s.fr is None: s.fr=[(a,s.rowof(a)) for a in s.S.pure()]+[((n,"x"),s.rowof(q)) for n,q in MADE.items() if not isinstance(q,Scan)]+[((n,"x"),I32([vid(G.UNARY[n](x)) for x in s.X])) for n in GIVEN if n in("rev","sort","rotl","rotr","inc","dup")]
        return s.fr
    def rowof(s,q): return I32([vid(q(x)) for x in s.X])
    # ---------------------------------------------------------------- one unknown step under two problems
    def together(s):
        """look at every problem, solved or not, through every small first step"""
        t0=s.t(); s.pool={}; cap=4000; o=np.empty(cap,np.int32); R=np.empty((cap,WW),np.int32)
        for i in range(s.w.n):
            row=np.ascontiguousarray(s.ids[i]); s.pool.setdefault(row[:21].tobytes(),[]).append((i,-1,None,(),row)); n=L.middles(P(row),P(o),P(R),cap); q=R[:n].copy()
            for k in range(n):
                if len(set(q[k,:21].tolist()))>=8: s.pool.setdefault(q[k,:21].tobytes(),[]).append((i,int(o[k]),None,(),q[k]))
        for key,Z in list(s.pool.items()):
            if len({z[0] for z in Z})>1: s.meet_(Z)
        s.tS=getattr(s,"tS",0)+s.t()-t0
    def meet_(s,Z,new=None):
        """the same table under two problems is one unknown step. Its evidence is put together and it is explained once, for all of them"""
        best={}
        for z in Z: best.setdefault(z[0],z)
        A=[z for z in best.values() if z[0] not in s.w.solved]
        if not A or len(best)<2 or s.t()>s.cpu: return False
        m=np.full(WW,-1,np.int32)
        for z in best.values():
            r=z[4]; b=(m>=0)&(r>=0)
            if (m[b]!=r[b]).any(): return False
            m=np.where(m>=0,m,r)
        h=("s",m.tobytes())
        if h in s.seen: return False
        s.seen.add(h); s.stat["shared"]+=1; m=np.ascontiguousarray(m); T=s.table(m); got=False; put=lambda z,x:z[2](chain(x)) if z[1]<0 and z[2] else chain(x+([] if z[1]<0 else [s.S.small(z[1])]))
        def use(x,by):
            ok=False
            for z in A:
                f=[] if z[1]<0 else [s.S.small(z[1])]; ok|=s.try_(z[0],(z[2] and (lambda q,w=z[2]:w(chain(q)))) or chain,x+f,"shared",by,z[3])
            return ok
        for g in s.hits(m):
            if use([shelf_prog(g)],"search"): return True
        for by,r in s.forms(T):
            if use([r],by): return True
        z=A[0]
        if s.C and s.sure(z[0],(z[2] and (lambda q,w=z[2]:w(chain(q)))) or chain,lambda r:[r]+([] if z[1]<0 else [s.S.small(z[1])]),s.C([T])[0],"shared",z[3]): return True
        more=(m>=0).sum()>(z[4]>=0).sum()
        if more and z[1]<0: got=s.explain(z[0],m,z[2] or (lambda q:q),z[3],0.)
        if not got and s.N and s.N.fits(T): s.push(-1.,z[0],T,(z[2] and (lambda q,w=z[2]:w(chain(q)))) or (lambda q,f=z[1]:chain([q[-1]]+list(q[:-1]))),() if z[1]<0 else (s.S.small(z[1]),),"shared",z[3])
        return got
    def register(s,i,row,wrap,via):
        if s.pool is None or (row[:21]<0).any() or len(set(row[:21].tolist()))<8: return
        Z=s.pool.setdefault(row[:21].tobytes(),[])
        if any(z[0]==i for z in Z): return
        Z.append((i,-1,wrap,via,row))
        if len(Z)>1: s.meet_(Z)
    def hits(s,row,n=8): f=np.empty(n,np.int32); return f[:L.onshelf(P(row),P(f),n)].tolist()
    # ---------------------------------------------------------------- a solved problem is not finished
    def rethink(s):
        """every other way to say what is already explained, with small parts only. A part counts for each thing it explains; the best ones enter the language on trial"""
        t0=s.t(); sup={}; rep={}
        def ways_(row,part=False):
            if part: o=np.empty(3*3000,np.int32); R=np.empty((3000,WW),np.int32); n=L.halves(P(row),P(o),P(R),3000); return list(dict.fromkeys((int(o[3*k]),) for k in range(n)))     # an unsolved one: a half that fits everywhere is evidence already
            out=[]; o=np.empty(2*400,np.int32); n=L.bridge(P(row),0,60,P(o),400); out+=[(f,g) for f,g in o[:2*n].reshape(-1,2).tolist() if max(f,g)<s.S.nr]
            o=np.empty(3*3000,np.int32); R=np.empty((3000,WW),np.int32); n=L.halves(P(row),P(o),P(R),3000); out+=[(int(o[3*k]),g) for k in range(n) for g in [L.rulehit(P(np.ascontiguousarray(R[k])))] if g>=0]; return out
        things=[("p",i,np.ascontiguousarray(s.ids[i])) for i in s.w.solved]+[("o",n,s.rowof(q)) for n,q in MADE.items() if q.size()>2]+[("u",i,np.ascontiguousarray(s.ids[i])) for i in range(s.w.n) if i not in s.w.solved]
        for a,b,row in things:
            row=np.ascontiguousarray(s.plain(row,s.table(row))[0]) if a!="o" else row; h=(a=="u",row.tobytes())
            if h not in s.done_again: s.done_again[h]=[[s.S.small(k) for k in z] for z in ways_(row,a=="u")[:200]]
            W_=[(sum(q.size() for q in z),z) for z in s.done_again[h] if all(z)]
            if not W_: continue
            lo=min(c for c,_ in W_); W_=[z for c,z in W_ if c<=lo+1]; got={}
            for z in W_:
                for q in z:
                    if 0<q.size()<=5: b=tuple(q(x) for x in s.probe); rep.setdefault(b,q); got[b]=got.get(b,0)+1/len(W_)
            for b,v in got.items(): sup[b]=sup.get(b,0)+min(v,1)
        for n,q in list(MADE.items()):                                                             # a rewriting that is another one done twice or three times
            if isinstance(q,Rule) and q.size()==1 and q.parts()["rewrite"]:
                for p in itertools.permutations(range(4)):
                    r=list(range(4)); k=[]
                    for _ in range(3): r=[p[a] for a in r]; k.append(list(r))
                    if k[1]==list(q.map) and list(p)!=list(q.map): z=written(p); b=tuple(z(x) for x in s.probe); rep[b]=z; sup[b]=1; break
        for b,v in sorted(sup.items(),key=lambda z:-z[1]):
            if v<.99 or len(MADE)>=NR-4 or len(s.trial)>=10 or b in s.never: continue
            q=rep[b]
            if any(all(r(x)==y for x,y in zip(s.probe,b)) for r in MADE.values()) or any(all(G.safe(shelf_prog(g),x,s.w.inv)==y for x,y in zip(s.probe,b)) for g in s.hits(s.rowof(q),16)): continue
            n=made(q); s.trial[n]=round(v,2); s.stat["again"]+=1; s.made.append(dict(name=n,kind="on trial",size=q.size(),parts=q.parts(),at=round(s.t(),1),problem=-1,how="explained again",by="again",via=[],weight=round(v,2))); s.log("  ~~",n,"on trial, explains",round(v,2),q.parts()); s.new=True
        s.tS=getattr(s,"tS",0)+s.t()-t0
    # ---------------------------------------------------------------- what the search leaves over goes to the learner
    def push(s,cost,i,T,wrap,first,how,via): heapq.heappush(s.hard,(cost,s.hn,i,T,wrap,first,how,via)); s.hn+=1
    def learn(s):
        op=s.open_(); B=[]
        while s.hard and len(B)<s.N.batch:
            z=heapq.heappop(s.hard)
            if op[z[2]]: B.append(z)
        if not B: return False
        t0=s.t(); got=False
        for k,(z,(r,near)) in enumerate(zip(B,s.N.learned([b[3] for b in B]))):
            s.stat["learned"]+=1; cost,_,i,T,wrap,first,how,via=z
            s.stat["learned_fit"]+=bool(r)
            if any(s.try_(i,wrap,list(first)+[q],how,"learner",via) for q in r): got=True
            elif near>.6 and not r: s.push(cost+1+5*(1-near),i,T,wrap,first,how,via)              # nearly said: worth another start, later
        s.tN+=s.t()-t0; return got
    # ---------------------------------------------------------------- one round: the language as it is now
    def round(s):
        w=s.w; s.stat["rounds"]+=1; s.new=s.grown=False; rewind(s.floor); L.setplaces(P(s.pl)); L.clearlaws(); install(); s.inst=len(MADE); L.setdead(np.array([f"R{k}" in s.dead for k in range(NR)],np.uint8).ctypes.data_as(ct.c_void_p)); s.cx=Ctx(); s.whole=[s.cx.add(i,(),"x") for i in range(w.n)]
        for p in w.inv: c=I32(code(p)); L.addlaw(P(c),len(c))
        s.stat["shelf"]=L.shelf(s.M,12); L.reset(); operands(); mark=L.nvals(); fd=np.empty(900,np.int32); ch=np.empty(NSX,np.int32); q=[]; F=[]; n=0; vis=set(); t0=s.t(); uses=[s.deep(p) for p in OPND]; opnd=list(OPND)
        def via(st): z=set(); [z.update({OP(k)} if k<NU and k>=13 else {OP(k-NU)} if NU+13<=k<2*NU else uses[(k-2*NU)%NG] if k>=2*NU else ()) for k in st]; return z
        for i in np.nonzero(s.open_())[0]:
            r=L.root(P(s.ids[i]),int(i)); k=L.meetroot(r,MIN,P(I32([s.whole[i]])),1,P(s.open_()),P(fd),300); q.append((0.,n,r)); n+=1
            for c,_,rw in fd[:3*k].reshape(-1,3).copy(): s.accept(int(i),shelf_prog(rw),"said",s.deep(shelf_prog(rw)))
        s.fr=None
        if s.S and s.shared: s.together()
        if s.S and s.again: s.rethink()
        if s.new: return True
        row=np.empty(WW,np.int32); last=False
        while s.t()<s.cpu and s.open_().any():
            if s.new and last: return True
            last=s.new
            if L.nvals()>mark+4000000: rewind(mark,True)
            B=[]
            while q and len(B)<16:
                z=heapq.heappop(q)
                if L.rootof(z[2]) not in w.solved: B.append(z)
            if not B and not F and not s.hard: return s.new
            for c,_,r in B:                                                                         # take steps the language knows
                i=L.rootof(r)
                if i in w.solved or s.t()>s.cpu: continue
                st=steps_of(r); s.stat["states"]+=1
                if s.S or s.N: L.single(r,P(row)); heapq.heappush(F,(c,s.stat["states"],i,row.copy(),st))
                if L.depth(r)>=7: continue
                k=L.expand(r,MIN,P(I32([s.whole[i]])),1,P(s.open_()),P(ch),P(fd),300)
                for c2,_,rw in fd[:3*k].reshape(-1,3).copy():
                    if i not in w.solved: a=steps_of(c2); m=shelf_prog(rw); s.accept(i,through(a,m),"steps and known",via(a)|s.deep(m))
                g=[int(a) for a in ch[ch>=0]]; g=[a for a in g if not ((i,L.hash(a)) in vis or vis.add((i,L.hash(a))))]
                for a in g: heapq.heappush(q,(c+math.log(len(g)+1),n,a)); n+=1
            while F and s.t()<s.cpu and (s.tF<s.share*(s.t()-s.tN) or not B):                       # form rules for what is left after them, as long as its share of the time lasts
                c,_,i,rw,st=heapq.heappop(F); t1=s.t()
                if i not in w.solved:
                    s.stat["formed on"]+=1; wr=lambda m,st=st,op=opnd:rebuild(st,op,m)
                    if s.shared: s.register(i,rw,wr,via(st))
                    s.explain(i,rw,wr,via(st),c)
                s.tF+=s.t()-t1
                if s.new and not last: break
            if s.N and (len(s.hard)>=s.N.batch or (s.hard and not B and not F)) and (s.tN<s.share*s.t() or not (B or F)): s.learn(); last=last or s.new
        return s.new
    def run(s):
        while s.t()<s.cpu and s.open_().any():
            new=s.round()
            if s.grown: s.materials(); s.seen=set()                                                   # with new materials every table is worth another look
            if not new and not s.grown: break
        s.stat.update(cpu=round(s.t(),1),learner_cpu=round(s.tN,1),forming_cpu=round(s.tF,1),again_cpu=round(getattr(s,'tS',0),1),steps=int(L.nsteps()),wholes=int(L.verified()),hard_left=len(s.hard)); return s
def swap(p,o,a): return p if p=="x" else (p[0],p[1],swap(p[2],o,a)) if p[0]=="I" else (a if p[0]==o else p[0],)+tuple(swap(c,o,a) for c in p[1:])
def chain(z):
    m="x"
    for p in reversed(z): m=sub(p,m)
    return m
def rebuild(st,op,m):
    keep=list(OPND); OPND[:]=op
    try: return through(st,m)
    finally: OPND[:]=keep
