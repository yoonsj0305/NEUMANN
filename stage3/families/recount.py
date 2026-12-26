"""Independent recount of section 4 of FAMILIES.md, by the executor. The file of systems is only read (parsed), never run. No integration, search or learning.
python3 -I recount.py <folder with dysts/>     Same questions as hidden.py, separate code; then two questions it did not ask:
 (a) is a line of an equation that comes back a piece of knowledge, or only a very short line?   (b) how many observed numbers does a row carry?"""
import ast,json,sys,itertools,collections,random
from fractions import Fraction as Q
R=sys.argv[1]; src=open(R+"/dysts/flows.py").read(); meta=json.load(open(R+"/dysts/data/chaotic_attractors.json"))
class No(Exception): pass
# a polynomial = {exponents: coefficient}
def add(a,b,s=1):
    r=dict(a)
    for m,c in b.items():
        r[m]=r.get(m,0)+s*c
        if abs(r[m])<1e-12: del r[m]
    return r
def mul(a,b):
    r={}
    for m,c in a.items():
        for n,d in b.items(): k=tuple(x+y for x,y in zip(m,n)); r[k]=r.get(k,0)+c*d
    return {m:c for m,c in r.items() if abs(c)>1e-12}
def poly(e,env,n):
    z=(0,)*n; g=lambda x:poly(x,env,n)
    if isinstance(e,ast.Constant): return {z:Q(str(e.value))} if e.value else {}
    if isinstance(e,ast.Name):
        if e.id not in env: raise No("name")
        return env[e.id]
    if isinstance(e,ast.UnaryOp): return mul(g(e.operand),{z:Q(-1)}) if isinstance(e.op,ast.USub) else g(e.operand)
    if isinstance(e,ast.BinOp):
        a=g(e.left); b=g(e.right); c=b.get(z,Q(0)) if set(b)<={z} else None
        if isinstance(e.op,ast.Add): return add(a,b)
        if isinstance(e.op,ast.Sub): return add(a,b,-1)
        if isinstance(e.op,ast.Mult): return mul(a,b)
        if isinstance(e.op,ast.Div):
            if not c: raise No("division")
            return mul(a,{z:1/c})
        if isinstance(e.op,ast.Pow):
            if c is None: raise No("power")
            if set(a)<={z}: return {z:Q(str(float(a.get(z,0))**float(c)))}
            if c.denominator!=1 or c<0: raise No("power")
            r={z:Q(1)}
            for _ in range(int(c)): r=mul(r,a)
            return r
    raise No(type(e).__name__)
S=[]; why=collections.Counter()
for c in ast.parse(src).body:
    if not isinstance(c,ast.ClassDef): continue
    f=[x for x in c.body if isinstance(x,ast.FunctionDef) and x.name=="_rhs"]
    if not f or c.name not in meta: why["no equation"]+=1; continue
    f=f[0]; a=[x.arg for x in f.args.args]
    if "t" not in a: why["no equation"]+=1; continue
    k=a.index("t"); V=a[:k]; n=len(V); P=meta[c.name].get("parameters") or {}; P=json.loads(P) if isinstance(P,str) else P
    try:
        env={v:{tuple(int(i==j) for j in range(n)):Q(1)} for i,v in enumerate(V)}
        for p in a[k+1:]:
            if isinstance(P[p],list): raise No("list parameter")
            env[p]={(0,)*n:Q(str(P[p]))} if P[p] else {}
        out=None
        for s in f.body:
            if isinstance(s,ast.Assign) and len(s.targets)==1 and isinstance(s.targets[0],ast.Name): env[s.targets[0].id]=poly(s.value,env,n)
            elif isinstance(s,ast.Return): out=[poly(e,env,n) for e in s.value.elts]
            elif isinstance(s,ast.Expr): pass
            else: raise No("statement")
        if n<3 or not out or len(out)!=n: raise No("shape")
        S.append((c.name,n,out))
    except No as e: why[str(e)]+=1
print("systems read",len(S),"by dimension",dict(collections.Counter(n for _,n,_ in S)),"| not read",dict(why))
def d(p,h):                                                                 # derivative by variable h
    r={}
    for m,c in p.items():
        if m[h]: k=list(m); k[h]-=1; r[tuple(k)]=r.get(tuple(k),0)+c*m[h]
    return r
C=collections.Counter()
for _,n,r in S:
    for h in range(n):
        D=[x for x in(d(r[i],h) for i in range(n) if i!=h) if x]
        C["D" if not D else "A" if any(set(x)=={(0,)*n} for x in D) else "B" if any(all(m[h]==0 for m in x) for x in D) else "C"]+=1
N=sum(C.values()); print("one variable hidden:",N,{k:f"{C[k]} ({100*C[k]/N:.0f}%)" for k in "ABCD"})
print("numbers observed in a row when one is hidden:",dict(sorted(collections.Counter(n-1 for _,n,_ in S for _ in range(n)).items())))
one=collections.Counter()
for _,n,r in S:
    if n!=3: continue
    for o in range(3):
        H=[i for i in range(3) if i!=o]; p=r[o]; q={}
        for j in range(3): q=add(q,mul(d(p,j),r[j]))
        det=add(mul(d(p,H[0]),d(q,H[1])),mul(d(p,H[1]),d(q,H[0])),-1); one["never" if not det else "everywhere" if set(det)=={(0,0,0)} else "with breaks"]+=1
print("only one variable seen (3 dimensions):",dict(one))
def line(n,r,i): o=[j for j in range(n) if j!=i]; return min(tuple(sorted((m[i],)+tuple(m[j] for j in q) for m in r[i])) for q in itertools.permutations(o))
def whole(n,r): return min(tuple(tuple(sorted(tuple(m[j] for j in q) for m in r[i])) for i in q) for q in itertools.permutations(range(n)))
L=[(s,n,line(n,r,i)) for s,n,r in S for i in range(n)]; where=collections.defaultdict(set); [where[n,l].add(s) for s,n,l in L]; back=lambda x:len(where[x[1],x[2]])>1
print("a line's shape is found in another system:",sum(map(back,L)),"/",len(L),f"= {100*sum(map(back,L))/len(L):.0f}% | whole systems:",sum(len(v)>1 for v in [ [t for t in S if whole(t[1],t[2])==w] for w in {whole(n,r) for _,n,r in S}] for _ in v))
print("(a) by number of terms in the line: terms, lines, share that comes back")
for t in sorted({len(x[2]) for x in L}): z=[x for x in L if len(x[2])==t]; print("    ",t,len(z),f"{100*sum(map(back,z))/len(z):.0f}%")
nl=lambda x:any(sum(m)>1 for m in x[2]);
for nm,f in(("nonlinear lines",nl),("nonlinear, 3 or more terms",lambda x:nl(x) and len(x[2])>2),("nonlinear, 4 or more terms",lambda x:nl(x) and len(x[2])>3)): z=[x for x in L if f(x)]; print("    ",nm,len(z),f"come back {100*sum(map(back,z))/len(z):.0f}%")
# what would come back by chance: lines with as many terms, each term drawn as often as it occurs in the list
rnd=random.Random(0); T=collections.defaultdict(list); [T[n].extend(l) for _,n,l in L]; ch=collections.defaultdict(list)
for _ in range(200):
    G=[]
    for s,n,l in L:
        w=set()
        while len(w)<len(l): w.add(rnd.choice(T[n]))
        o=range(1,n); G.append((s,n,min(tuple(sorted((m[0],)+tuple(m[1+j] for j in q) for m in w)) for q in itertools.permutations(range(n-1)))))
    W=collections.defaultdict(set); [W[n,l].add(s) for s,n,l in G]
    for nm,f in(("all lines",lambda x:True),("nonlinear, 3 or more terms",lambda x:nl(x) and len(x[2])>2)): z=[x for x in G if f(x)]; ch[nm].append(sum(len(W[x[1],x[2]])>1 for x in z)/len(z))
print("     by chance alone:",{k:f"{100*sum(v)/len(v):.0f}%" for k,v in ch.items()})
