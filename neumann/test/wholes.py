"""Wholes seen only from outside, one after another, with one common store: python3 test/wholes.py <out.json> water1,water2,gas1,... [store folder] [-anew: with nothing known each time]
Judged on states never seen, each with one part taken out in the true system (EPANET, pandapipes, OpenSees): the same worlds and trials as prototype 5"""
import sys,os,json,glob,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
from doubt import *; from cases import *; P5=T_+"/../../prototype5/run"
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
        if S is not None and not isinstance(s.coord,Same) or hasattr(s.coord,"a") or hasattr(s.coord,"f"): # back from the coordinate to what an instrument shows
            g=np.linspace(.5,17,4000); z=s.coord(g,tc[:nc]); u=np.interp(u,z,g) if S is not None else u
        out.append(u)
    w.load,s.held,s.extra,s.loose,s.res,s.coord=keep; return np.array(out)
def unseen(c,kind,seed,n=30):
    """-> (root mean square, median) miss at all places of the unseen states; the same if nothing were foreseen"""
    s=c.s; o=c.law; T=trials(c,kind,np.random.default_rng(seed+500),n); use=~np.isin(np.arange(s.w.J*s.w.d),np.flatnonzero(s.w.fix.ravel())); e=lambda U:np.nan_to_num(np.sqrt(np.nanmean((U-T["Y"].reshape(n,-1))[:,use]**2,1)),nan=1e3); q=lambda U:[float(np.sqrt(np.mean(e(U)**2))),float(np.median(e(U)))]; return q(after(c,o[1],o[2],o[3],T,(s.extra,s.loose,s.res,s.coord)))+q(T["Y0"].reshape(n,-1))
if __name__=="__main__":
    from neumann import Neumann; n=Neumann(sys.argv[3] if len(sys.argv)>3 and sys.argv[3][0]!="-" else ""); O=[]
    for w in sys.argv[2].split(","):
        if "-anew" in sys.argv: n=Neumann("")
        kind=w.rstrip("0123456789"); sd=int(w[len(kind):]); c=dict(water=water,gas=gas,frame=frame)[kind](sd); a=n.whole(c,w,sd,log=(print if "-v" in sys.argv else lambda *a:None)); o=dict(what=w,how=c.how,settled=a.law,miss=a.miss,cpu=a.cpu,text=a.text,told=[[str(z) for z in t] for t in c.told],asked=[int(j) for j in getattr(c,'asked_more',[])],unseen=unseen(c,kind,sd))
        for f in("whole","recall"):
            z=json.load(open(g[0])) if (g:=glob.glob(f"{P5}/{f}_{kind}_{sd}.json")) else {}; u=z.get("unseen"); o["p5 "+f]=dict(cpu=z.get("cpu"),settled=z.get("settled"),unseen=u.get("NEUMANN") if isinstance(u,dict) else u); o["textbook"]=u["textbook law, every part calibrated"] if isinstance(u,dict) and "textbook law, every part calibrated" in u else o.get("textbook")
        O.append(o); json.dump(O,open(sys.argv[1],"w"),default=float); print(w,c.how,"settled" if a.law else "NOT settled",f"miss {a.miss:.2f} cpu {a.cpu:.1f} (P5 anew {o['p5 whole']['cpu'] or 0:.1f}, recalled {o['p5 recall']['cpu'] or 0:.1f}) unseen {o['unseen'][1]:.5f} (P5 anew {(o['p5 whole']['unseen'] or [0,0])[1]:.5f}; textbook law calibrated {(o['textbook'] or [0,0])[1]:.5f}; nothing {o['unseen'][3]:.4f}) {a.text[:100]}",flush=True)
    n.save()
