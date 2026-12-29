"""Why can one thing not be had together with another? Small wholes are rebuilt as cheaply as possible, and one circumstance at a time is changed. What makes the conflict go away is its cause.
What is watched: how much is lost when one part fails, and how many parts the cheapest design has beyond those it needs to hold together. Circumstances are quantities every whole has."""
import sys,json,time; from invent import *
def circumstances(rng):
    """a small whole with its circumstances set at will"""
    return dict(price=float(rng.uniform(.3,1.7)),   # price of a part ~ length * (what it can carry) ^ price
        curve=float(rng.choice([1.,1.852,2.])),     # law of the parts
        states=int(rng.integers(1,4)),              # in how many different states it must serve
        swing=float(rng.uniform(0,.95)),            # how different those states are
        limit=float(rng.uniform(1.,4.)))            # how far it may give
def build(rng,c,J=8):
    P=rng.uniform(0,1,(J,2)); D=np.linalg.norm(P[:,None]-P[None],axis=2); near=np.argsort(D,1)[:,1:4]; ab=sorted({tuple(sorted((i,int(j)))) for i in range(J) for j in near[i]}); lab=np.arange(J)
    while True:
        for _ in range(J):
            for i,j in ab: lab[i]=lab[j]=min(lab[i],lab[j])
        if lab.max()==0: break
        ab.append(min(((i,j) for i in range(J) for j in range(J) if lab[i]<lab[j]),key=lambda t:D[t]))
    ab=np.array(ab); L=D[ab[:,0],ab[:,1]]; q0=rng.uniform(.2,1.,J); q0[0]=0; turn=rng.uniform(-1,1,(3,J)); Q=np.stack([q0*(1+c["swing"]*turn[l]*(l>0)) for l in range(c["states"])]); res=lambda z,e:np.where(z>0,L[e]/np.maximum(z,1e-300)**c["curve"],np.inf) # z: what a part carries at a given fall per length
    w=Whole(ab[:,0],ab[:,1],res(np.ones(len(ab)),np.arange(len(ab))),Q,{(0,0):0.},xy=P,curve=Curve(c["curve"]),length=L,kind="net",resist=res); u=np.abs(w.solve().u).max(); return Want(w,list(np.round(1.25**np.arange(-12,10),3)),lambda z,e:L[e]*np.maximum(z,0)**c["price"],np.eye(J-1)/(u*c["limit"]),-1.,1.,name="small net",zero=True)
def frail(D):
    """the part of what is asked that no longer arrives when one part fails, on average over the parts, foreseen with the law of changes"""
    w=D.w; on=np.flatnonzero(D.z>0); lost=[]
    for e in on:
        r=D.Rz[np.arange(w.E),D.z].copy(); r[e]=np.inf; lab=np.arange(w.J)
        for _ in range(w.J):
            i=np.isfinite(r); a,b=w.a[i],w.b[i]; m=np.minimum(lab[a],lab[b]); np.minimum.at(lab,a,m); np.minimum.at(lab,b,m)
        src=lab[[q//w.d for q in np.flatnonzero(w.fix.ravel())]]; q=np.abs(w.load[0,:,0]); lost.append(q[~np.isin(lab,src)].sum()/q.sum())
    return float(np.mean(lost)),int(len(on)-(w.J-1))
def one(seed,c,T,sec=2.5):
    rng=np.random.default_rng(seed); W=build(rng,c); D=begin(W)
    if D is None: return None
    b=rebuild(D,T,rng,sec,shake=60); f,l=frail(b); f0,l0=frail(D); return dict(c,price_left=b.price/D.price,frail=f,loops=l,might=l0,seed=seed)
if __name__=="__main__":
    n,seed=int(sys.argv[1]),int(sys.argv[2]); T=Taste.load(f"{H}/run/taste_frame_1.npz"); rng=np.random.default_rng(seed); R=[]; t=time.process_time()
    for i in range(n): # first at random
        r=one(1000*seed+i,circumstances(rng),T)
        if r: R.append(r)
    json.dump(R,open(f"{H}/run/why_{seed}.json","w")); K=["price","curve","states","swing","limit"]; share=np.array([r["loops"]/max(r["might"],1) for r in R]); print("wholes",len(R),"cpu",round(time.process_time()-t))
    # which circumstance, changed alone, makes loops worth keeping? the same wholes again, one thing turned
    base=[r for r in R if r["loops"]==0 and r["might"]>1][:16]; print("cheapest designs without any spare part:",len([r for r in R if r["loops"]==0]),"of",len(R)); O={}
    for k,v in (("price",1.6),("price",.4),("curve",1.),("curve",2.),("states",3),("swing",.95),("limit",4.),("limit",1.)):
        o=[]
        for r in base:
            c={q:r[q] for q in K}; c[k]=v; 
            if k=="swing": c["states"]=3
            x=one(r["seed"],c,T)
            if x: o.append((x["loops"]>0,x["frail"]-r["frail"]))
        O[f"{k}={v}"]=[float(np.mean([a for a,_ in o])),float(np.mean([b for _,b in o]))]; print(f"  {k} -> {v}: spare parts now kept in {np.mean([a for a,_ in o]):.0%} of {len(o)}; lost at a failure changes by {np.mean([b for _,b in o]):+.3f}",flush=True)
    json.dump(dict(rows=R,turned=O,cpu=time.process_time()-t),open(f"{H}/run/why_{seed}.json","w"))
