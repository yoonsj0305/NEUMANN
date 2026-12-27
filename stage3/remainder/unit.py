"""Made-up questions on real inputs, only to see that the machinery runs: a rule with two branches, a step after a law, a beginning and an end."""
from ledger import *; T,J=tasks("../mid1/dev.txt"); r=__import__("random").Random("unit"); Xs=[x for X,_ in T.values() for x in X if len(x)>=2]
F={"branch: first>5 ? items over 3 : reversed":lambda x:tuple(a for a in x if a>3) if x[0]>5 else x[::-1],"branch: long ? sorted : each plus place":lambda x:tuple(sorted(x)) if len(x)>5 else tuple(a+i+1 for i,a in enumerate(x)),
   "reverse of running totals":lambda x:tuple(__import__("itertools").accumulate(x))[::-1],"totals of the sorted, first two dropped":lambda x:tuple(__import__("itertools").accumulate(sorted(x)))[2:],"branch: even first ? doubled : tail":lambda x:tuple(2*a for a in x) if x[0]%2==0 else x[1:]}
for n,f in F.items():
    X=r.sample(Xs,32); Y=[f(x) for x in X[:16]]; h=[f(x) for x in X[16:]]; b=table(X,Y,2.); 
    for name,go in(("complete",lambda l:complete(l,[],plain,2.)),("shared",lambda l:shared(l,[],plain,2.,[]))):
        t=cpu(); l=Ledger(X,Y,t+8); go(l); v=l.verdict(); print(n,"|",name,"| base",b[0] is not None,"|",None if not v or v["node"] is None else "right" if runs(v["node"],X[16:])==h else "WRONG",(v or {}).get("how"),(v or {}).get("law","")[:150],(v or {}).get("why",""),l.log,"cpu",round(cpu()-t,1),flush=True)
