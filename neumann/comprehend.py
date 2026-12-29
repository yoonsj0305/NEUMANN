"""python3 comprehend.py water|gas|frame seeds : the law of the parts and the mistakes of the map, from the whole alone; then changes never seen are foreseen and compared with two strong ways that get the same map, the same conservation and the same solver"""
import sys; from doubt import *; from cases import *
class Known(Same): # the coordinate given from the textbook
    def __init__(s,f): s.f=f
    def __call__(s,p,t): return s.f(p)
BOOK={"water":(lambda x,t:t[0]+1.852*x[...,0]-4.871*x[...,1]+x[...,2]-1.852*x[...,3],None),"gas":(lambda x,t:t[0]+2*x[...,0]-5.2*x[...,1]+x[...,2],Known(lambda p:(p+1.01325)**2/30)),"frame":(lambda x,t:t[0]+x[...,0]-x[...,1]+x[...,2],None)}
def ridge(c,seed,kind):
    """the usual calibration, given more than NEUMANN: the textbook form of the law (exponents and all) and, for gas, the right coordinate; one free number for every part, held near none by a penalty chosen on hidden states, and one for the loads"""
    s=c.s; f0,co=BOOK[kind]; f=Form(f0,[0.],"textbook"); s.extra,s.loose,s.res=[P for _,P in c.off],[np.array([e]) for e in np.flatnonzero(np.isfinite(s.res0))],s.res0.copy(); s.coord=co or Same(); L=len(s.y); rng=np.random.default_rng(seed); hc=np.sort(rng.choice(L,max(2,L//5),replace=False)); tr=np.setdiff1d(np.arange(L),hc); best=None
    for sd in(.1,.3,1.,3.):
        for t0 in(-3.,0.,3.):
            s.pl=1/sd**2; r=s.fit(f,np.array([t0+np.log(np.ptp(s.y)/6+1e-12)]),s.begin(),40,tr)
            if r is None: continue
            g=s.miss(f,r[0],r[1],hc,np.arange(len(s.at)))
            if best is None or g<best[0]: best=(g,sd,r)
            break
    g,sd,r=best; s.pl=1/sd**2; r=s.fit(f,r[0],r[1],40) or r; s.pl=1e-3; return f,r[0],r[1],(s.extra,s.loose,s.res,s.coord)
def trials(c,kind,rng,n):
    """states never seen, each with one part taken out in the true system"""
    s=c.s; w=s.w; law=c.law; S=s.whole(law[1],law[2],law[3],np.array([0])); m=Mind(S,np.eye(len(w.free))); kR=(m.k[0]*np.einsum("ee->e",m.C[0])); ok=[e for e in np.flatnonzero(np.isfinite(s.res0)) if np.isfinite(s.res[e]) and kR[e]<.999 and np.abs(S.f[0,e])>.02*np.abs(S.f[0]).max()]; W=c.world.what; o=dict(load=[],held=[],asked=[],shut=[],Y=[],Y0=[])
    while len(o["Y"])<n:
        e=int(rng.choice(ok))
        if kind=="gas":
            J=len(W["load"]); base=np.array(W["load"]); q=base*rng.uniform(.4,1.6)*rng.uniform(.5,1.5,J); p=rng.uniform(13,16); ask=lambda **k:c.world.ask(load={str(j):float(q[j]/base[j]) if base[j] else 1. for j in range(J)},p=p,**k); a,b=ask(),ask(closed=[e])
            if not(a["ok"] and b["ok"]) or not np.all(np.isfinite(b["p"])) or min(b["p"])<3: continue
            load,held,y0,y,asked=q,np.where(np.isin(np.arange(J),W["held"]),p,16.),a["p"],b["p"],q
        elif kind=="frame":
            q=np.zeros((15,2)); [q.__setitem__(j,q[j]+rng.normal(size=2)*2.2e4*rng.uniform(.3,1.3)) for j in rng.choice(np.arange(3,15),4,replace=False)]; ask=lambda **k:c.world.ask(load={str(j):q[j].tolist() for j in range(15) if np.any(q[j])},**k); a,b=ask(),ask(gone=[e])
            if not(a["ok"] and b["ok"]) or np.abs(b["u"]).max()>.2: continue
            load,held,y0,y,asked=-q,np.zeros(30),np.ravel(a["u"]),np.ravel(b["u"]),-q.ravel()
        else:
            no=c.nodes; base=c.base; ix={x:i for i,x in enumerate(no)}; q=np.where(base>0,rng.uniform(.5,1.5,len(no))*rng.uniform(.5,1.4),1.); t={x:float(rng.uniform(*(np.array(W["tanks"][x])*[1.2,.9]+[.5,0]))) for x in W["tanks"]}; op=[l["name"] for l in c.pumps if rng.random()<.6]; ask=lambda **k:c.world.ask(demand={x:float(q[i]) for i,x in enumerate(no) if base[i]!=0},tank=t,opened=op,**k); a,b=ask(),ask(closed=[c.pipes[e]["name"]])
            if not(a["ok"] and b["ok"]): continue
            y0,y=[[r["head"][x] for x in no] for r in(a,b)]; d=base*q; asked=d.copy()
            for l in c.pumps: d[ix[l["a"]]]+=b["flow"][l["name"]]; d[ix[l["b"]]]-=b["flow"][l["name"]]
            if np.abs(np.array(y)-np.array(y0)).max()>200: continue
            load=d; held=np.where(s.w.fix.ravel(),y,0.)
        for k,v in zip(("load","held","asked","shut","Y","Y0"),(load,held,asked,e,y,y0)): o[k].append(v)
    return {k:np.array(v) for k,v in o.items()}
def after(c,f,th,tc,T,state): # every place in the states never seen, as this understanding has it
    s=c.s; w=s.w; keep=(w.load,s.held,s.extra,s.loose,s.res,s.coord); s.extra,s.loose,s.res,s.coord=state; off=c.off[0][1]; w.load,s.held=T["load"],T["held"].reshape(len(T["Y"]),-1); s.extra=[T["asked"] if P is off else np.repeat(P[:1].reshape(1,-1),len(T["Y"]),0) for P in s.extra]; out=[]; nc=s.coord.n
    for k in range(len(T["Y"])):
        r=s.res.copy(); r[T["shut"][k]]=np.inf; S=s.whole(f,th,tc,np.array([k]),res=r); u=np.full(w.J*w.d,np.nan) if S is None else S.u[0].copy()
        if S is not None and not isinstance(s.coord,Same) or isinstance(s.coord,Known) or hasattr(s.coord,"a") or hasattr(s.coord,"f"): # back from the coordinate to what an instrument shows
            g=np.linspace(.5,17,4000); z=s.coord(g,tc[:nc]); u=np.interp(u,z,g) if S is not None else u
        out.append(u)
    w.load,s.held,s.extra,s.loose,s.res,s.coord=keep; return np.array(out)
if __name__=="__main__":
    kind=sys.argv[1]; mk={"water":water,"gas":gas,"frame":frame}[kind]
    for seed in map(int,sys.argv[2].split(",")):
        c=mk(seed); o=comprehend(c,seed,log=lambda t:None); s=c.s; R=dict(kind=kind,seed=seed,miss=o[0],form=o[1].text,law=o[2].tolist(),names=["f"]+s.names,whole=o[3].tolist(),told=[[str(q) for q in t] for t in c.told],zero=getattr(s,"zero_at",None),cpu=c.cpu,coord=type(s.coord).__name__,settled=bool(o[0]<1.3)); json.dump(R,open(f"{H}/run/whole_{kind}_{seed}.json","w"),default=float)
        T=trials(c,kind,np.random.default_rng(seed+500),30); use=~np.isin(np.arange(s.w.J*s.w.d),np.flatnonzero(s.w.fix.ravel())); e=lambda U:np.sqrt(np.nanmean((U-T["Y"].reshape(len(U),-1))[:,use]**2,1)); q=lambda U:[float(np.sqrt(np.mean(np.nan_to_num(e(U),nan=1e3)**2))),float(np.median(np.nan_to_num(e(U),nan=1e3)))]; state=(s.extra,s.loose,s.res,s.coord); R["unseen"]=dict(NEUMANN=q(after(c,o[1],o[2],o[3],T,state)),nothing=q(T["Y0"].reshape(30,-1))); law,th,tc,g0=c.net; R['asked_more']=c.asked_more; k4=(s.extra,s.loose,s.res,s.coord); s.extra,s.loose,s.res,s.coord=c.netstate; z=s.fit(law,th,tc,20) if c.asked_more else None; th,tc=(z[0],z[1]) if z else (th,tc); s.extra,s.loose,s.res,s.coord=k4
        R["unseen"]["network in the same solver"]=q(after(c,law,th,tc,T,c.netstate)); t=time.process_time(); f,th,tc,st=ridge(c,seed,kind); R["unseen"]["textbook law, every part calibrated"]=q(after(c,f,th,tc,T,st)); R["cpu_ridge"]=time.process_time()-t; z=np.array(tc[-len(st[1]):]); i=np.argsort(-np.abs(z))[:3]; R["ridge_names"]=[[int(st[1][k][0]),float(z[k])] for k in i]; json.dump(R,open(f"{H}/run/whole_{kind}_{seed}.json","w"),default=float); print("   unseen, one part taken out (rms, median):",{k:np.round(v,4).tolist() for k,v in R["unseen"].items()},"ridge blames",R["ridge_names"],"cpu",round(R["cpu_ridge"]))
        print(kind,seed,"missed",round(o[0],2),"law",o[1].text,dict(zip(R["names"],np.round(o[2][1:1+len(R["names"])],3))),"" if len(o[2])<=1+len(R["names"]) else "and "+str(np.round(o[2][2+len(R["names"]):],2)),"| whole",np.round(o[3],3),"| told",[(t[0],t[-2] if len(t)>2 else round(t[1],3)) for t in c.told],"| cpu",round(c.cpu),flush=True)
