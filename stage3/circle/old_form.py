"""How many of the same problems could the old form of a state (single steps, 48 operands) have written down at all?"""
from peel import *; import collections; N=collections.Counter()
for w in sys.argv[1:]:
    W_,M,Z=open_world(w); B=Bench(W_)
    for z in Z:
        if len(z["calls"])==1: r=B.root(z["n"]); N["already said" if B.said() else "written down" if (t:=true_states(B,r,z["flat"],M))[0] else t[1]]+=1
print(dict(N))
