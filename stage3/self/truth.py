"""What the judge knows, worked out in a process of its own before any search: the right answers of every problem on 24 questions of the world and 300 long lists.  python3 truth.py <folder of worlds> <world> ..."""
import sys,os,json,random; HS=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HS+"/../neural/deep"]
from engine import *; import worlds as WO; fold=sys.argv[1]; WO.F=lambda n:f"{fold}/{n}.json"; r_=random.Random("judge self"); LG=[tuple(r_.randrange(4) for _ in range(r_.randint(*a))) for a,n in(((6,20),200),((30,60),60),((100,200),40)) for _ in range(n)]
for w in sys.argv[2:]:
    assert not MADE; d,M,C,hid=WO.build(w); po=[i for i,c in enumerate(C) if c[1]]; out=[]
    def ops(p,a): 
        if p=="x": return a
        if p[0]=="I": ops(hid[p[1]],a); return ops(p[2],a)
        if p[0] in M: a.append(p[0])
        [ops(c,a) for c in p[1:]]; return a
    with WO.On(M):
        for i in po: f=G.make_task(C[i][2],hid,f"{d['seed']}:{i}")["final"]; out.append(dict(hidden=ops(C[i][2],[]),ask=[[list(x),list(y)] for x,y in f]+[[list(x),list(G.run(C[i][2],x,hid))] for x in LG]))
    json.dump(out,open(f"{HS}/truth/{w}.json","w"))
print("truth for",sys.argv[2:],"cpu",round(time.process_time(),1))
