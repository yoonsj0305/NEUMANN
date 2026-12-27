"""development: where does the true surrounding stand before anything is learned?"""
from go import *
pool=machines("h"); random.Random("dev").shuffle(pool); W=[pool[i:i+4] for i in range(0,28,4)]; tot=[]
for wi in range(7):
    w=W[wi]; M=[m for _,m in w]; cs=strict(M,"dev "+w[0][0]); 
    for tgt in range(4):
        L.clear_(); L.grow_(1); L.set_(3,16,0,12.); [L.give_(ct.byref(m.c)) for m in M[:tgt]]; T=[c for c in cs if max(c["need"])==tgt]; [L.add_(3,flat(c["x"],c["y"])) for c in T]; dm=(ct.c_int*2)(); L.costs_(0); n=L.again_(0,0.,dm); L.flat_(); rk=[]
        for i,c in enumerate(T):
            if L.done_(i): continue
            def inner(p,x):
                if p=="x": return None
                if p[0]==tgt: u=run(p[1],x,M); return u,M[tgt](u)
                return next((z for z in(inner(q,x) for q in p[1:]) if z),None)
            z=[inner(c["p"],x) for x in c["x"]]; j=L.tell_(i,flat([u for u,_ in z],[v for _,v in z]))
            if j>=0: t=D(); rk.append(L.rank_(i,j,ct.byref(t)))
        tot+=rk; print(wi,"op",tgt,"present",len(rk),"of 48 | rank < 1,10,100,200,400:",[sum(a<k for a in rk) for k in(1,10,100,200,400)],flush=True)
print(len(tot),[round(sum(a<k for a in tot)/len(tot),2) for k in(1,3,10,30,100,200,400,800)])
