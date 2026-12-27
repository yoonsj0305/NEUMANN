"""PLAN 2. How often a law hidden in the lessons looks like a tested law (up to one step), by how long the lists are on which we look"""
import sys,os,random,io,contextlib
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../i0"]; W5="/home/claude/i0/w5"; sys.argv=["judge5.py",W5,"/tmp/none.json"]
with contextlib.redirect_stdout(io.StringIO()): from judge5 import *
import selfworld as Q
laws=[]
for s in range(1200):
    try: law,cal,_=Q.make(f"train{s}",Z[:1])
    except Exception: continue
    laws+=[p for p,m in zip(law,cal) if len(m)>=2]
r=random.Random(5); rnd=lambda a,b,n:[tuple(r.randrange(4) for _ in range(r.randint(a,b))) for _ in range(n)]
for nm,X in(("all lists of length 0-3 (what I0 saw)",Z),("64 lists of length 4-5",rnd(4,5,64)),("64 lists of length 6-8",rnd(6,8,64)),("64 lists of length 10-20",rnd(10,20,64))):
    key=lambda f:tuple(map(str,f)); mine=collections.Counter(key([Q.ev(p,u,[]) for u in X]) for p in laws); n=0; hit=0; tot=0
    for (w,h) in FM:
        C=W[w][0]; p=lambda u:ev(("I",h,"x"),u,C); F={key([p(u) for u in X])}|{key([one(o,p(u)) for u in X]) for o in OP}|{key([p(one(o,u)) for u in X]) for o in OP}; c=sum(mine[k] for k in F)
        if h in NEED[w]: tot+=1; hit+=c>0; n+=c
    print(f"{nm:40s} needed laws with a like among {len(laws)} lessons: {hit} of {tot} | lessons that are such a like: {n}")
