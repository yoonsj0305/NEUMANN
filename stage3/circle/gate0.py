"""Gate 0. The surroundings of a hidden call are given (a ceiling, not an ability). Does the existing part make the operation?  python3 gate0.py <world> ..."""
from hole import *
def one(W_,M,z,ex):
    n=z["n"]; E=evidence(W_,n); out,below,h=true_path(z["flat"],M); wrap=lambda m:rebuild_(out,below,m); S,lost=given_table(z["flat"],M,E); T=[(u,next(iter(s))) for u,s in S.items() if len(s)==1]; assert all(M[h](u) in s for u,s in S.items()),(z["flat"])
    r=dict(problem=n,op=h,around=len(names(z["flat"]))-1,asked=len(E),inputs=len(S),single=len(T),lost=lost,cells=round(cells(M[h],[u for u,_ in T]),2),poor=0)
    ok,c=form(T,wrap,E,ex); r.update(said=c,hold=len(ok))
    if not ok: big,cb=form(T,wrap,E,Exact(1500000)); r.update(more_time=len(big)); r["result"]="none"
    elif not one_answer(ok,wrap): r["result"]="undecided"
    else:
        G.UNARY["T0"]=ok[0]; p=wrap(("T0","x")); right=all(G.safe(p,x,[])==y for x,y in z["final"]); G.UNARY.pop("T0")
        with WO.On(M): Y=[G.run(z["flat"],x,[]) for x in LG]
        G.UNARY["T0"]=ok[0]; right&=all(G.run(p,x,[])==y for x,y in zip(LG,Y)); G.UNARY.pop("T0"); r["result"]="right" if right else "wrong"; r["the operation itself"]=same_far(ok[0],M[h])
    return r
if __name__=="__main__":
    R=[]
    for w in sys.argv[1:]:
        W_,M,Z=open_world(w); ex=Exact()
        for z in Z:
            if len(z["calls"])==1: t=time.process_time(); r=one(W_,M,z,ex); r.update(world=w,cpu=round(time.process_time()-t,2)); R.append(r); print(json.dumps(r),flush=True)
    import collections; print("problems",len(R),dict(collections.Counter(r["result"] for r in R)),"CPU",round(time.process_time()))
    json.dump(R,open(f"{H0}/run/gate0_{sys.argv[1]}.json","w"))
