"""More self-made worlds, but seen as the loop sees them: 128 answers, contradicted middles gone, only pairs that still agree.  python3 selfviews.py <folder> <first> <last>"""
from loop import *; from selfworld import make,forms
D,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); os.makedirs(D,exist_ok=True); X=Learner(G.UNARY,G.BINARY,None,0,1,[],None).X; Z=[val(i) for i in range(W)]; bank=[]; laws=n=0
for k in range(a-6,b):
    r=random.Random(f"questions:{k}"); ask=X[:W]+[X[i] for i in r.sample(range(W,len(X)),128-W)]; law,callers,ans=make(f"more{k}",ask); ix={x:i for i,x in enumerate(ask)}; F=[forms(p,law,Z) for p in law]
    if k>=a and len(ans)<18:
        w=World(lambda i,x:ans[i][ix[x]],[dict(train=[],test=[],valid=[])]*len(ans),{},[],[],k); v=View(w,False); T=v.T; mark=lambda f:np.any([((T==I32([vid(u) for u in q]))|(T<0)).all(1) for q in f],0); y=np.zeros(len(T),np.int8)
        for h,m in enumerate(callers):
            if len(m)>=2: q=mark(F[h])&np.isin(v.own,m); y[q&(y==0)]=h+1
        if y.any() and bank: y[np.any([mark(f) for f in bank],0)]=0
        d=v.d; np.savez(f"{D}/train{k}.npz",pf=d["pf"].astype(np.float16),place=d["place"],row=d["row"].astype(np.uint16),ent=d["ent"].astype(np.uint16 if len(d["pf"])<65000 else np.int32),glob=d["glob"],own=d["own"].astype(np.uint8),pairs=d["pairs"].astype(np.uint16),y=y); n+=1; laws+=len(set(y.tolist())-{0}); p=d["pairs"]; print(k,v.about,"laws",len(law),"marked",sorted(set(y.tolist())-{0}),"pairs of one law",int(((y[p[:,0]]>0)&(y[p[:,0]]==y[p[:,1]])).sum()) if len(p) else 0,flush=True) if k%20==0 else None
    bank+=F; del bank[:-16]; n%40==0 and (L.reset(),L.clearlaws(),rewind(21845))
print("worlds",n,"laws marked",laws,"CPU",round(time.process_time()))
