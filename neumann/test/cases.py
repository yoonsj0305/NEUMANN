"""Real systems seen from outside: the map, the loads, and noisy potentials at some places in some ordinary states"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+"/.."]; from inside import *; import worlds
class Case: pass
OPEN={}
def world(name,make=None): # one process per system, kept open
    if name not in OPEN: OPEN[name]=(make or worlds.World)(name)
    return OPEN[name]
def near(P,have,k=3,reach=1.6): # pairs of close joints that are not joined on the map: parts that might be there
    P=np.asarray(P,float); D=np.linalg.norm(P[:,None]-P[None],axis=2); h={tuple(sorted(t)) for t in have}; typ=np.median([D[t] for t in h]); o=set()
    for i in range(len(P)):
        for j in np.argsort(D[i])[1:k+4]:
            t=tuple(sorted((i,int(j))))
            if t not in h and D[t]<reach*typ and D[t]>1e-9: o.add(t)
    return sorted(o)
def gas(seed,K=14,m=20,noise=.02,**fault):
    rng=np.random.default_rng(seed); c=Case(); c.world=w=world("gas"); W=w.what; J=len(W["load"]); base=np.array(W["load"]); L=[];Y=[];Hd=[]; F={k:v for k,v in fault.items() if k!="factor"}
    while len(L)<K:
        q=base*rng.uniform(.4,2.)*rng.uniform(.5,1.5,J); p=rng.uniform(13,16); a=q*fault.get("factor",1.); r=w.ask(load={str(j):float(a[j]/base[j]) if base[j] else 1. for j in range(J)},p=p,**F)
        if r["ok"]: L.append(q); Y.append(r["p"]); Hd.append(np.where(np.isin(np.arange(J),W["held"]),p,16.))
    a,b=np.array(W["parts"]).T; Y=np.array(Y); at=np.sort(rng.choice([j for j in range(J) if j not in W["held"]],m,replace=False)); P=np.array(W["xy"]); E0=len(a); nw=near(P,zip(a.tolist(),b.tolist())); a=np.r_[a,[t[0] for t in nw]].astype(int); b=np.r_[b,[t[1] for t in nw]].astype(int); at0=np.c_[np.array(W["diameter"]),np.array(W["length"])]; X=np.r_[at0,[[np.median(at0[:,0]),np.linalg.norm(P[i]-P[j])] for i,j in nw]]; wh=Whole(a,b,np.r_[np.ones(E0),np.full(len(nw),np.inf)],np.array(L),{(j,0):16. for j in W["held"]},xy=P); N=Y+noise*rng.normal(size=Y.shape); c.s=Seen(wh,X,np.array(Hd),at,N[:,at],noise,["D","L"],coord=Rise(.9*Y.min(),16.)); c.s.maybe=set(np.flatnonzero(~np.isfinite(c.s.res)).tolist()); c.all=N; c.Y=Y; c.off=[("all loads",np.array(L))]; return c
def frame(seed,K=14,m=14,noise=2e-5,big=2.2e4,**fault):
    rng=np.random.default_rng(seed); c=Case(); c.world=w=world("frame"); W=w.what; P=np.array(W["xy"]); T=np.array(W["parts"]); nw=near(P,T.tolist(),k=3,reach=1.8); nw=[t for t in nw if not(t[0]<3 and t[1]<3)]; E0=len(T); T=np.r_[T,np.array(nw,int).reshape(-1,2)]; D=P[T[:,0]]-P[T[:,1]]; Le=np.linalg.norm(D,axis=1); Ar=np.r_[np.array(W["area"]),np.full(len(nw),np.median(W["area"]))]; L=[];Y=[]
    for k in range(K):
        q=np.zeros((15,2))
        for j in rng.choice(np.arange(3,15),4,replace=False): q[j]+=rng.normal(size=2)*big*rng.uniform(.3,1.3)
        a=q*fault.get("factor",1.); r=w.ask(load={str(j):a[j].tolist() for j in range(15) if np.any(q[j])},**{k_:v for k_,v in fault.items() if k_!="factor"}); L.append(-q); Y.append(r["u"])
    wh=Whole(T[:,0],T[:,1],np.r_[np.ones(E0),np.full(len(nw),np.inf)],np.array(L),{(j,x):0. for j in W["held"] for x in(0,1)},n=D/Le[:,None],d=2); at=np.sort(rng.choice(wh.free,m,replace=False)); Y=np.array(Y).reshape(K,-1); N=Y+noise*rng.normal(size=Y.shape); c.s=Seen(wh,np.c_[Ar,Le],np.zeros((15,2)),at,N[:,at],noise,["A","L"]); c.s.maybe=set(np.flatnonzero(~np.isfinite(c.s.res)).tolist()); c.all=N; c.Y=Y; c.off=[("all loads",np.array(L).reshape(K,-1))]; return c
def water(seed,K=16,m=30,noise=.05,name="Net3",coord=False,fault=None):
    """a real town network in EPANET; what the pumps deliver is metered at the station, as usual"""
    import importlib.util; sp=importlib.util.spec_from_file_location("world4",H+"/../prototype4/world.py"); M=importlib.util.module_from_spec(sp); sp.loader.exec_module(M); rng=np.random.default_rng(seed); c=Case(); c.world=w=world("water "+name,M.World); W=w.what; c.fault=fault or {}; F=c.fault
    no=W["nodes"]; ix={n:i for i,n in enumerate(no)}; pipes=[l for l in W["links"] if l["kind"]=="pipe"]; c.pumps=[l for l in W["links"] if l["kind"]!="pipe"]; base=np.array([W["demand"].get(n,0.) for n in no]); Q=[]; L=[];Y=[];Hd=[]; tanks=list(W["tanks"]); held=[n for n in no if n in W["fixed"]]; used={n for l in pipes for n in(l["a"],l["b"])}
    while len(L)<K:
        q=np.where(base>0,rng.uniform(.5,1.5,len(no))*rng.uniform(.5,1.4),1.); q=np.where(base!=0,q,1.); t={n:float(rng.uniform(lo,hi)) for n in tanks for lo,hi in [np.array(W["tanks"][n])*[1.2,.9]+[.5,0]] if hi>lo}; g=q*F.get("factor",1.); g=g*np.array([F.get("leak",{}).get(n,1.) for n in no]); r=w.ask(demand={n:float(g[i]) for i,n in enumerate(no) if base[i]!=0},tank=t,opened=[l["name"] for l in c.pumps if rng.random()<.6],**{k:v for k,v in F.items() if k in("closed","diameter","rough","new")})
        if not r["ok"]: continue
        d=base*q; Q.append(d.copy())
        for l in c.pumps: d[ix[l["a"]]]+=r["flow"][l["name"]]; d[ix[l["b"]]]-=r["flow"][l["name"]]
        L.append(d); Y.append([r["head"][n] for n in no]); Hd.append([r["head"][n] if n in held else 0. for n in no])
    a=np.array([ix[l["a"]] for l in pipes]); b=np.array([ix[l["b"]] for l in pipes]); Y=np.array(Y); c.pipes=pipes; c.nodes=no; P=np.array([W["xy"][n] for n in no]); E0=len(a); sc=np.median([l["length"]/max(np.linalg.norm(P[i]-P[j]),1e-9) for l,i,j in zip(pipes,a,b)]); nw=[t for t in near(P,zip(a.tolist(),b.tolist()),k=2,reach=1.5) if no[t[0]] in used and no[t[1]] in used]; a=np.r_[a,[t[0] for t in nw]].astype(int); b=np.r_[b,[t[1] for t in nw]].astype(int); wh=Whole(a,b,np.r_[np.ones(E0),np.full(len(nw),np.inf)],np.array(L),{(ix[n],0):0. for n in held}|{(i,0):0. for i,n in enumerate(no) if n not in used},xy=np.array([W["xy"][n] for n in no])); at=np.sort(rng.choice([i for i,n in enumerate(no) if n not in held and n in used],m,replace=False)); N=Y+noise*rng.normal(size=Y.shape)
    X=np.array([[l["diameter"],l["length"],l["rough"]] for l in pipes]); X=np.r_[X,[[np.median(X[:,0]),sc*np.linalg.norm(P[i]-P[j]),np.median(X[:,2])] for i,j in nw]].reshape(-1,3); c.s=Seen(wh,X,np.array(Hd),at,N[:,at],noise,["D","L","C"],coord=Rise(Y[:,at].min()-1,max(Y[:,at].max(),np.max(Hd))+1) if coord else None); c.s.maybe=set(np.flatnonzero(~np.isfinite(c.s.res)).tolist()); c.all=N; c.Y=Y; c.base=base; c.asked=np.array(Q)[:,:]; c.off=[('all consumption',c.asked)]; return c
