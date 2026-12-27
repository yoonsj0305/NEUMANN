"""Before anything: is box-0 a different ability? For each unspoken middle law X and each problem that passes through it: what of X's table does one problem give, and all of them together, if the surroundings are given? And can the surroundings be written in the form there is? Knows the hidden programs; decides nothing in the search."""
import sys,os; B_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[B_+"/../bundle",B_+"/.."]
from plan import *; import collections
def around(p,k,hid,h=0):
    """p written with law k as one unknown word BOX, the rest flat; how many times it is called"""
    def go(p):
        if p=="x": return "x"
        if p[0]=="I": q=go(p[2]); return ("BOX",q) if p[1]==k else put(go(hid[p[1]]),q)
        return (p[0],)+tuple(go(c) for c in p[1:])
    return go(p)
if __name__=="__main__":
    tot=collections.Counter(); cov=[]; print("world law unknown-inside | callers once | outside steps, inside words | single places of 85 short lists: best one caller, all callers")
    for r in R:
        forget(); W_,M,Z=open_world(r["world"]); d,_,C_,hid=WO.build(r["world"]); po=[c for c in C_ if c[1]]; got={o["hidden"] for o in r["ops"] if o["hidden"]}; U={k for k in M if k not in got}; sol={int(n) for n in r["first"]}
        for i in [i for i,c in enumerate(C_) if not c[1]]:
            P1=[]; S=[]
            for n,c in enumerate(po):
                a=around(c[2],i,hid); k=names(a).count("BOX")
                if k!=1: tot["callers with it more than once"]+=k>1; continue
                out,below,_=true_path(a,{"BOX"}); known_=not any(q in M for q in names(a))
                if not known_: tot["callers with another hidden operation around it"]+=1; P1.append((len(out),len(names(below)),False,n in sol,0)); continue
                T,_=given_table(a,{"BOX"},evidence(W_,n)); T={u:next(iter(v)) for u,v in T.items() if len(v)==1}; P1.append((len(out),len(names(below)),known_,n in sol,sum(len(u)<=3 for u in T))); S.append(T)
            al={}; [al.setdefault(u,v) for T in S for u,v in T.items()]; hs=hides(hid[i],hid,U); best=max([q[4] for q in P1],default=0); every=sum(len(u)<=3 for u in al); good=[q for q in P1 if q[0]<=2 and q[1]<=2 and q[2]]; print(r["world"],i,"unknown inside" if hs else "known",[q[:4] for q in P1],"|",best,every,"| reachable callers",len(good)); tot["laws"]+=1; tot["unknown inside"]+=hs; tot["two callers within reach"]+=len(good)>=2; tot["two callers within reach, unknown inside"]+=len(good)>=2 and hs; tot["pooling adds ten places or more"]+=every>=best+10; tot["one caller already gives 60"]+=best>=60; tot["all callers give 60"]+=every>=60
    print(dict(tot))
