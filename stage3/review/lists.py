"""Counting only (PLAN.txt, second count). The evaluator's hand-written tables of the 84 unsolved external list functions. Nothing is solved."""
import sys,os,ast,copy,collections; H=os.path.dirname(os.path.abspath(__file__)); os.chdir(H+"/../results/L3/midq"); sys.path[:0]=[os.getcwd()]
import re; src=open("defs.py").read(); D=re.search(r"D='''\n(.*?)'''",src,re.S).group(1)
P={}
for l in D.strip().split("\n"):
    i,rows,cols,pcs=l.split("|"); c=[tuple(z.split("=",1)) for z in cols.split(";") if z]; e=[]
    for p in pcs.split("/") if False else re.split(r"(?<!/)/(?!/)",pcs):
        w,rest=p.split(":",1); rest=rest.lstrip(":")
        k,v=(rest[1:].split(":",1) if rest.startswith("=") else rest.split(":",1)); e+=[k,v]
    P[i]=(c,e)
NAMES={"x","u","t","y","j","lo","hi","nu"}
def tree(s,env):
    """columns by their definition, so that the same law under two names is one"""
    n=ast.parse(s,mode="eval").body if isinstance(s,str) else s
    if isinstance(n,ast.Constant): return ("c",n.value)
    if isinstance(n,ast.Name):
        a=n.id; b,suf=(a[:-2],a[-2:]) if a[-2:] in("_F","_L","_D","_U") else (a,"")
        z=("col",env[b]) if b in env else ("n",b); return (suf,z) if suf else z
    if isinstance(n,ast.BinOp): return (type(n.op).__name__,tree(n.left,env),tree(n.right,env))
    if isinstance(n,ast.Call): return (n.func.id,)+tuple(tree(a,env) for a in n.args)
    raise ValueError(ast.dump(n))
W=dict(eq=4,no=1,min=1,max=1,at=1,T=1)
def size(t,K=()):
    if t in K: return 1
    if t[0]=="c": return 0
    if t[0]=="n": return dict(lo=2,hi=3,nu=2).get(t[1],0)
    if t[0]=="col": return 0
    if t[0][0]=="_": return 1
    if t[0]=="eq" and "eq" in K: return 1+sum(size(a,K) for a in t[1:])
    return W.get(t[0],1)+sum(size(a,K) for a in t[1:])
def subs(t,o):
    if t[0] in("c","n","col"): return o
    o.add(t); [subs(a,o) for a in t[1:]]; return o
L={}
for i,(c,e) in P.items():
    env={}; laws=[]
    for n,d in c: t=tree(d,env); laws.append(t); env[n]=t
    L[i]=laws+[tree(z,env) for z in e]
S={i:set().union(*[subs(t,set()) for t in l]) for i,l in L.items()}; N=collections.Counter(t for s in S.values() for t in s); rep={t for t,k in N.items() if k>1 and size(t)>=2}
long0={i:max(size(t) for t in l) for i,l in L.items()}; big=[i for i in L if long0[i]>4]
def other(i): return {t for t in rep if N[t]-(t in S[i])>=1}
a=[i for i in big if max(size(t,{"eq"}) for t in L[i])<=4]; b=[i for i in big if max(size(t,other(i)) for t in L[i])<=4]; c=[i for i in big if max(size(t,other(i)|{"eq"}) for t in L[i])<=4]
print("problems",len(L),"| longest law over 4 operations",len(big),"| brought to 4 or less: by the one word eq",len(a),"| by expressions seen in another problem",len(b),"| both",len(c))
print("distinct expressions of 2 or more",sum(size(t)>=2 for t in N),"| in two problems or more",len(rep),"sizes",sorted(collections.Counter(size(t) for t in rep).items()))
print("most common",[(k,size(t),str(t)[:110]) for t,k in sorted(((t,N[t]) for t in rep),key=lambda z:-z[1])[:12]])
near=[("c085","c123"),("c010","c130"),("c015","c129"),("c027","c028"),("c088","c089"),("c035","c088"),("c036","c089")]; same=[(p,q) for p in L for q in L if p<q and set(L[p])==set(L[q])]; tw=collections.Counter(); print("pairs of problems whose whole table is the same",same)
cl=[]; 
for i in L:
    if any(i in s for s in cl): continue
    cl.append({i}|{q for p,q in same if p==i}|{p for p,q in same if q==i})
keep={min(s) for s in cl}; N2=collections.Counter(t for i in keep for t in S[i]); rep2={t for t,k in N2.items() if k>1 and size(t)>=2}; b2=[i for i in big if i in keep and max(size(t,{q for q in rep2 if N2[q]-(q in S[i])>=1}|{"eq"}) for t in L[i])<=4]; a2=[i for i in a if i in keep]
print("one of each such family kept:",len(keep),"| long",sum(i in keep for i in big),"| by eq",len(a2),"| by both",len(b2))
