"""the same tables (128 short lists), three ways to form what is carried. Right = the same answers on 100 lists of length 6-60"""
import time,random; from machines import *; from carry import Learner; from engine import questions; import loop2 as G
X=questions("compare"); r=random.Random("compare"); LG=[tuple(r.randrange(4) for _ in range(r.randint(6,60))) for _ in range(100)]; S={"two from the front, two from the back":(2,2,0),"three and two":(3,2,0),"three and three":(3,3,0),"own machine for every symbol":(2,2,1)}
F=dict(exact=Exact(),network=Learner("N"),linear=Learner("L")); right=lambda c,f:bool(c) and all(c[0](x)==f(x) for x in LG)
for nm,(a,b,e) in S.items():
    Q=[]
    while len(Q)<16:
        m=draw(r,a,b,e)
        if len({m(x) for x in X})>=30: Q.append(m)
    T=[[(x,m(x)) for x in X] for m in Q]; print(nm)
    for k,f in F.items():
        if k!="exact": f.learned(T[:1])
        t=time.process_time(); c=f(T) if k=="exact" else [z for i in range(0,16,8) for z,_ in f.learned(T[i:i+8])]; print(f"   {k:8s} answers the table {sum(map(bool,c)):2d}  right on long lists {sum(right(z,m) for z,m in zip(c,Q)):2d} of 16   {time.process_time()-t:.2f} cpu s",flush=True)
