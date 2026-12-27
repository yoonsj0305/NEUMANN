import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from strike import Former as FE; from symb import Former as FS
F=FE(); S=FS(); places(questions(4)[85:]); S.shelf(); tab=questions(4); prog=lambda p:[(x,G.safe(p,x,[])) for x in tab]; lg=random.Random(1); LONG=[tuple(lg.randrange(4) for _ in range(lg.randint(6,20))) for _ in range(60)]
for p in [("dedup",("rev",("init","x"))),("dedup",("rotr","x")),("tail",("tail","x")),("tail",("odds","x")),("rev",("rotl","x")),("dedup",("evens","x")),("head",("sort","x")),("last",("dedup","x")),("rotl",("dedup","x")),("dedup","x"),("sort",("dedup","x"))]:
    c=F.candidates(prog(p),{},1)
    for kind,a in atoms(c[0]) if c else []:
        t=time.process_time(); z=S.split(a,LONG); print(p,kind,a.size(),"->",z and [(q.size(),q.parts()) for q in z],round(time.process_time()-t,3))
