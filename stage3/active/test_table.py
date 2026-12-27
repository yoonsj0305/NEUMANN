"""Does the table find what it should? human operations, machines, and things it cannot hold"""
import sys,os,time; HA=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HA+"/../neural/deep"]
from engine import *; import worlds as WO; from table import *; WO.F=lambda n:f"{HA}/../circle/worlds/{n}.json"
d,M,C,hid=WO.build("c1"); LGt=[tuple(random.Random(k).randrange(4) for _ in range(5+k%60)) for k in range(120)]
def f_(p): return lambda X:[G.safe(p,x,[]) for x in X]
G.UNARY.update(M)
print("M1",M["M1"].parts())
W=[]
for w in("c2","c3","c4","c5"):
    for k,m in WO.build(w)[1].items(): G.UNARY[w+k]=m; W.append((w+k,"x"))
G.UNARY.update(M)
for p in [("dedup","x")]+[(m,"x") for m in M]+W+[("M0",("M1","x")),("dedup",("M2",("inc","x"))),("evens",("dup",("M1","x"))),("cat","x","x"),("il","x",("inc","x")),("il",("M0","x"),"x"),("rotl",("M0","x"))]:
    t0=time.process_time(); t=Table(f_(p)); ok=t.learn(); print(p,ok,t.size() if ok else t.why,"asked",t.asked,"long lists right",sum(t.run(x)==G.run(p,x,[]) for x in LGt) if ok else "","of 120",round(time.process_time()-t0,2))
