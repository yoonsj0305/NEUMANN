"""Every learner names ten middles a world, at most two from one problem, only from problems the base did not solve.  python3 choose5.py <worlds> <models folder> <out.json>"""
import sys; DW,M,OUT=sys.argv[1:4]; import json,pickle,glob as gl
sys.argv=["train.py",DW,"0","N","0","-","1"]; import train as T; from net import *
R={}; Z={}
for f in sorted(gl.glob(M+"/*.pkl")):
    m=pickle.load(open(f,"rb")); T.kind=m["kind"]; T.mu,T.sd=m["mu"],m["sd"]; nm=f"{m['kind']}{m['seed']}"; R[nm]={}
    for w in range(1,6):
        d=load(f"{DW}/w{w}.npz"); s=T.scores(m["P"],d,np.random.default_rng(7),4)[:,0]; ok=d["free"][d["own"].astype(int)]; R[nm][w]=dict(pick=ten(s,d["own"],None,ok),score=[round(float(x),4) for x in s])
        if m["kind"]!="L": n=len(d["own"]); z=np.asarray(read(m["P"],d["pf"].astype(np.float32),d["row"].astype(np.int32),d["ent"].astype(np.int32),np.ones(len(d["row"]),np.float32),d["glob"],n)); p=d["pairs"].astype(int); R[nm][w]["near"]=[round(float(x),4) for x in (z[p[:,0]]*z[p[:,1]]).sum(1)]
R["rule"]={}
for w in range(1,6): d=load(f"{DW}/w{w}.npz"); g=d["glob"]; s=g[:,6]*1e4+g[:,7]; R["rule"][w]=dict(pick=ten(s,d["own"],None,d["free"][d["own"].astype(int)]),score=[float(x) for x in s])
json.dump(R,open(OUT,"w"))
