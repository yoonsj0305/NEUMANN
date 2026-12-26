import sys,os; sys.path.insert(0,os.getcwd())
import time,random; from machines import *; from carry import Learner; import loop2 as G
ALL5=[t for n in range(6) for t in itertools.product(range(4),repeat=n)]; q=random.Random("questions:4"); X=ALL5[:85]+[ALL5[i] for i in q.sample(range(85,len(ALL5)),43)]; r=random.Random(7); LG=[tuple(r.randrange(4) for _ in range(r.randint(6,60))) for _ in range(100)]
def per(r):
    """a little machine for every symbol of its own: it sees only `me again` or `somebody else`"""
    k=2; nx=[[r.randrange(k) for _ in range(2)] for _ in range(k)]; e=[r.choice((0,1,1,2)) for _ in range(k)]; d=r.randrange(2)
    def f(x):
        x=x[::-1] if d else x; h=[0]*4; o=[]
        for a in x: o+=[a]*e[h[a]]; h=[nx[h[s]][0 if s==a else 1] for s in range(4)]
        return tuple(o[::-1] if d else o)
    return f
A=[draw(r) for _ in range(16)]; B=[]
while len(B)<16:
    f=per(r); T=[(x,f(x)) for x in X]
    if len({y for _,y in T})>20 and not smallest(T,ways(T)[0],8)[0]: B.append(f)
B[0]=lambda x:G.UNARY["dedup"](x)
for nm,Q in(("random machines",A),("one memory per symbol",B)):
    TT=[[(x,f(x)) for x in X] for f in Q]; right=lambda c,f:any(all(z(x)==f(x) for x in LG) for z in c)
    t=time.process_time(); c=[[z for d in ways(T) for z in smallest(T,d,16,3000000)[0]] for T in TT]; print(nm,"| exact (up to 16 states) fits",sum(map(bool,c)),"right",sum(right(z,f) for z,f in zip(c,Q)),"of",len(Q),round(time.process_time()-t,2),"s")
    for kind in("N","L"):
        s=Learner(kind); s(TT[:1]); t=time.process_time(); c=s(TT); print("   ",s.name,"fits",sum(map(bool,c)),"right",sum(right(z,f) for z,f in zip(c,Q)),round(time.process_time()-t,1),"s",[round(max([n or 0 for k,_,n in s.info if k==i],default=0),2) for i in range(len(Q))])
