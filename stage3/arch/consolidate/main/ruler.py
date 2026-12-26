"""Choosing the work measure for the main test from the 153 stored cycles only (no engine run).
Question: do fixed prices per kind of step reproduce CPU in worlds that were not used to set the prices?"""
import json,os,itertools,math
import numpy as np
D=os.path.dirname(os.path.abspath(__file__))+"/../dev/run"; N=["values","req look-ups","table entries","meetings","meet look-ups","checks","keeping"]
R={(a,w):json.load(open(f"{D}/{a}_w{w}.json")) for a in "KAL" for w in range(1,6)}; C=[(a,w,np.array(h["work"],float)/1e6,h["cpu"]) for (a,w),r in R.items() for h in r["hist"]]
def fit(rows,use):
    X=np.array([r[2] for r in rows]); y=np.array([r[3] for r in rows]); best=(1e99,)
    for k in range(1,len(use)+1):
        for s in itertools.combinations(use,k):
            c=np.linalg.lstsq(X[:,s],y,rcond=None)[0]
            if (c>=0).all():
                e=((X[:,s]@c-y)**2).sum()
                if e<best[0]-1e-9: best=(e,s,c)
    p=np.zeros(7); p[list(best[1])]=best[2]; return p
for name,use in(("three kinds",[0,3,5]),("six kinds",[0,1,2,3,4,5])):
    print(name,"prices, all worlds",dict(zip(N,fit(C,use).round(2))))
    for w in range(1,6):
        p=fit([r for r in C if r[1]!=w],use); q={a:sum(r[2]@p for r in C if r[0]==a and r[1]==w) for a in "KAL"}; t={a:sum(r[3] for r in C if r[0]==a and r[1]==w) for a in "KAL"}
        print("  prices from the other four -> world",w,"checks at",round(p[5],2),"| predicted/true CPU",{a:round(q[a]/t[a],2) for a in "KAL"},"| L/K predicted %.2f true %.2f"%(q["L"]/q["K"],t["L"]/t["K"]))
print("microseconds per check if values and meetings cost 0.10 and 0.79:",{w:{a:round((sum(r[3] for r in C if r[0]==a and r[1]==w)-sum(.1*r[2][0]+.79*r[2][3] for r in C if r[0]==a and r[1]==w))/sum(r[2][5] for r in C if r[0]==a and r[1]==w),1) for a in "KAL"} for w in(3,4)})
