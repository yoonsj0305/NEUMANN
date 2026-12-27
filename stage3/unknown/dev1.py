from cases import *; r=random.Random("dev1"); MS=machines("h"); print("development machines",len(MS))
for nm,m in MS[:3]:
    t=cpu(); cs=[case(r,m,4,8) for _ in range(32)]; t1=cpu(); n=load(cs); t2=cpu(); tr=[truth(i,c) for i,c in enumerate(cs)]; print(nm,"make",round(t1-t,2),"prepare",round(t2-t1,2),"candidates",sorted(n)[::6],"real one among them",sum(z>=0 for z in tr),"of 32",[say(c["p"]) for c in cs[:3]])
    L.flat_(); print("   belief at the start: real one's rank",sorted(int(L.rank_(i,j,ct.byref(ct.c_double()))) for i,j in enumerate(tr) if j>=0))
    for k in(0,1):
        t=cpu(); ll=L.joint_(k,12.,1); L.nodes if 0 else None; R=[]; 
        for i,j in enumerate(tr):
            if j>=0: q=ct.c_double(); R.append((int(L.rank_(i,j,ct.byref(q))),round(L.belief_(i,j),2)))
        print("   ",["net","window"][k],"loglik",round(ll,1),"cpu",round(cpu()-t,1),"rank and belief of the real one",sorted(R)[:32:2])
