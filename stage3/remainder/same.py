"""Is the copy the same engine? 24 of the already used 200, 5 s, against the stored laws of mid1 (arm X). And every law must run the same after being stored."""
import json,glob,random; from parts import *; T,J=tasks("../mid1/d0.txt"); S={}
for f in glob.glob("../mid1/run1/X.*.jsonl"):
    for l in open(f):
        r=json.loads(l)
        if r["arm"]=="X": S[r["id"]]=r
q=random.Random("same").sample(sorted(T),24); eq=bad=0; c0=cpu()
for n in q:
    X,Y=T[n]; r,st,b=table(X,Y,5.); s=S[n]; mine="right" if r is not None and runs(r,X[16:])==J[n] else "wrong" if r is not None else "silent"; his={1:"right",0:"wrong"}.get(s["v"],"silent")
    if r is not None: bad+=runs(r,X[:16])!=list(Y)
    law=say(r) if r is not None else ""; ok=mine==his and (law==s.get("law","") or his=="silent"); eq+=ok
    if not ok: print(n,mine,his,"|",law[:90],"|",str(s.get("law"))[:90])
print("same",eq,"of",len(q),"| stored law disagrees with what is shown",bad,"| cpu",round(cpu()-c0),"stored cpu",round(sum(S[n]["cpu"] for n in q)))
