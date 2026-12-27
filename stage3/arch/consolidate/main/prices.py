"""Prices of the elementary actions, measured without the engine. Run once; the rounded numbers are written into the contract and never refitted to results."""
import timeit,random
r=random.Random(1); INV=[("sq",("inc",("half","x")))]; g=dict(U={"inc":lambda n:n+1,"sq":lambda n:n*n,"half":lambda n:n//2,"popc":lambda n:bin(n).count("1"),"tri":lambda n:n*(n+1)//2},B={"add":lambda a,b:a+b},big=lambda v:v>10**15,INV=INV,sets=[frozenset([5]),frozenset([7]),frozenset([9])],vals=(5,8,9),s=set(),d={i:[i] for i in range(4096)},p=[1,2,3,4,5,6,7,8],W=[0]*9)
def run(p,x,inv):
    if p=="x": return x
    h=p[0]
    if h=="I": return run(inv[p[1]],run(p[2],x,inv),inv)
    if h=="H": return 0
    if len(p)==2: return g["U"][h](run(p[1],x,inv))
    return g["B"][h](run(p[1],x,inv),run(p[2],x,inv))
def verify(p,T,inv):
    for x,y in T:
        try: v=run(p,x,inv)
        except Exception: v=None
        if v is None or g["big"](v): v=None
        if v!=y: return False
    return True
g.update(run=run,verify=verify,P=("inc",("I",0,("tri","x"))),v1=tuple(r.randrange(999) for _ in range(40)),v2=tuple(r.randrange(999) for _ in range(40)),seen={tuple(r.randrange(999) for _ in range(40)) for _ in range(9999)})
g["T"]=[(3,run(g["P"],3,INV)),(4,-1)]
def t(what,s,k,n=100000): print(f"{what:66s}{min(timeit.repeat(s,globals=g,number=n,repeat=7))/n/k*1e9:7.1f} ns")
t("node of a program run by the shared executor (8 nodes, one law)","run(P,3,INV)",8)
t("same, inside a check of two examples (16 nodes)","verify(P,T,INV)",16)
t("one operation on one element of a value, with its size test (40)","nv=tuple(B['add'](a,b) for a,b in zip(v1,v2)); any(big(t) for t in nv); nv in seen",40,20000)
t("one membership test when a meeting is examined (2 tested)","all(vals[a] in sets[a] for a in range(3))",2)
t("one element put into a requirement set (8)","s.update(p)",8)
t("one table look-up","d.get(77)",1)
t("one counter line (overhead of measuring)","W[1]+=1",1)
# as in use: many stored requirement triples scattered in memory; the first test always holds (candidates are found through it)
for m in(100,20000):
    c=[((),tuple(frozenset([5] if j==0 else r.sample(range(4096),r.choice((1,1,2,4,8)))) for j in range(3))) for _ in range(m)]; r.shuffle(c); g["cands"]=c
    t(f"one meeting examined and rejected, {m} stored","for ch,S in cands:\n    if all(vals[a] in S[a] for a in range(3)): pass",m,max(3,200000//m))
