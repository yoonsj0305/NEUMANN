import sys,os; sys.path.insert(0,os.getcwd())
from engine import *; from cell import used; from symb import Former as FS; import collections
for w in (1,3):
    W_=used(w); give([]); g=Grow(W_,1e9,FS(),None,None,carry=None); g.together(); K=[(len({z[0] for z in Z}),sorted({z[0] for z in Z})) for Z in g.pool.values()]; print(w,"keys",len(g.pool),"entries",sum(len(Z) for Z in g.pool.values()),"met",collections.Counter(tuple(k[1]) for k in K if k[0]>1).most_common(12),g.stat["shared"],"per problem",collections.Counter(z[0] for Z in g.pool.values() for z in Z).most_common(17))
