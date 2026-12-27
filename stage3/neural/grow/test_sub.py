"""The exact part against running things forwards."""
from space import *; import random,time
r=random.Random(3); t=lambda a,b:tuple(r.randrange(4) for _ in range(r.randint(a,b)))
def prog(n): return "x" if n==0 else (lambda k:(r.choice(BI),prog(k),prog(n-1-k)))(r.randint(0,n-1)) if r.random()<.35 else (r.choice(UN),prog(n-1))
for _ in range(20000):
    a,b=t(0,9),t(0,9); o=r.randrange(2); y=vid(G.BINARY[BI[o]](a,b)); assert val(L.restof(o,0,y,vid(b)))==a and val(L.restof(o,1,y,vid(a)))==b,(a,b,o)
    c=t(0,9); w=L.restof(o,0,y,vid(c)); assert w<0 or G.BINARY[BI[o]](val(w),c)==val(y); w=L.restof(o,1,y,vid(c)); assert w<0 or G.BINARY[BI[o]](c,val(w))==val(y)
m=L.shelf(100000,8); operands(); ok=lost=hit=n=0; t0=time.process_time()
for _ in range(1500):
    p=prog(r.randint(1,3)); st=[]
    while len(st)<r.randint(0,3):
        s=r.randrange(NSX); o=s if s<NU else s-NU if s<2*NU else 0
        if o<13: st.append(s)
    f=through(st,p); row=run_ids(f,PL_); row[[u for u in range(WW) if r.random()<.2]]=-1; L.reset()
    if (row>=0).sum()<30 or len(set(row.tolist()))<4: continue
    s=L.root(P(I32(row)),0); dead=False
    for k in st:
        s=L.peel(s,k,8); assert s!=-1,("a true step was called impossible",f,k)
        if s<0: dead=True; break
    if dead: lost+=1; continue
    m_=run_ids(p,PL_); o=np.empty(WW,np.int32); L.single(s,P(o)); assert all(a<0 or b<0 or a==b for a,b in zip(o.tolist(),m_.tolist())),(f,st,p); ok+=1
    X=Ctx(); k=X.add(0,(),"x"); xs=[t(1,6) for _ in range(8)]+[t(8,14) for _ in range(20)]; ys=[G.safe(f,x,[]) for x in xs]
    if None in ys or not st or G.size(p)>2: continue
    L.problem(0,P(I32([vid(x) for x in xs])),P(I32([vid(y) for y in ys])),28); q=L.root(P(I32(run_ids(through(st[1:],p),PL_)) if False else I32(run_ids(f,PL_))),0); ch=np.empty(NSX,np.int32); fd=np.empty(900,np.int32); op=np.ones(64,np.uint8)
    if len(st)==1: n+=1; z=L.expand(q,8,P(I32([k])),1,P(op),P(ch),P(fd),300); hit+=z>0; [None for c,cx,rw in fd[:3*z].reshape(-1,3) if all(G.safe(through(steps_of(c),shelf_prog(rw)),x,[])==y for x,y in zip(xs,ys)) or 1/0]
print("sound",ok,"too little left",lost,"| one step, found back",hit,"of",n,"| CPU",round(time.process_time()-t0,1),"operands",OPND[:6])
