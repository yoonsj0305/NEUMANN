"""Controlled test, not independent discovery. Generate parents, then their intersections."""
from growth_010 import *
def run(seed):
    g=np.random.default_rng(seed)
    n=Neumann('',0)
    for i in range(5):
        R=[]
        for _ in range(4):
            X=g.uniform(-1,1,(256,3))
            x,y,z=X.T
            Y=x+[.10*y+.09*z,.10*y+.09*z*z,.10*y,.09*y*y,0][i]
            R.append((X,Y))
        A=n.infer_blocks(R,flow=False,frm='step'+str(i),keep=True,net=False)
        n.consolidate()
        r=A['y0'].raw
        print(json.dumps(dict(seed=seed,step=i,**r)))
for seed in range(5): run(seed)
