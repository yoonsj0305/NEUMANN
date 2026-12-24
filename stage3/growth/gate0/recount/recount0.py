"""Independent recount of gate 0. Prints counts only, never a name or an equation. python3 -I recount0.py <dysts folder> <SysBio-SR repo> <odeformer repo>"""
import ast,json,glob,sys,itertools,random,math,collections,time,resource
from multiprocessing import Pool
import sympy as sp
class Bad(Exception): pass
def ex(e,env):
    if isinstance(e,ast.Constant) and type(e.value) in(int,float): return sp.Rational(str(e.value))
    if isinstance(e,ast.Name):
        if e.id not in env: raise Bad
        return env[e.id]
    if isinstance(e,ast.UnaryOp): v=ex(e.operand,env); return -v if isinstance(e.op,ast.USub) else v
    if isinstance(e,ast.BinOp):
        a,b=ex(e.left,env),ex(e.right,env); o=type(e.op)
        if o is ast.Add: return a+b
        if o is ast.Sub: return a-b
        if o is ast.Mult: return a*b
        if o is ast.Div:
            if b.free_symbols or b==0: raise Bad
            return a/b
        if o is ast.Pow:
            if b.free_symbols: raise Bad
            if a.free_symbols and (not b.is_Integer or b<0 or b>8): raise Bad
            return a**b if a.free_symbols or b.is_Integer else sp.Float(a)**b
    raise Bad
def system(src,V,rhs):
    R=[sp.expand(r) for r in rhs]
    while True:
        dead=[i for i,r in enumerate(R) if r==0]
        if not dead: break
        R=[r.subs({V[i]:1 for i in dead}) for i,r in enumerate(R) if i not in dead]; V=[v for i,v in enumerate(V) if i not in dead]; R=[sp.expand(r) for r in R]
    if not V: return None
    try: T=[frozenset(m for m,c in sp.Poly(r,*V).terms() if c!=0) for r in R]
    except sp.PolynomialError: raise Bad
    return src,len(V),T
def read(a,b,c):
    out=[]; why=collections.Counter()
    def put(src,f):
        try: s=f()
        except (Bad,SyntaxError,TypeError,KeyError,ValueError,AttributeError,ZeroDivisionError): why[src,"not a polynomial or not read"]+=1; return
        if s is None or s[1]<2: why[src,"fewer than 2 variables"]+=1
        elif s[1]>5: why[src,"more than 5 variables"]+=1
        else: why[src,"used"]+=1; out.append(s)
    P=lambda t:ast.parse(t.replace("^","**").strip(),mode="eval").body
    meta=json.load(open(a+"/dysts/data/chaotic_attractors.json"))
    for k in ast.parse(open(a+"/dysts/flows.py").read()).body:
        f=[x for x in getattr(k,"body",[]) if isinstance(x,ast.FunctionDef) and x.name=="_rhs"]
        if not f or k.name not in meta: continue
        f=f[0]; g=[x.arg for x in f.args.args]
        if "t" not in g: continue
        def go():
            V=[sp.Symbol(x) for x in g[:g.index("t")]]; q=meta[k.name].get("parameters") or {}; q=json.loads(q) if isinstance(q,str) else q; env={str(v):v for v in V}
            for x in g[g.index("t")+1:]: env[x]=sp.Rational(str(q[x]))
            for s in f.body:
                if isinstance(s,ast.Assign): env[s.targets[0].id]=ex(s.value,env)
                elif isinstance(s,ast.Return): return system("dysts",V,[ex(z,env) for z in s.value.elts])
            raise Bad
        put("dysts",go)
    for p in sorted(glob.glob(b+"/Dataset/SysBioSR/**/equation.json",recursive=True)):
        def go():
            j=json.load(open(p)); V=[sp.Symbol(f"x_{i}") for i in range(j["dim"])]; return system("bio",V,[ex(P(z),{str(v):v for v in V}) for z in j["substituted"][0]])
        put("bio",go)
    for s in ast.parse(open(c+"/odeformer/odebench/strogatz_equations.py").read()).body:
        if isinstance(s,ast.Assign) and getattr(s.targets[0],"id","")=="equations":
            for d in s.value.elts:
                def go():
                    D={x.value:y for x,y in zip(d.keys,d.values)}; n=D["dim"].value; V=[sp.Symbol(f"x_{i}") for i in range(n)]; env={str(v):v for v in V}
                    for i,z in enumerate(D["consts"].elts[0].elts): env[f"c_{i}"]=ex(z,{})
                    return system("book",V,[ex(P(z),env) for z in D["eq"].value.split("|")])
                put("book",go)
    return out,why
# --- overlap -------------------------------------------------------------------------------
def lines(s):
    n=s[1]; o=[]
    for i,t in enumerate(s[2]):
        r=[(m[i],)+tuple(m[j] for j in range(n) if j!=i) for m in t]; u=[j for j in range(1,n) if any(m[j] for m in r)]
        o.append(min(tuple(sorted((m[0],)+tuple(m[j] for j in q) for m in r)) for q in itertools.permutations(u)))
    return o
D1={}
def dist(x,y):
    if abs(len(x)-len(y))>1: return 9
    k=(x,y) if x<y else (y,x)
    if k not in D1:
        w=max(len(x[0]),len(y[0])); a=[m+(0,)*(w-len(m)) for m in x]; b={m+(0,)*(w-len(m)) for m in y}
        D1[k]=min(len(set((m[0],)+tuple(m[j] for j in q) for m in a)^b) for q in itertools.permutations(range(1,w)))
    return D1[k]
def sdist(a,b):
    if a[1]!=b[1] or abs(sum(map(len,a[2]))-sum(map(len,b[2])))>1: return 9
    n=a[1]; return min(sum(len({tuple(m[j] for j in q) for m in a[2][q[i]]}^b[2][i]) for i in range(n)) for q in itertools.permutations(range(n)))
# --- cost of writing a law --------------------------------------------------------------------
kd=lambda m:(m[0],tuple(sorted((z for z in m[1:] if z),reverse=True)))
def slots(k,n):
    r=math.perm(n-1,len(k[1])) if len(k[1])<=n-1 else 1
    for c in collections.Counter(k[1]).values(): r//=math.factorial(c)
    return max(1,r)
CV={}
def covers(p,l,n):
    """places where part p sits in law l"""
    k=(p,l,n)
    if k not in CV:
        w=len(p[0]); S=set(l); o=set()
        if w<=n and len(p)<=len(l):
            for q in itertools.permutations(range(1,n),w-1):
                c=[]
                for m in p:
                    t=[0]*n; t[0]=m[0]
                    for j,z in zip(q,m[1:]): t[j]=z
                    c.append(tuple(t))
                if S.issuperset(c): o.add(frozenset(c))
        CV[k]=tuple(o)
    return CV[k]
class Book:
    def __init__(s,kinds): s.K=kinds; s.c=collections.Counter(); s.parts=[]; s.pc=collections.Counter()
    def bit(s,m,n): N=sum(s.c.values())+sum(s.pc.values())+.5*(len(s.K)+len(s.parts)); return math.log2(N/(s.c[kd(m)]+.5))+math.log2(slots(kd(m),n))
    def price(s,l,n):
        N=sum(s.c.values())+sum(s.pc.values())+.5*(len(s.K)+len(s.parts)); t={m:s.bit(m,n) for m in l}; T=sum(t.values()); f=lambda i:math.log2(math.factorial(i)); b=(T-f(len(l)),None)
        for p in s.parts:
            q=math.log2(N/(s.pc[p]+.5))+math.log2(max(1,math.perm(n-1,len(p[0])-1) if len(p[0])<=n else 1))
            for c in covers(p,l,n):
                v=T-sum(t[m] for m in c)+q-f(len(l)-len(c)+1)
                if v<b[0]: b=(v,(p,c))
        return b
    def tally(s,L):
        c,pc=collections.Counter(),collections.Counter()
        for l,n in L:
            u=s.price(l,n)[1] if s.parts else None
            if u: pc[u[0]]+=1
            for m in l:
                if not u or m not in u[1]: c[kd(m)]+=1
        s.c,s.pc=c,pc
def canon(q):
    q=list(q); n=len(q[0]); u=[j for j in range(1,n) if any(m[j] for m in q)]; return min(tuple(sorted((m[0],)+tuple(m[j] for j in z) for m in q)) for z in itertools.permutations(u))
def study(L,K,parts):
    b=Book(K); b.tally(L)
    if not parts: return b
    W=collections.defaultdict(set)
    for i,(l,n) in enumerate(L):
        if len(l)<=12:
            for k in(2,3):
                for q in itertools.combinations(l,k): W[canon(q)].add(i)
    C=sorted((p for p in W if len(W[p])>1),key=lambda p:(-len(W[p])*(len(p)-1),p))[:80]
    for _ in range(12):
        now=[b.price(*x)[0] for x in L]; best=(0,None)
        for p in C:
            if p in b.parts: continue
            own=sum(b.bit(m,len(p[0])) for m in p); b.parts.append(p); b.pc[p]=len(W[p]); g=sum(now[i]-b.price(*L[i])[0] for i in W[p])-own; b.parts.pop(); del b.pc[p]
            if g>best[0]: best=(g,p)
        if not best[1]: break
        b.parts.append(best[1]); b.pc[best[1]]=len(W[best[1]]); b.tally(L)
    return b
def fake(b,k,n,r):
    ks=[z for z in b.K if len(z[1])<=n-1]; w=[b.c[z]+1e-9 for z in ks]; o=set()
    for _ in range(3000):
        if len(o)>=k: break
        z=r.choices(ks,w)[0]; m=[0]*n; m[0]=z[0]
        for j,e in zip(r.sample(range(1,n),len(z[1])),z[1]): m[j]=e
        o.add(tuple(m))
    return tuple(sorted(o))
def split(job):
    D,seed,ch,nl=job; r=random.Random(f"r{seed}"); I=list(range(len(D))); r.shuffle(I); K=sorted({kd(m) for d in D for l,n in d for m in l}); X=D
    if ch: a=Book(K); a.tally([x for d in D for x in d]); X=[[(fake(a,len(l),n,r),n) for l,n in d] for d in D]
    L=[x for i in I[:nl] for x in X[i]]; kn={canon(l) for l,_ in L}; F,G=study(L,K,False),study(L,K,True); o={}
    for i in I[nl:]:
        Z=[x for x in X[i] if len(x[0])>=3 and all(dist(canon(x[0]),y)>1 for y in kn)]
        if Z: o[i]=sum(F.price(*x)[0]-G.price(*x)[0] for x in Z)/len(Z)
    return ch,o,len(G.parts)
def gain(name,D,pool,nl=80,reps=24):
    Z=pool.map(split,[(D,s,c,nl) for s in range(reps) for c in(0,1)],1); g=collections.defaultdict(list); h=[]
    for c,o,_ in Z:
        for i,v in o.items(): h.append(v) if c else g[i].append(v)
    x=[sum(v)/len(v) for v in g.values()]; b=sum(h)/max(1,len(h)); r=random.Random(3); k=len(x); B=sorted(sum(r.choices(x,k=k))/k for _ in range(4000)) if k else [0]
    print(f"{name}: systems {len(D)}, with a new law {k} | principles save beyond habit and chance {sum(x)/max(1,k)-b:+.2f} [{B[int(.025*len(B))]-b:+.2f}, {B[int(.975*len(B))]-b:+.2f}] bits | parts kept {sum(z[2] for z in Z if not z[0])/reps:.1f}",flush=True)
def world(seed,shared):
    r=random.Random(f"w{seed}{shared}"); T=[m for m in itertools.product(range(4),repeat=5) if 0<sum(m)<=3]; P=[]
    if shared:
        for i in range(12): P.append(frozenset(r.sample(T,2)) if i<4 else P[r.randrange(max(0,i-8) if i>=8 else 0,i-0 if i<8 else 8)]|frozenset(r.sample(T,1)))
    return [[(tuple(sorted((set(r.choice(P)) if P else set(r.sample(T,r.choice((2,3,4)))))|set(r.sample(T,r.choice((1,2,2,3)))))),5) for _ in range(3)] for _ in range(160)]
def count(seal,learn,least,gap):
    """systems left after overlap, and those with a law of >=least terms more than gap terms from every learned law"""
    keep=[]
    for s in seal:
        if all(sdist(s,q)>1 for q in learn) and all(sdist(s,q)>1 for q in keep): keep.append(s)
    K={l for s in learn for l in lines(s)}; return len(keep),sum(any(len(l)>=least and all(dist(l,k)>gap for k in K) for l in lines(s)) for s in keep)
if __name__=="__main__":
    t=time.time(); S,why=read(*sys.argv[1:4]); print("read:",{" / ".join(k):v for k,v in sorted(why.items())},flush=True); dy=[s for s in S if s[0]=="dysts"]; new=[s for s in S if s[0]!="dysts"]
    def spread(name,least,gap,reps=200):
        a=[];z=[]
        for q in range(reps):
            r=random.Random(f"half{q}"); se,mo=[],[]
            for src in("bio","book"): x=[s for s in new if s[0]==src]; r.shuffle(x); h=(len(x)+1)//2; se+=x[:h]; mo+=x[h:]
            u=count(se,r.sample(dy+mo,min(80,len(dy+mo))),least,gap); a.append(u[0]); z.append(u[1])
        a.sort(); z.sort(); print(f"{name}: sealed {len(se)}, learning pool {len(dy+mo)} | left after overlap median {a[reps//2]} ({a[0]}-{a[-1]}) | with a new law median {z[reps//2]} (range {z[0]}-{z[-1]}) | splits reaching 28: {sum(v>=28 for v in z)}/{reps}",flush=True)
    spread("contract rule (>=3 terms, >1 term away)",3,1); spread("loosest rule (any length, only identical laws excluded)",1,0); spread("  >=3 terms, only identical laws excluded",3,0)
    print("everything new sealed, dysts learned (all of it):",{f">={a} terms, >{b} away":count(new,dy,a,b) for a,b in((3,1),(3,0),(1,0))},flush=True)
    k=count(new,[],3,1); print("ceiling of the two new sets (nothing learned): systems after removing mutual overlap",k[0],"| with any law of 3 terms or more",k[1],flush=True)
    U=lambda ss:[[(tuple(sorted((m[i],)+tuple(m[j] for j in range(s[1]) if j!=i) for m in t)),s[1]) for i,t in enumerate(s[2])] for s in ss]
    with Pool(2) as p:
        for z in range(2): gain(f"made world, shared {z}",world(z,True),p,reps=6); gain(f"made world, not shared {z}",world(z,False),p,reps=6)
        gain("dysts only",U(dy),p); r=random.Random("half0"); mo=[]
        for src in("bio","book"): x=[s for s in new if s[0]==src]; r.shuffle(x); mo+=x[(len(x)+1)//2:]
        gain("learning pool (dysts + half of the new)",U(dy+mo),p)
    a,b=resource.getrusage(resource.RUSAGE_SELF),resource.getrusage(resource.RUSAGE_CHILDREN); print(f"CPU {a.ru_utime+b.ru_utime:.0f} s, clock {time.time()-t:.0f} s")
