import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from cell import used; from strike import Former as FE; from symb import Former as FS
F=FE(); S=FS(); G.UNARY.update({}); tab=ALL5[:85]+[z for z in questions(4)[85:]]
prog=lambda p:[(x,G.safe(p,x,[])) for x in tab]
C=[p for p in ["rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","head","last","inc"]]
P1=[(a,"x") for a in C]; P2=[(a,(b,"x")) for a in C for b in C]; seen={}; tot=[0,0,0]; ts=te=0; bad=[]; lg=random.Random(1); LONG=[tuple(lg.randrange(4) for _ in range(lg.randint(6,40))) for _ in range(60)]
for p in P1+P2+[("dedup",("rev",("init","x"))),("dedup",("rotr",("sort","x"))),("cat","x",("last",("dedup","x"))),("cat","x",("last","x")),("cat",("head","x"),"x")]:
    T=prog(p); k=tuple(y for _,y in T)
    if k in seen or not ok_table(T): continue
    seen[k]=p; t=time.process_time(); r=S.one(T); ts+=time.process_time()-t; t=time.process_time(); c=F.candidates(T,writes(T),4); te+=time.process_time()-t; lo=[all(q(x)==G.safe(p,x,[]) for x in LONG) for q in c]; sl=r is not None and all(r(x)==G.safe(p,x,[]) for x in LONG)
    tot[0]+=1; tot[1]+=sl; tot[2]+=any(lo)
    if sl!=any(lo) or not any(lo): bad.append((p,"S",sl,"E",lo[:4],c and c[0].size()))
print("tables",tot[0],"S right on long lists",tot[1],round(ts,1),"s  E",tot[2],round(te,1),"s"); [print("  ",b) for b in bad]
