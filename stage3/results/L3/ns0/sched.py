"""development only: the closing schedule of each arm (bank 2 for b1 seconds, then bank 3), by the mean solved rate over the budget grid"""
import sys; from ns_score import *
P=truth("dev/dev_problems.txt"); ids=list(P); H=[i for i in ids if P[i]["hard"]]
for a in sys.argv[1:]:
    R2=load(f"dev/D_{a}_2.txt",P); R3=load(f"dev/D_{a}_3.txt",P); out=[]
    for b1 in (0,.005,.01,.02,.05,.1,.2,.5):
        def r(i):
            if b1==0: return R3[i]
            if R2[i][0]!=0 and R2[i][1]<=b1: return R2[i]
            return (0,b1+R3[i][1]) if b1==.5 else (R3[i][0],b1+R3[i][1])
        R={i:r(i) for i in ids}; s=[100*solved(R,H,b)/len(H) for b in GRID[1:]]; out.append((sum(s)/len(s),b1,[round(x,1) for x in s],sum(R[i][0]<0 for i in ids)))
    for o in sorted(out,reverse=True)[:3]: print(a,"b1=%g mean %.2f"%(o[1],o[0]),o[2],"wrong",o[3])
