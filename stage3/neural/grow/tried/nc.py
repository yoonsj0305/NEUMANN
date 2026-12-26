import sys,os; sys.path.insert(0,os.getcwd()); KIND=sys.argv[1]
from engine import *; from strike import Former as FE; from symb import Former as FS; from learn import Former as FL
F=FE(); S=FS(); tab=questions(4); prog=lambda p:[(x,G.safe(p,x,[])) for x in tab]; lg=random.Random(1); LONG=[tuple(lg.randrange(4) for _ in range(lg.randint(6,16))) for _ in range(60)]
C="rev sort tail init evens odds rotl rotr dedup head last inc".split(); seen=set(); Q=[]
for p in [(a,"x") for a in C]+[(a,(b,"x")) for a in C for b in C]+[(a,(b,(c,"x"))) for a in("dedup","rotr","tail","sort","rev") for b in("rotr","dedup","tail","sort","evens") for c in("dedup","init","rotl","odds")]:
    T=prog(p); k=tuple(y for _,y in T)
    if k in seen or not ok_table(T): continue
    seen.add(k); good=lambda q:q is not None and all(q(x)==G.safe(p,x,[]) for x in LONG)
    if not good(S.one(T)) and not any(good(q) for q in F.candidates(T,writes(T),4)): Q.append((p,T))
print([p for p,_ in Q]) if KIND=="0" else 0; print("tables",len(seen),"not formed by the exact part",len(Q)); KIND=="0" and sys.exit(); f=FL(KIND,*((350,8,4,120) if KIND=="N" else (250,8,2,100))); t=time.process_time(); got=[]
for b in range(0,len(Q),8):
    for (p,T),(r,near) in zip(Q[b:b+8],f([[z for z in T if len(z[1])<=10] for _,T in Q[b:b+8]])): ok=r is not None and all(r(x)==G.safe(p,x,[]) for x in LONG); got.append((ok,round(near,2),p))
print(KIND,"formed",sum(o for o,_,_ in got),"of",len(got),"fits short only",sum(n==1 and not o for o,n,_ in got),"cpu",round(time.process_time()-t,1)); [print("  ",g) for g in sorted(got,reverse=True)[:40]]
