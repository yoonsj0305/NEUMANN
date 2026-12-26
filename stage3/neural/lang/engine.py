"""The loop of neural/loop (v2, frozen there) with one new ability: when nothing more opens, tables that no program of the language explains are turned into rules (rule.py), and what a rule is made of becomes new operations of the language.
The integrated loop. Everything exact is here and the same for every arm; an arm is only the two judgements in `policy`:
   propose(view) -> which middles of which problems belong to one hidden function   and   logits(facts...) -> which step to take off next.
A round:  shelf of short programs from all kept laws -> every middle against the shelf -> groups become new problems (their tables merged exactly) -> steps taken off, best total probability first, every remainder against the shelf -> a whole program that holds on a problem's own answers is a law -> next round.
Never sees hidden laws or the final judging inputs."""
import heapq,math,random,json,ast,time
from rule import *
from learner import Learner,FIRST
import peel as PL
TREE=lambda p:"x" if p in("x","'x'") else ast.literal_eval(p)
HIDE=()
def hide(names):
    """take operations out of the system's language. The world itself still uses them"""
    global HIDE; HIDE=tuple(names); assert all(o in UN for o in HIDE); L.setban(np.array([o in HIDE for o in UN],np.uint8).ctypes.data_as(ct.c_void_p))
LANG=lambda:{o:G.UNARY[o] for o in UN if o not in HIDE}
class World:
    """ask(i,x): a problem's answer. tasks[i]: its train/test/valid examples. solved, inv: what the base had when it stopped"""
    def __init__(s,ask,tasks,solved,inv,probes,seed): s.ask,s.tasks,s.solved,s.inv,s.probes,s.seed,s.n=ask,tasks,dict(solved),list(inv),probes,seed,len(tasks); s.start=set(solved)
def five(w):
    """a used world exactly where the frozen base stopped"""
    b=json.load(open(f"{S_}/results/LOOP2/B_list_latent_w{w}.json")); seed=b["seed"]; C,hid=G.make_world(seed,"latent"); po=b["posed"]; T=[{k:v for k,v in G.make_task(C[i][2],hid,f"{seed}:{i}").items() if k!="final"} for i in po]; rp=random.Random(f"{seed}:probe"); Q=[G.DOM["inp"]["probe"](rp) for _ in range(30)]
    W_=World(lambda i,x:G.safe(C[po[i]][2],x,hid),T,{},[],Q,w); W_.beh=None
    for h in b["hist"]:
        for i in h["solved_now"]: p=TREE(b["solved"][str(i)]["prog"]); W_.solved[po.index(i)]=p; keep(W_,p)
    W_.start=set(W_.solved); return W_
def keep(w,p):
    f=lambda q:tuple(G.safe(q,x,w.inv) for x in w.probes)
    if getattr(w,"beh",None) is None: w.beh={f("x")}|{f((o,"x")) for o in LANG()}
    k=f(p)
    if k in w.beh or all(v is None for v in k): return False
    w.beh.add(k); w.inv.append(p); return True
_peeler=None
class View:
    """what the arms may look at: all middles of all problems, how each was seen, a fixed sample of agreeing pairs, exact counts"""
    def __init__(s,w,store=True):
        import pickle; f=f"/home/claude/lang/view_{w.seed}_{'-'.join(HIDE)}.pkl"
        if not store: s.see(w)
        elif not os.path.exists(f): s.see(w); pickle.dump((s.d,s.how,s.asked,s.cost),open(f,"wb"),4)
        else: s.d,s.how,s.asked,s.cost=pickle.load(open(f,"rb")); s.S=Learner(LANG(),G.BINARY,None,0,w.n,[],None)                     # seen once, charged to every arm in full
        s.S.data=s.asked
        s.t1=time.process_time(); d,rec,S,X=s.d,s.how,s.S,s.S.X; L.reset()
        s.d=d; ids=np.array([vid(tuple(v)) for v in d["vals"]]+[-1],np.int32); s.T=ids[d["table"]]; s.own=d["own"].astype(int); assert len(rec)==len(s.T); s.cx=Ctx(); fix=lambda p:tuple(o if isinstance(o,str) else (o[0],o[1],S.G[o[2]][0]) for o in p); s.C=I32([s.cx.add(int(o),fix(c[0]),S.G[c[1]][0]) for o,c in zip(s.own,rec)]); s.whole=[s.cx.add(i,(),"x") for i in range(w.n)]
        for i in range(w.n): e=[z for k in("test","valid","train") for z in w.tasks[i][k]]+[(X[x],y) for x,y in s.asked[i].items() if y is not None]; L.problem(i,P(I32([vid(a) for a,_ in e])),P(I32([vid(b) for _,b in e])),len(e))
        q=list(s.asked[0]); places([X[x] for x in q[W:]]); s.pl=I32(sys.modules["space"].PL_); qx=I32([vid(X[x]) for x in q]); qy=[I32([vid(a[x]) for x in q]) for a in s.asked]; t2=time.process_time(); n=len(s.T); al=np.zeros(n,np.int8); s.T=np.empty((n,WW),np.int32); L.fullall(P(s.C),P(I32(s.own)),n,P(qx),(ct.c_void_p*w.n)(*[P(y) for y in qy]),len(qx),P(al),P(s.T)); p=I32(d["pairs"]); o=np.empty(len(p),np.int32); L.compat(P(p),len(p),P(o)); p=p[o>=MIN]
        k=np.nonzero(al)[0]; new=np.full(n,-1); new[k]=np.arange(len(k)); s.about=dict(middles=n,alive=len(k),pairs=len(o),pairs_alive=len(p)); s.old=k; s.T,s.own,s.C=np.ascontiguousarray(s.T[k]),s.own[k],np.ascontiguousarray(s.C[k])                    # what an answer contradicts is gone, for every arm
        r_,u=np.nonzero(s.T[:,:W]>=0); uq,ent=np.unique(u.astype(np.int64)*(1<<40)+s.T[r_,u],return_inverse=True); pl=(uq>>40).astype(np.uint8); F=np.empty((len(uq),NF),np.float32); L.factsmany(P(pl),P(I32(uq&((1<<40)-1))),len(uq),P(F)); s.d=dict(pf=F,place=pl,row=r_,ent=ent,glob=d["glob"][k],own=s.own,pairs=new[p])
        c=np.bincount(ent); tot=np.bincount(pl,c,W); kind=np.bincount(pl,minlength=W); s.bits=np.zeros((len(k),W),np.float32); s.bits[r_,u]=-np.log2((c+1)/(tot[pl]+kind[pl]+1))[ent]; A=np.full((len(k),W),-1,np.int32); A[r_,u]=ent; s.d["A"]=A; s.floor=L.nvals()
    def see(s,w):
        global _peeler; t0=time.process_time(); _peeler=PL.Peeler(); Pe=_peeler; Pe.S=Learner(LANG(),G.BINARY,None,0,1,[],None); t1=time.process_time(); S=Pe.S; rec=[]; old=type(S).tables
        def tables(i,xs): t,c=old(S,i,xs); k=(t>=0).sum(1)>=PL.MINP if len(t) else np.zeros(0,bool); rec.extend(z for z,q in zip(c,k) if q); return t,c
        S.tables=tables; X=S.X; ans=[{x:w.ask(i,X[x]) for x in range(FIRST)} for i in range(w.n)]; d=Pe.world([[a[x] for x in range(FIRST)] for a in ans],w.seed if isinstance(w.seed,int) else sum(map(ord,w.seed))); del S.tables
        r=random.Random(f"questions:{w.seed}"); more=list(range(FIRST,W))+r.sample(range(W,len(X)),128-W); s.asked=[a|{x:w.ask(i,X[x]) for x in more} for i,a in enumerate(ans)]; S.data=s.asked; s.d,s.how,s.S=d,rec,S; s.cost=round(time.process_time()-t0,1)
    def agree(s,row,m=MIN): o=np.empty(len(s.T),np.int32); n=L.agreeing(P(s.T),len(s.T),P(I32(row)),m,P(o),len(o)); return o[:n]
    def harden(s,members):
        """merge the members' middles from ALL answers. A member that contradicts itself or those before it leaves the group"""
        M={}; ok=[]; o=np.empty(300,np.int32)
        for k in members:
            n=L.getfull(int(s.old[k]),P(o))
            if not n: continue
            t=dict(o[:2*n].reshape(-1,2).tolist()); sh=[u for u in t if u in M]
            if ok and (any(M[u]!=t[u] for u in sh) or len(sh)<MIN): continue
            M.update(t); ok.append(int(k))
        row=np.full(WW,-1,np.int32)
        for j,u in enumerate(s.pl.tolist()): row[j]=M.get(u,-1)
        return row,ok
class Loop:
    def __init__(s,w,policy,cpu,M=400000,memory=True,group=True,skeleton=True,feedback=False,log=None,former=None,patience=20.,share=40.,start=None):
        s.block=None; s.former,s.patience,s.share,s.cand,s.made,s.tried=former,patience,share,None,[],set(); s.w,s.p,s.cpu,s.M,s.memory,s.group,s.skeleton,s.feedback=w,policy,cpu,M,memory,group,skeleton,feedback; s.t0=time.process_time(); s.log=log or (lambda *a:None); s.found=[]; s.stat=dict(rounds=0,groups=0,left=0,expansions=0,shelf=0,direct=0); s.v=View(w); s.t0=s.v.t1-s.v.cost; s.stat["cpu peel"]=s.v.cost; s.laws0=len(w.inv)
    def t(s): return time.process_time()-s.t0
    def open_(s): o=np.zeros(64,np.uint8); o[[i for i in range(s.w.n) if i not in s.w.solved]]=1; return o
    def accept(s,prob,prog,how,mid=None,members=()):
        w=s.w
        if s.t()>s.cpu or prob in w.solved or not G.verify(prog,w.tasks[prob],w.inv) or any(G.safe(prog,s.v.S.X[x],w.inv)!=y for x,y in s.v.asked[prob].items() if y is not None): return False
        w.solved[prob]=prog; s.found.append(dict(problem=prob,how=how,at=round(s.t(),1),round=s.stat["rounds"],size=G.size(prog),laws=sorted((lambda a:(G.refs(prog,a),a)[1])(set())),prog=repr(prog),members=sorted({int(s.v.own[k]) for k in members}),middle=repr(mid) if mid else None)); s.log("  +",prob,how,"at",round(s.t(),1),prog); s.new.append((prog,mid)); return True
    def round(s):
        w,v=s.w,s.v; s.stat["rounds"]+=1; s.new=[]; t_=s.t(); L.clearlaws(); L.clearrules(); rewind(v.floor); L.setplaces(P(v.pl)); install(); v.cx.pr={}                                          # laws first, then the programs of the outsides again
        for p in w.inv: c=I32(code(p)); L.addlaw(P(c),len(c))
        old=v.cx.c; v.cx=Ctx(); [v.cx.add(*c) for c in old]; s.stat["shelf"]=L.shelf(s.M,12); L.reset(); mark=L.nvals()
        o=np.empty(200,np.int32); op=s.open_(); k=L.direct(P(v.T),P(v.C),len(v.T),MIN,P(op),P(o),100)
        for a,b in o[:2*k].reshape(-1,2): s.stat["direct"]+=s.accept(int(v.own[a]),v.cx.whole(int(v.C[a]),shelf_prog(b)),"direct")
        if s.new or not s.skeleton: return
        roots=[]; q=[]; n=0; op=s.open_(); U=np.nonzero(op)[0]
        for i in U:
            row=I32([vid(y) for y in v.asked[i].values()])
            roots.append((i,[v.whole[i]],[])); r=L.root(P(row),len(roots)-1); q.append((math.log(len(U)),n,r)); n+=1
        G_=s.p.propose(v,op) if s.group else iter(()); rank=0; seen=set(); quiet=None; fd=np.empty(900,np.int32); ch=np.full(NS+32,-1,np.int32); heapq.heapify(q)
        def more():
            nonlocal rank,n
            while True:
                m=next(G_,None)
                if m is None: return False
                row,ok=v.harden(m)
                if len({v.own[k] for k in ok})<2: s.stat["left"]+=1; continue
                h=row.tobytes()
                if h in seen or (row>=0).sum()<MIN or len(set(row[row>=0].tolist()))<4: continue
                seen.add(h); roots.append((None,[int(v.C[k]) for k in ok],ok)); r=L.root(P(row),len(roots)-1); s.stat["groups"]+=1; take(r,len(roots)-1,L.meetroot(r,MIN,P(I32(roots[-1][1])),len(ok),P(op),P(fd),300)); heapq.heappush(q,(math.log(len(U)+1+rank),n,r)); n+=1; rank+=1; return True
        def take(r,ro,k):
            for c,cx,rw in fd[:3*k].reshape(-1,3).copy():
                i=v.cx.c[cx][0]
                if op[i]:
                    mid=through(steps_of(c),shelf_prog(rw)); g=len(roots[ro][2])>0
                    if s.accept(i,v.cx.whole(int(cx),mid),"group" if g else "alone",mid if g else None,roots[ro][2]): op[i]=0
        vis=set()
        for _ in range(24): more()
        while q and s.t()<s.cpu and op.any():
            if L.nvals()>mark+5000000: rewind(mark,True)
            if quiet is None and s.new: quiet=s.stat["expansions"]+600
            if quiet is not None and s.stat["expansions"]>=quiet: break
            if s.former and not s.new and s.t()-t_>s.patience: break
            B=[]
            while q and len(B)<32:
                c,_,r=heapq.heappop(q); B.append((c,r))
                if L.rootof(r)>=len(U) and L.depth(r)==0: more()                                                  # a group taken up lets the next one in
            lp=s.p.logits([r for _,r in B])
            for (c,r),lo in zip(B,lp):
                ro=L.rootof(r); cxs=I32([z for z in roots[ro][1] if op[v.cx.c[z][0]]])
                if not len(cxs) or L.depth(r)>=9: continue
                k=L.expand(r,MIN,P(cxs),len(cxs),P(op),P(ch),P(fd),300); s.stat["expansions"]+=1; good=[]
                for a in np.nonzero(ch>=0)[0]:
                    h=(ro,L.hash(int(ch[a])))
                    if h not in vis: vis.add(h); good.append(a)
                if k: take(r,ro,k)
                if good:
                    z=lo[good]; z=z-z.max(); z=z-math.log(np.exp(z).sum())
                    for a,l in zip(good,z): heapq.heappush(q,(c-float(l),n,int(ch[a]))); n+=1
    def run(s):
        while s.t()<s.cpu and s.open_().any():
            s.round()
            if s.new:
                if s.memory:
                    for p,m in s.new: keep(s.w,p); m and keep(s.w,m)
                continue
            if not s.former: break                                                                                     # nothing left to try, or the time is up
            if not s.form() and s.over: s.former=None                                                                   # no table left to form from: the rest of the time is for searching
        s.stat["cpu"]=round(s.t(),1); s.stat["steps"]=int(L.nsteps()); s.stat["wholes checked"]=int(L.verified()); return s
    # ---------------------------------------------------------------- the new ability
    def tables(s):
        """what the language does not explain: open problems themselves, then middles that several problems share, and single middles, nearest to the answer first. The same order for every arm"""
        v=s.v; op=s.open_(); U=[i for i in range(s.w.n) if op[i]]; X=[tuple(x) for x in (val(int(k)) for k in v.pl)]
        def ok(row):
            q=np.nonzero(row>=0)[0]
            if len(q)<40: return None
            T=[(X[u],val(int(row[u]))) for u in q]; one={}
            for x,y in T:
                if len(y)>2*len(x) or (not y and False): return None
                if len(set(x))==1 and y and (len(set(y))>1 or one.setdefault(x[0],y[0])!=y[0]): return None          # one symbol in, two out: not one rule
            h=row.tobytes()
            if h in s.tried or len({y for _,y in T})<4: return None
            s.tried.add(h); o=np.empty(8,np.int32)
            if (row>=0).sum()>=60 and L.onshelf(P(I32(row)),P(o),8): return None                                          # the language says it already
            return [z for z in T if len(z[1])<=10]
        for i in U:
            t=ok(I32([vid(y) for y in v.asked[i].values()]))
            if t: yield t,[v.whole[i]],"alone"
        size=lambda p:sum(1 if isinstance(o,str) else 1+G.size(o[2]) for o in p[0])+G.size(p[1]); by={i:iter(sorted(np.nonzero(v.own==i)[0],key=lambda k:(size(v.cx.c[int(v.C[k])][1:]),-(v.T[k]>=0).sum()))) for i in U}; g=Plain().propose(v,op); live=True
        while live:
            live=False
            for _ in range(len(U)):
                m=next(g,None)
                if m is None: break
                live=True; row,k=v.harden(m)
                if len({v.own[z] for z in k})>1:
                    t=ok(row)
                    if t: yield t,[int(v.C[z]) for z in k],"group"
            for i in U:
                for k in by[i]:
                    live=True; t=ok(v.T[k])
                    if t: yield t,[int(v.C[k])],"single"; break
    def form(s):
        """turn unexplained tables into rules until something opens, or this turn's share of the time is over"""
        w,v=s.w,s.v; t0=s.t(); s.cand=s.cand or s.tables(); s.over=False; st=s.stat; n0=len(s.made)
        while s.t()-t0<s.share and s.t()<s.cpu:
            op=s.open_(); B=[]
            while len(B)<s.former.batch:
                z=next(s.cand,None)
                if z is None: s.over=True; break
                if any(op[v.cx.c[c][0]] for c in z[1]): B.append(z)
            if not B: break
            for at_,((T,cx,how),(r,near)) in enumerate(zip(B,s.former([b[0] for b in B]))):
                st["tables"]=st.get("tables",0)+1
                if r is None: continue
                st["fitted"]=st.get("fitted",0)+1; G.UNARY["T"]=r; opened=[]
                for c in cx:
                    i=v.cx.c[c][0]
                    if i in w.solved: continue
                    p=v.cx.whole(c,("T","x"))
                    if G.verify(p,w.tasks[i],w.inv) and all(G.safe(p,v.S.X[x],w.inv)==y for x,y in v.asked[i].items() if y is not None): opened.append((i,c))
                del G.UNARY["T"]
                if opened and s.block=="stay" and any(k.startswith("stay") for k,_ in atoms(r)): st["refused on purpose"]=st.get("refused on purpose",0)+1; continue
                if opened and s.block and s.block!="stay" and any(all(a(x)==G.UNARY[s.block](x) for x in (val(int(q)) for q in v.pl)) for _,a in atoms(r)): st["refused on purpose"]=st.get("refused on purpose",0)+1; continue
                if not opened: st["fitted but wrong"]=st.get("fitted but wrong",0)+1; continue
                s.former.good(at_); mid=s.settle(r,how,len({v.cx.c[c][0] for c in cx}))
                for i,c in opened: s.accept(i,v.cx.whole(c,mid),"formed",mid if G.size(mid)>1 else None)
            if s.new: break
        if len(s.made)>n0: s.cand=None                                                                                 # the language has changed: look again
        if s.new:
            for p,m in s.new: keep(w,p); m and keep(w,m)
        return bool(s.new)
    def settle(s,r,how,k):
        """take the rule apart. What the language can already say is derived and only written down; what it cannot say becomes a new operation"""
        mid="x"; chk=random.Random("settle"); long=[tuple(chk.randrange(4) for _ in range(chk.randint(5,22))) for _ in range(60)]
        for kind,a in atoms(r):
            row=I32([vid(a(x)) for x in (val(int(q)) for q in s.v.pl)]); o=np.empty(64,np.int32); p=None
            for h in o[:L.onshelf(P(row),P(o),64)]:
                q=shelf_prog(h)
                if all(G.safe(q,x,s.w.inv)==a(x) for x in long): p=q; break
            if p is None: n=made(a); p=(n,"x"); s.made.append(dict(name=n,kind=kind,size=a.size(),parts=a.parts(),at=round(s.t(),1),how=how,problems=k)); s.log("  ** new operation",n,kind,a.parts(),"at",round(s.t(),1))
            mid=sub(p,mid)
        return mid
class Plain:
    """no learning: groups by the number of bits on which two middles agree, every possible step alike"""
    name="P"
    def pairs(s,v,op):
        p=v.d["pairs"]; p=p[(op[v.own[p[:,0]]]|op[v.own[p[:,1]]])>0]; a,b=v.T[p[:,0]],v.T[p[:,1]]; sh=(a[:,:W]>=0)&(b[:,:W]>=0); return p,sh
    def learn(s,w): pass
    def propose(s,v,op):
        p,sh=s.pairs(v,op); sc=(v.bits[p[:,0]]*sh).sum(1); return spread(v,p,sc,lambda row,c,mem:v.bits[c].sum(1))
    def logits(s,states): return np.zeros((len(states),NS+32))
def spread(v,p,sc,third,each=12):
    """best pairs first, at most `each` for one pair of problems; every pair takes in agreeing middles of further problems while `third` finds one"""
    cnt={}; o=np.argsort(-sc,kind="stable"); late=[]
    def grow(k):
        a,b=p[k]; mem=[int(a),int(b)]; row=np.maximum(v.T[a],v.T[b])
        for _ in range(3):
            c=v.agree(row); c=c[~np.isin(v.own[c],v.own[mem])]
            if not len(c): break
            z=third(row,c,mem); j=int(np.argmax(z))
            if not z[j]>0: break
            mem.append(int(c[j])); row=np.maximum(row,v.T[c[j]])
        return mem
    for k in o:
        key=(v.own[p[k][0]],v.own[p[k][1]])
        if cnt.get(key,0)>=each: late.append(k); continue
        cnt[key]=cnt.get(key,0)+1; yield grow(k)
    for k in late: yield grow(k)                                                                                      # when there is time left, the rest in the same order
