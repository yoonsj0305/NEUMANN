"""Used worlds only: how far down the shelf of known programs do the surroundings of the hidden call lie? (rank of the inside, worst rank of an operand, outside steps)"""
from peel import *
def rank(q,X):
    v=[G.safe(q,x,[]) for x in X]; r=I32([vid(a) if a is not None else -1 for a in v]); o=np.empty(64,np.int32); k=o[:L.onshelf(P(r),P(o),64)]; return int(min(k)) if len(k) else None
for w in sys.argv[1:]:
    W_,M,Z=open_world(w); B=Bench(W_)
    for z in Z:
        if len(z["calls"])!=1: continue
        B.root(z["n"]); out,below,h=true_path(z["flat"],M); g=[rank(o[2],B.X) for o in out if not isinstance(o,str)]; print(w,z["n"],"said" if B.said() else "","outside",len(out),"operands",g,"inside",rank(below,B.X),len(names(below)),below if len(names(below))<6 else "")
print("shelf",B.nshelf,[int(L.shelfcost(k)) for k in(47,500,3000,20000,B.nshelf-1)])
