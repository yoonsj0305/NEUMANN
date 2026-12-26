import sys,os; sys.path.insert(0,os.getcwd()); import time
from engine import *; from machines import *; from scan import inside
X=questions("h1"); places(X[85:]); r=random.Random(3); LG=[tuple(r.randrange(4) for _ in range(r.randint(6,40))) for _ in range(80)]
for g in ("sort","dedup","evens","head","last","tail","init","rev","dup"):
    f=G.UNARY[g]; fit=ok=0; t=time.process_time(); fail=0; tf=0
    for _ in range(30):
        m=draw(r,each=0); row=I32([vid(f(m(x))) for x in X]); c=inside(row,UN.index(g)); fit+=bool(c); ok+=any(all(f(q(x))==f(m(x)) for x in LG) for q in c)
    print(g,"fits",fit,"right",ok,"of 30",round((time.process_time()-t)/30*1000,1),"ms")
