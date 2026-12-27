"""python3 goals.py <set.mm> <out dir>   goals of propositional logic, written with -> and -. only (PLAN.md). Nothing is proved here.
The evaluation half is only counted: neither its statements nor its names are written to a file."""
import sys,os,io,contextlib,collections,hashlib,json,random; H=os.path.dirname(os.path.abspath(__file__)); sys.setrecursionlimit(100000)
src=open(H+"/../../venues/proofs.py").read().split("TH = [x for x in order")[0].replace("print(","(lambda *a,**k:None)(")
src=src.replace("logic = st[0] == '|-'; G = None","logic = st[0] == '|-'; G = None; STM[lab] = st; HYP[lab] = [h[2] for h in mand if h[1] == 'e' and h[2][0] == '|-']"); g={"__name__":"x","STM":{},"HYP":{}}; av=sys.argv; exec(compile(src,"p","exec"),g); A,order,STM,HYP,var=(g[k] for k in("A","order","STM","HYP","var"))
I=lambda a,b:("i",a,b); N=lambda a:("n",a); AND=lambda a,b:N(I(a,N(b))); OR=lambda a,b:I(N(a),b); BI=lambda a,b:N(I(I(a,b),N(I(b,a)))); XOR=lambda a,b:N(BI(a,b))
BIN={"->":I,"<->":BI,"/\\":AND,"\\/":OR,"-/\\":lambda a,b:N(AND(a,b)),"\\/_":XOR,"-\\/":lambda a,b:N(OR(a,b))}
def parse(t):
    def f(i):
        if t[i]=="-.": a,i=f(i+1); return N(a),i
        if t[i] in("if-","hadd","cadd"):
            k=t[i]; a,i=f(i+2); assert t[i]==","; b,i=f(i+1); assert t[i]==","; c,i=f(i+1); assert t[i]==")"
            return {"if-":lambda:OR(AND(a,b),AND(N(a),c)),"hadd":lambda:XOR(XOR(a,b),c),"cadd":lambda:OR(AND(a,b),AND(c,XOR(a,b)))}[k](),i+1
        if t[i]=="(":
            a,i=f(i+1); o=t[i]; b,i=f(i+1)
            if t[i]==o and o in("/\\","\\/"): c,i=f(i+1); r=BIN[o](BIN[o](a,b),c)
            else: r=BIN[o](a,b)
            assert t[i]==")"; return r,i+1
        assert t[i] in var; return t[i],i+1
    a,i=f(0); assert i==len(t); return a
DEF={"df-bi","df-an","df-or","df-3an","df-3or","df-nan","df-xor","df-nor","df-ifp","df-had","df-cad"}; ok={"ax-mp","ax-1","ax-2","ax-3"}|DEF; use={}; S={}; sz={}; bad=0
def size(t): return 1 if isinstance(t,str) else 1+sum(size(c) for c in t[1:])
def canon(t):
    m={}; f=lambda t:m.setdefault(t,f"v{len(m)}") if isinstance(t,str) else (t[0],)+tuple(f(c) for c in t[1:]); return f(t)
for x in order:
    G=A[x][2]
    if x in DEF or x in("ax-1","ax-2","ax-3"): S[x]=canon(parse(STM[x][1:])); continue
    if not G: continue
    u={n[0] for n in G[0] if n[0]!="h"}
    if not u<=ok: continue
    try:
        c=parse(STM[x][1:])
        for h in reversed(HYP[x]): c=I(parse(h[1:]),c)
    except (AssertionError,IndexError,KeyError): bad+=1; continue
    ok.add(x); use[x]=u; S[x]=canon(c); sz[x]=size(c)
def inst(a,b):
    s={}
    def m(p,q):
        if isinstance(p,str): return s.setdefault(p,q)==q
        return not isinstance(q,str) and p[0]==q[0] and all(m(c,d) for c,d in zip(p[1:],q[1:]))
    return m(a,b)
def vars_(t,o): (o.add(t) if isinstance(t,str) else [vars_(c,o) for c in t[1:]]); return o
def taut(t):
    V=sorted(vars_(t,set())); n=len(V)
    if n>14: return None
    M=(1<<(1<<n))-1; col={}
    for k,v in enumerate(V): b=1<<k; p=((1<<b)-1)<<b; r=0
    def column(k): w=1<<k; block=((1<<w)-1)<<w; out=0; step=2*w; [None for _ in ()]; 
    for k,v in enumerate(V):
        w=1<<k; block=((1<<w)-1)<<w; out=block; L=2*w
        while L<(1<<n): out|=out<<L; L*=2
        col[v]=out
    f=lambda t:col[t] if isinstance(t,str) else (M&~f(t[1]) if t[0]=="n" else (M&~f(t[1]))|f(t[2])); return f(t)==M
used=collections.Counter(u for x in use for u in use[x]); leaf=[x for x in use if not used[x] and sz[x]<=300]; big=sum(1 for x in use if not used[x] and sz[x]>300)
seen={}; [seen.setdefault(S[x],x) for x in leaf]; leaf=list(seen.values()); T=[taut(S[x]) for x in S if sz.get(x,0)<=300]
kept=[]
for x in sorted(leaf,key=lambda x:(sz[x],x)):
    if not any(inst(S[y],S[x]) for y in kept) and not any(inst(S[a],S[x]) for a in("ax-1","ax-2","ax-3")): kept.append(x)
side=lambda x:int(hashlib.sha256(("remainder "+repr(S[x])).encode()).hexdigest(),16)%2; dev=[x for x in kept if side(x)==0]; ev=[x for x in kept if side(x)==1]
anc={}
for x in use: anc[x]=set().union(*[anc.get(u,set())|{u} for u in use[x]])-{"ax-mp"}
print("theorems from the three axioms and definitions",len(use),"| could not be read",bad,"| never used by another",len(leaf),"(dropped for size over 300:",big,") | after removing special cases",len(kept)); print("goals: development",len(dev),"| evaluation",len(ev),"(counted only)")
print("decided by a truth table",sum(t is not None for t in T),"of",len(T),"| not true",sum(t is False for t in T)); q=lambda v:[sorted(v)[int(p*(len(v)-1))] for p in(0,.25,.5,.75,1)]
print("size of a development goal",q([sz[x] for x in dev]),"| variables",q([len(vars_(S[x],set())) for x in dev]))
shared=collections.Counter(a for x in dev for a in anc[x] if a in use); print("middle theorems behind the development goals",len(shared),"| behind two or more",sum(v>1 for v in shared.values()))
# steps that need something the goal does not say
def free(x):
    c=set(t for t in STM[x][1:] if t in var); return [set(t for t in h[1:] if t in var)-c for h in HYP[x]]
st=collections.Counter(); per=[]
for x in dev:
    k=n=0
    for nd in A[x][2][0]:
        if nd[0]=="h": continue
        if len(nd)==1: continue
        F=[{"m"}]*2 if nd[0]=="ax-mp" else free(nd[0]); hid=[bool(f) for f in F]; n+=1
        if not any(hid): st["everything below is fixed by the goal"]+=1
        else: k+=1; common=len(F)>1 and bool(set.intersection(*[f for f in F if f])) and sum(hid)>1; st["an unknown middle, shared by two parts" if common else "an unknown middle in one part"]+=1
    per.append(k)
print("steps of the human proofs of development goals (steps with parts)",dict(st),"| goals whose top proof needs no unknown middle",sum(k==0 for k in per),"of",len(per))
os.makedirs(av[2],exist_ok=True); json.dump(dict(goals={x:S[x] for x in dev},lemmas={a:S[a] for a in shared if sz[a]<=300},anc={x:sorted(a for a in anc[x] if a in use) for x in dev},alllemmas=[a for a in shared if sz[a]<=300]),open(av[2]+"/dev.json","w"))
