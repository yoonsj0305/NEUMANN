"""Are the counts exact? Slow, independent counting of every executed node and operation, on a throw-away toy world with small budgets."""
from run import *
import importlib.util
T,ids=world("smoke-only:3"); n=dict(nodes=0,inner=0,ops=0,put=0,law=0); r0=G.run
def slow(p,x,inv):
    n["nodes"]+=1
    if p!="x" and p[0] not in("I","H"): n["inner"]+=1
    return r0(p,x,inv)
G.run=slow; r0=__import__("types").FunctionType(r0.__code__,G.__dict__,"run",r0.__defaults__)
def wrap(d):
    for k,f in list(d.items()): d[k]=(lambda f:lambda *a:(n.__setitem__("ops",n["ops"]+1),f(*a))[1])(f)
wrap(G.UNARY); wrap(G.BINARY); m0=G.meter
def m1(op,k,inv,direct):
    if isinstance(op,tuple): n["law"]+=k
    m0(op,k,inv,direct)
G.meter=m1
for a in "KL":
    for k in n: n[k]=0
    q=learn(T,ids,"s",RULE[a],None,1e9,1000,16000); direct=n["ops"]-n["inner"]; print(a,q["why"],len(q["hist"]),"cycles, laws",len(q["inv"]),"| nodes counted",q["m"][0],"executed",n["nodes"],"| element operations counted",q["m"][1]-n["law"],"executed",direct)
    assert abs(q["m"][0]/n["nodes"]-1)<.01 and abs((q["m"][1]-n["law"])/direct-1)<.01
print("exact to 1%")
