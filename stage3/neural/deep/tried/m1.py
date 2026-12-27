import sys,os; sys.path.insert(0,os.getcwd())
import time,random; from machines import *; import loop2 as G
ALL5=[t for n in range(6) for t in itertools.product(range(4),repeat=n)]; q=random.Random("questions:4"); X=ALL5[:85]+[ALL5[i] for i in q.sample(range(85,len(ALL5)),43)]; r=random.Random(7); LG=[tuple(r.randrange(4) for _ in range(r.randint(6,60))) for _ in range(100)]
B=Exact()
for kf,kb,ea in((2,1,0),(3,1,0),(4,1,0),(2,2,0),(3,2,0),(3,3,0),(2,1,1),(1,3,1),(2,2,1),(3,2,1)):
    ok=fit=0; t=time.process_time()
    for _ in range(40):
        m=draw(r,kf,kb,ea); T=[(x,m(x)) for x in X]; c=B([T])[0]; fit+=bool(c); ok+=any(all(z(x)==m(x) for x in LG) for z in c)
    print((kf,kb),"each" if ea else "","fits",fit,"right on long",ok,"of 40",round((time.process_time()-t)/40*1000,1),"ms")
for f in("dedup","odds","tail","init","inc","rev","sort"): m=G.UNARY[f]; T=[(x,m(x)) for x in X]; t=time.process_time(); c=B([T])[0]; print(f,[(z.kf,z.kb,z.each,all(z(x)==m(x) for x in LG)) for z in c],round((time.process_time()-t)*1000,1),"ms")
