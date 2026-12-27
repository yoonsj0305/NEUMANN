"""The two operations nobody formed (sort, dedup): the first fit fails on longer lists; forty of those failures (length 6-9) go back into the lessons, and the same machine learns once more from the start.  python3 back.py <N|L>"""
import sys; kind=sys.argv[1]; from cell2 import *
Z=places(); r=random.Random("back"); more=list(dict.fromkeys(tuple(r.randrange(4) for _ in range(r.randint(6,9))) for _ in range(60)))[:40]; r=random.Random("form test"); LONG={a:[tuple(r.randrange(4) for _ in range(r.randint(*a))) for _ in range(100)] for a in((10,19),(20,30),(100,100))}; t0=time.process_time()
for o in("sort","dedup"):
    f=G.UNARY[o]; T={x:f(x) for x in Z+more}
    for seed in(0,1): P,l=fit(T,kind,1000,seed,9); z={str(a):float(np.mean([p==f(x) for p,x in zip(run_hard(P,X,kind,140),X)])) for a,X in LONG.items()}; print(kind,o,"seed",seed,"loss",round(l,4),"lessons",float(np.mean([p==T[x] for p,x in zip(run_hard(P,list(T),kind,40),T)])),z,"CPU",round(time.process_time()-t0),flush=True)
