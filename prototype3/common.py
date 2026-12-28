"""Which forms say more than the phenomenon they were found in? Every form found in any table is put to the test on every table (training rows only). python3 common.py <seconds of the runs> <seed>
-> run/common_<seed>.json, and the fewest forms that together say all tables about as well as the best that is known for each"""
import sys,json,glob; from conditions import *; from knowledge import *; import data; from compare import hide
def bench(sec,seed,method="p3",per=6):
    F={}; T=list(data.T); D={}
    for nm in T:
        f=f"{H}/run/cmp_{method}_{nm.replace(' ','-')}_{sec}_{seed}.json"
        if not os.path.exists(f): continue
        r=json.load(open(f))["random"]
        for e,v in [(r["e"],0)]+[z for z in r["top"][:per]]: F.setdefault(shape(e),dict(e=bare(e),from_=[],on=[]))["from_"].append(nm) if nm not in F.get(shape(e),dict(from_=[]))["from_"] else None
        d=data.T[nm](); a=~hide(d["y"],d["c"],d["G"],seed); X,y,c=d["X"][a],d["y"][a],d["c"][a]
        if len(y)>600: i=np.sort(np.random.default_rng(0).choice(len(y),600,replace=False)); X,y,c=X[i],y[i],c[i]
        sx,sy=frame(X,y); D[nm]=(X/sx,y/sy,c,d["G"])
    return F,D
if __name__=="__main__":
    sec,seed=int(sys.argv[1]),int(sys.argv[2]); F,D=bench(sec,seed); K=list(F); N=list(D); E_=np.full((len(K),len(N)),np.nan); best={}
    for j,nm in enumerate(N):
        Z,T,c,G=D[nm]; rng=np.random.default_rng(seed); J=Judge(Z,T,c,G,rng); per=np.bincount(c,minlength=G).min(); a=~J.F[0]; R=[]
        for i,k in enumerate(K):
            if F[k]["e"].count("?")>max(1,per-3): continue
            v,g=place(F[k]["e"],Z[a],T[a],c[a],G,rng,4,25)
            if v<1e29: R.append((v,i,g))
        R.sort(key=lambda z:z[0])
        for v,i,g in R[:45]: E_[i,j]=J(g).mean()/J.cap
        b=np.nanmin(E_[:,j]); print(f"{nm:22s} best {b:.4f}  forms within 1.25 of it: {(E_[:,j]<=1.25*b+1e-9).sum()} of {len(K)}, of which found elsewhere: {sum(E_[i,j]<=1.25*b+1e-9 and nm not in F[k]['from_'] for i,k in enumerate(K))}",flush=True)
    ok=E_<=1.25*np.nanmin(E_,0)+1e-9
    for i,k in enumerate(K): F[k]["on"]=[N[j] for j in range(len(N)) if ok[i,j]]
    left=set(range(len(N))); S=[]
    while left:
        i=max(range(len(K)),key=lambda i:(sum(ok[i,j] for j in left),-plain(F[K[i]]["e"]))); g=[j for j in left if ok[i,j]]; S.append((K[i],[N[j] for j in g])); left-=set(g)
    print(f"\n{len(K)} forms found; {len(S)} of them say all {len(N)} tables:")
    for k,g in S: print(f"  {say(F[k]['e'],['x'])[:90]:92s} {', '.join(g)}")
    json.dump(dict(forms=list(F.values()),tables=N,errors=np.where(np.isfinite(E_),E_,-1).tolist(),cover=S),open(f"{H}/run/common_{seed}.json","w"))
