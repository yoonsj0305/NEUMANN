import sys,os; sys.path.insert(0,os.getcwd())
from engine import *
places(ALL5[85:128]); give(UN); L.clearlaws(); L.clearrules(); n=L.shelf(500000,6); PL0=[val(int(k)) for k in Sp.PL_]; print("shelf",n,L.shelfn())
for p in [("rev",("evens",("rev","x"))),("rev",("odds",("rev","x"))),("sort",("dedup","x")),("dedup",("rev",("init","x"))),("inc",("inc","x"))]:
    row=I32([vid(G.safe(p,x,[])) for x in PL0]); o=np.empty(64,np.int32); k=L.onshelf(P(row),P(o),64); print(p,k,[shelf_prog(h) for h in o[:min(k,2)]])
