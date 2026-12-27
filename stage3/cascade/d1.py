"""development: how many problems can be worked on, cost of writing them again, where the true surrounding stands"""
from base import *; import collections
pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]
for w in W[:3]:
    M=[m for _,m in w]; r=random.Random("d1 "+w[0][0]); L.clear_()
    cs=[case(r,M,nd,3) for nd in [[0]]*20+[[0,1]]*20+[[0,1,2]]*10]
    for c in cs: L.add_(3,flat(c["x"],c["y"]))
    print([n for n,_ in w])
    for alt,ti in((1,0),(16,0),(16,1),(64,1)):
        L.set_(3,alt,ti,12.); 
        for give in(None,0):
            while L.nform_(): L.forget_(0)
            if give is not None: L.give_(ct.byref(M[0].c))
            L.costs_(0); t=cpu(); n=L.express_(); t=cpu()-t; nc=[L.ncand_(i) for i in range(50)]; T=[]
            tgt=0 if give is None else 1
            for i,c in enumerate(cs):
                if tgt not in c["need"] or (give is None and len(c["need"])>1): continue
                def inner(p,x):
                    if p=="x": return None
                    if p[0]==tgt: u=run(p[1],x,M); return u,M[tgt](u)
                    return next((z for z in(inner(q,x) for q in p[1:]) if z),None)
                z=[inner(c["p"],x) for x in c["x"]]; T.append(L.tell_(i,flat([u for u,_ in z],[v for _,v in z]))>=0 if not L.done_(i) else False)
            print("  alt",alt,"tail/init",ti,"given",give,"| open",n,"cands",sorted(nc)[25],max(nc),"| true surrounding present",sum(T),"of",len(T),"| sec per problem %.3f"%(t/50))
