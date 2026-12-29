"""The same rows looked at a second time, only the search takes another path: does what was called certain stay?   [NEW=1] python3 again.py <lane> <of>"""
import sys,os,json,time,numpy as np,data; from compare import hide; from principle import *; H=os.path.dirname(os.path.abspath(__file__))
lane,of=int(sys.argv[1]),int(sys.argv[2]); S=data.NEW if os.environ.get("NEW") else data.T
for i,(s,nm) in enumerate((s,nm) for s in(1,2) for nm in S):
    f=f"{H}/run/again/{nm.replace(' ','-')}_{s}.json"
    if i%of!=lane or os.path.exists(f): continue
    d=S[nm](); y,c,G=d["y"],d["c"],d["G"]; a=~hide(y,c,G,s); t=time.process_time(); l=understand(dict(d,X=d["X"][a],y=y[a],c=c[a]),60,seed=s+100,log=lambda s:None,known=None,explain=False)
    json.dump(dict(table=nm,seed=s,held=l.held,open=l.open,text=l.text,evidence=l.evidence,cpu=time.process_time()-t),open(f,"w"),default=float); print(nm,s,{k:v for k,v in l.held.items()},flush=True)
