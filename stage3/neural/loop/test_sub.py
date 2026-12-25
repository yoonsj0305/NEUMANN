"""The exact part against the base's own code: operations, facts, soundness of every peeled step, and whole programs."""
from space import *; import random,time; from peel import pairf; from selfworld import prog,ev
r=random.Random(1); t=lambda a,b:tuple(r.randrange(4) for _ in range(r.randint(a,b))); n=0
for _ in range(3000):
    a,b=t(0,24),t(0,24)
    for o in UN: y=G.UNARY[o](a); assert val(run_ids((o,"x"),[vid(a)])[0])==y
for _ in range(4000):
    p=prog(r,r.randint(1,7)); x=t(0,12); y=ev(p,x,[]); z=run_ids(p,[vid(x)])[0]; assert (y is None and z==-1) or val(z)==y,(p,x,y,z)
D=[val(i) for i in range(W)]
for _ in range(20000):
    u,v=r.randrange(W),t(0,20) if r.random()<.5 else ev(prog(r,2),D[r.randrange(W)],[]); v=v or (); f=np.empty(60,np.float32); L.factsmany(P(np.array([u],np.uint8)),P(I32([vid(v)])),1,P(f)); g=np.array(pairf(D[u],v),np.float32); assert np.allclose(f,g),(D[u],v,np.nonzero(~np.isclose(f,g)))
def st(s): u=[];n,q,_=None,None,None
sizes=[]; ok=bad=0
L.shelf(200000,8); print("shelf",L.shelfcost(L.shelf(200000,8)-1),"nvals",L.nvals())
for _ in range(1500):
    p=prog(r,r.randint(1,4)); st=[r.randrange(NS) for _ in range(r.randint(0,3))]; f=through(st,p); row=run_ids(f,range(W)); row[[u for u in range(W) if r.random()<.3]]=-1; L.reset(); s=L.root(P(I32(wide(row))),0); dead=False
    if len(set(row[row>=0].tolist()))<2 or (row>=0).sum()<8: continue
    for k in st:
        s=L.peel(s,k,8)
        if s<0: dead=True; assert s==-2,("a true step was called impossible",f,k); break
    if dead: bad+=1; continue
    m=run_ids(p,range(W)); u8=np.empty(9000,np.uint8); v=np.empty(9000,np.int32); w=np.empty(9000,np.float32); n=L.entries(s,64,P(u8),P(v),P(w),85); have={}
    for a,b in zip(u8[:n].tolist(),v[:n].tolist()): have.setdefault(a,set()).add(b)
    assert all(m[a]<0 or m[a] in b for a,b in have.items()),(f,st,p); ok+=1
print("peeled soundly",ok,"too little left",bad)
# end to end: hide a program behind an outside, look it up, rebuild the whole, compare on long lists
hit=n=0; t0=time.process_time()
for _ in range(300):
    L.reset(); X=Ctx(); path=[r.choice(UN) if r.random()<.7 else (r.choice(BI),r.randint(0,1),r.choice(SIMPLE)) for _ in range(r.randint(0,2))]; below=prog(r,r.randint(0,1)); p=prog(r,r.randint(1,3)); st=[r.randrange(NS) for _ in range(1)]; mid=through(st,p)
    row=run_ids(mid,range(W)); k=X.add(0,tuple(path),below); f=X.whole(k,mid); xs=[t(1,6) for _ in range(8)]+[t(8,14) for _ in range(30)]; ys=[ev(f,x,[]) for x in xs]
    if None in ys or len(set(ys))<8 or (row>=0).sum()<60 or len(set(row.tolist()))<8: continue
    L.problem(0,P(I32([vid(x) for x in xs])),P(I32([vid(y) for y in ys])),len(xs)); s=L.root(P(I32(wide(row))),0); ch=np.empty(NS,np.int32); fd=np.empty(300,np.int32); op=np.ones(64,np.uint8); n+=1; q=L.expand(s,8,P(I32([k])),1,P(op),P(ch),P(fd),100)
    for c,cx,rw in fd[:3*q].reshape(-1,3): g=X.whole(cx,through(steps_of(c),shelf_prog(rw))); assert all(G.safe(g,x,[])==y for x,y in zip(xs,ys)),(f,g)
    hit+=q>0
print("hidden and found back",hit,"of",n,"| CPU per expansion ms",round(1000*(time.process_time()-t0)/n,2)); t0=time.process_time(); m=L.shelf(200000,8); print("shelf rebuilt",m,round(time.process_time()-t0,2),"s")
