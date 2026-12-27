"""Explanation only: why the two measures move apart. Least squares with non-negative weights over all stored cycles (values, meetings, checks -> CPU)."""
import json,os,itertools
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); X=[];y=[];lab=[]
for a,w in itertools.product("KAL",range(1,6)):
    for h in json.load(open(f"{H}/run/{a}_w{w}.json"))["hist"]: X.append([h["work"][0],h["work"][3],h["work"][5]]); y.append(h["cpu"]); lab.append((a,w))
X=np.array(X)/1e6; y=np.array(y); best=None
for s in itertools.chain.from_iterable(itertools.combinations(range(3),k) for k in(1,2,3)):
    c=np.linalg.lstsq(X[:,s],y,rcond=None)[0]
    if (c>=0).all():
        e=((X[:,s]@c-y)**2).sum()
        if best is None or e<best[0]: best=(e,s,c)
e,s,c=best; n=["values","meetings","checks"]; print(len(y),"cycles; microseconds per step",{n[i]:round(float(v),2) for i,v in zip(s,c)},"R2 %.2f"%(1-e/((y-y.mean())**2).sum()))
p=X[:,s]*c
for a in "KAL":
    m=np.array([l[0]==a for l in lab]); print(a,"CPU",round(y[m].sum()),"fitted parts",{n[i]:int(round(v)) for i,v in zip(s,p[m].sum(0))},"| counted share of checks %.2f"%(X[m,2].sum()/X[m].sum()))
