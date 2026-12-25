"""Clean tables first: each hidden operation, and each with one or two others around it.  python3 clean.py <N|L|S> <steps> <seeds>"""
import sys,time,random; kind,steps,seeds=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); from rule import *
if kind=="S": from symb import Former
else: from learn import Former
from selfworld import ev
Z=[val(int(k)) for k in PL_]; r=random.Random("clean"); LONG=[tuple(r.randrange(4) for _ in range(n)) for n in [10]*40+[20]*40+[100]*20]; F=[(o,(o,"x")) for o in("rev","sort","dedup","inc")]; r=random.Random("around")
for o in("rev","sort","dedup","inc"):
    for k in range(5):
        p=(o,"x")
        for _ in range(1 if k<3 else 2): q=r.choice([u for u in UN if u!=o]); p=(q,p) if r.random()<.5 else sub(p,(q,"x"))
        F.append((o+"+",p))
f=Former(kind,steps,8,seeds,*map(int,sys.argv[4:])); t0=time.process_time(); T=[[(x,G.run(p,x,[])) for x in Z] for _,p in F]; T=[[(x,y) for x,y in t if len(y)<=10] for t in T]; n={}
for i in range(0,len(F),8):
    for (nm,p),(q,near) in zip(F[i:i+8],f(T[i:i+8])):
        ok=q is not None and all(q(x)==G.run(p,x,[]) for x in LONG); n.setdefault(nm,[]).append(ok); print(kind,p,"table %.2f"%near,"exact at 10, 20, 100:",ok,"" if q is None else f"size {q.size()} {q.parts()}",flush=True)
print(kind,{k:f"{sum(v)}/{len(v)}" for k,v in n.items()},"CPU",round(time.process_time()-t0,1))
