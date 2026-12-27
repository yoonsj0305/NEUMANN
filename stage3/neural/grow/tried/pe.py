import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from strike import Former as FE; import cProfile,pstats
F=FE(); tab=questions(4); prog=lambda p:[(x,G.safe(p,x,[])) for x in tab]
Q=[("sort","x"),("dedup",("rotr","x")),("rotl",("sort","x")),("tail",("odds","x")),("dedup",("rev",("init","x"))),("cat","x",("last",("dedup","x"))),("dup",("rotl","x")),("rotl",("rotl","x"))]
F.candidates(prog(("rev","x")),{},4)
for p in Q: T=prog(p); t=time.process_time(); c=F.candidates(T,writes(T),4); print(p,round(time.process_time()-t,3),[r.size() for r in c])
pr=cProfile.Profile(); pr.enable(); [F.candidates(prog(p),writes(prog(p)),4) for p in Q]; pr.disable(); pstats.Stats(pr).sort_stats("tottime").print_stats(14)
