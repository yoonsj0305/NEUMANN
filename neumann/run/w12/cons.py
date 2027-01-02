import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import others,numpy as np; from collections import Counter
C=Counter(); S=Counter()
for p in others.load("sealed10")[:150]:
    D=np.array(p["DU"]); d=p["d"]
    if d<2: C["d1"]+=1; continue
    z=np.linalg.norm(D,axis=0); q=D[:,z>1e-12]/z[z>1e-12]; s=np.linalg.svd(q,compute_uv=False); r=int((s>1e-6*s[0]).sum()); C[(d,r)]+=1
print(C); print(sum(v for k,v in C.items() if k!="d1" and k[1]<k[0]),"of",sum(C.values()))
