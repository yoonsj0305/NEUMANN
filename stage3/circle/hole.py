"""Common part: worlds, the hole a hidden operation leaves, and what can be known of it. Uses the frozen modules of neural/deep as they are.
Anything named true_* or given_* knows the hidden answer; the search (look.py) never calls it."""
import sys,os,json,random,time,itertools,functools; H0=os.path.dirname(os.path.abspath(__file__)); DP=H0+"/../neural/deep"; sys.path[:0]=[H0+"/eng"]
from engine import *; import worlds as WO; from machines import draw; from scan import *; import loop2 as G
def where(w): return f"{DP}/worlds/{w}.json" if w in("h1","h2","h3","h4","h5","h6","h7") else f"{H0}/worlds/{w}.json"
WO.F=where; give(UN)
def put(q,z): return z if q=="x" else ((q[0],q[1],put(q[2],z)) if q[0]=="I" else (q[0],)+tuple(put(c,z) for c in q[1:]))
def flat_(p,hid): return "x" if p=="x" else put(flat_(hid[p[1]],hid),flat_(p[2],hid)) if p[0]=="I" else (p[0],)+tuple(flat_(c,hid) for c in p[1:])
def names(p,a=None): a=[] if a is None else a; (p!="x" and (a.append(p[0]),[names(c,a) for c in p[1:]])); return a
def open_world(w):
    """the world and its problems; for each: its answers, the flat hidden program and the hidden calls in it"""
    d,M,C,hid=WO.build(w); W_=WO.world(w); po=[i for i,c in enumerate(C) if c[1]]; Z=[]
    with WO.On(M): fin=[G.make_task(C[i][2],hid,f"{d['seed']}:{i}")["final"] for i in po]
    for n,i in enumerate(po): f=flat_(C[i][2],hid); Z.append(dict(n=n,flat=f,calls=[q for q in names(f) if q in M],final=fin[n]))
    return W_,M,Z
r_=random.Random("judge circle"); LG=[tuple(r_.randrange(4) for _ in range(r_.randint(*a))) for a,n in(((6,20),200),((30,60),60),((100,200),40)) for _ in range(n)]
def true_path(f,M):
    """outside steps from the outermost in, then the program below the hidden call"""
    out=[]; p=f
    while p[0] not in M:
        if len(p)==2: out.append(p[0]); p=p[1]
        else: k=1 if any(q in M for q in names(p[1])) else 2; out.append((p[0],k-1,p[3-k])); p=p[k]
    return out,p[1],p[0]
def rebuild_(out,below,mid):
    p=sub(mid,below)
    for o in reversed(out): p=(o,p) if isinstance(o,str) else (o[0],p,o[2]) if o[1]==0 else (o[0],o[2],p)
    return p
ALL7=[t for n in range(8) for t in itertools.product(range(4),repeat=n)]; CAP=64
@functools.lru_cache(None)
def before(o):
    """everything up to length 7 that an operation turns into each value; and the length from which that is not everything"""
    D={}; [D.setdefault(G.UNARY[o](x),[]).append(x) for x in ALL7]; d=min(len(G.UNARY[o](x))-len(x) for x in ALL7 if G.UNARY[o](x) is not None); return D,max(3,7+d),d<-1
def rest_(o,side,y,g):
    m=len(y)-len(g)
    if m<0: return None
    if o=="cat": return (y[:m] if y[m:]==g else None) if side==0 else (y[len(g):] if y[:len(g)]==g else None)
    a=[]; b=[]; t=[a,b]; n=[m,len(g)] if side==0 else [len(g),m]; it=iter(y)
    for i in range(max(n)):
        for z in(0,1):
            if i<n[z]: t[z].append(next(it))
    u,v=(a,b) if side==0 else (b,a); return tuple(u) if tuple(v)==g else None
def given_table(f,M,E):
    """with the surroundings given: which inputs of the hidden call have exactly one possible output. E: (question, answer)"""
    out,below,_=true_path(f,M); T={}; lost=0
    for x,y in E:
        if y is None: continue
        u=G.safe(below,x,[]); S={y}
        for o in out:
            N=set()
            if isinstance(o,str):
                D,lim,sq=before(o)
                for v in S:
                    q=D.get(v,[])
                    if (not q and len(v)>lim) or len(v)>lim+ (o in("dup",)) or (sq and any(len(z)==7 for z in q)): N=None; break
                    N.update(q)
            else:
                g=G.safe(o[2],x,[]); N={r for v in S for r in [rest_(o[0],o[1],v,g)] if r is not None}
            S=N
            if S is None or len(S)>CAP: S=None; break
        if S is None or u is None: lost+=1; continue
        T[u]=T[u]&S if u in T else S
    return T,lost
def same_far(a,b): return all(a(x)==b(x) for x in LG)
def evidence(W_,n): return [z for k in("test","valid","train") for z in W_.tasks[n][k]]+[(x,W_.ask(n,x)) for x in questions(W_.seed)]
def form(T,wrap,E,ex):
    """what the existing exact part makes of a table: machines that also hold on every answer of the problem -> (machines, how many said the table)"""
    c=ex([T])[0]; ok=[]
    for m in c:
        G.UNARY["T0"]=m; p=wrap(("T0","x")); ok+= [m] if all(y is None or G.safe(p,x,[])==y for x,y in E) else []; G.UNARY.pop("T0")
    return ok,len(c)
def one_answer(ok,wrap):
    B=set()
    for m in ok: G.UNARY["T0"]=m; p=wrap(("T0","x")); B.add(tuple(G.safe(p,x,[]) for x in LG[:200])); G.UNARY.pop("T0")
    return len(B)==1 and None not in next(iter(B))
def cells(m,X):
    """which cells of the hidden machine the inputs X visit, of those that long lists visit"""
    def walk(x):
        c=m.c(); S=set()
        for j,a in enumerate(x):
            f=b=0
            if m.each:
                for y in x[:j]: f=c.nf[f*4+(y!=a)]
                for y in x[:j:-1]: b=c.nb[b*4+(y!=a)]
                S.add((f,b))
            else:
                for y in x[:j]: f=c.nf[f*4+y]
                for y in x[:j:-1]: b=c.nb[b*4+y]
                S.add((f,b,a))
        return S
    seen=set().union(*[walk(x) for x in X]) if X else set(); al=set().union(*[walk(x) for x in LG[:60]]); return len(seen&al)/len(al)
