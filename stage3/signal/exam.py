"""The exam. `gather h`: what a home gives to others (the unlabelled experience, first 60%). `learn h`: everything that is learned and said about home h, from total signals only; written down before the judge opens anything. `judge`: opens the circuits and scores."""
import sys,time,pickle,os,json; from kin import *; from rules import *; from prob import fhmm,fahead
import see
OUT=os.environ.get("OUT",H+"/out"); os.makedirs(OUT,exist_ok=True); clock=time.process_time
RAW=dict(DEV=["r1","r3"],TEST=["r2","r4","r5","r6","u1","u2","u5"])
def home(h,one=False):
    dt,t0,Y=mains(h); Y=Y.sum(0)[None] if one and len(Y)>1 else Y; ev=Events(Y,dt); end=int(np.searchsorted(ev.lt,.6*ev.live)); return ev,t0,end,int(ev.t[end])
def every(ev): return 20 if ev.dt==2 else 60
def gather(h):
    for one in((False,True) if h[0]=="r" else(True,)):
        ev,_,_,s0=home(h,one); a=times(ev,0,s0,every(ev)); W,_=words(ev,[],[],a); np.savez(f"{OUT}/pool_{h}_{int(one)}.npz",x=past(ev,a),w=W,y=change(ev,a))
def pool(hs,one): z=[np.load(f"{OUT}/pool_{h}_{int(one)}.npz") for h in hs]; return [np.concatenate([q[k] for q in z]) for k in "xwy"]
def quant(a): return np.quantile(a,Q,axis=2).transpose(1,2,0)
def learn(h,others):
    one=h[0]!="r"; ev,t0,end,s0=home(h); n=ev.Y.shape[1]; res=dict(home=h,t0=t0,s0=s0,cost={},fore={},mach={},ties=[],days=ev.live*ev.dt/86400); C=res["cost"]; Z0=np.zeros((ev.n,1),np.float32)
    def took(k,T): C[k]=round(C.get(k,0)+clock()-T,2)
    def keep(k,M,X): res["mach"][k]=[(m,np.packbits(x[1])) for m,x in zip(M,X)]
    # --- machines
    T=clock(); M=discover(ev,end=end)[0]; took("S",T); T=clock(); X=run(ev,Z0,M); keep("S",M,X); used=(sum((x[0]>0).astype(int) for x in X)>0).astype(np.uint8) if M else np.zeros(ev.n,np.uint8); XM=[(x[0],mend(ev,m,x[0],used,n)[0]) for m,x in zip(M,X)]; keep("S mended",M,XM); took("S run",T)
    T=clock(); Zh=see.hand(ev); Mh=discover(ev,Zh,see.RHO,end=end)[0]; keep("H",Mh,run(ev,Zh,Mh)); took("H",T)
    for kind in("L","N"):
        T=clock(); Mv=M
        try:
            v=see.View(kind)
            for _ in range(2): v.teach([(v.x(ev),)+lessons_until(ev,Mv,end)]); Zv=v(ev); Mv=discover(ev,Zv,see.RHO,end=end)[0]
            keep(kind,Mv,run(ev,Zv,Mv))
        except Exception as e: res["mach"][kind]=res["mach"]["S"]; res.setdefault("fail",{})[kind]=repr(e)
        took(kind+" view",T)
    T=clock(); Mf,Xf,d=fhmm(ev,s0,7); keep("FHMM",Mf,Xf); took("FHMM",T)
    # --- relations between machines, and the same search with one machine's days moved
    T=clock(); sh={}
    for s in(0,1,2,3): sh[s]=[(i,j,g,v,r,tie(ev,X[i],X[j],s0,n,s,mod)[0]) for i,j,g,v,r,mod in ties(ev,X,s0,s)]
    res["ties"]=sh; took("ties",T)
    # --- what comes next
    b=times(ev,s0,n,every(ev)*3); yb=change(ev,b); Pb=past(ev,b); WN,_=words(ev,[],[],b); res["y"]=yb; res["b"]=b; sets=dict(two=[z for z in RAW["DEV"] if z!=h],all=[z for z in others if z!=h]); brought={}
    for p,hs in sets.items():
        x,w,y=pool(hs,one); T=clock(); lin=learner(x,y,Pb[:2],"L",steps=4500,give=True)[1]; took(f"L from {p}",T); T=clock(); net=learner(x,y,Pb[:2],"N",steps=4500,give=True)[1]; took(f"N from {p}",T); brought[p]=(x,w,y,lin,net)
    F=res["fore"]; T=clock(); F["F",None,"own"]=quant(fahead(ev,d,b)); took("F ahead",T)
    for days in(2,None):
        e0=0 if days is None else int(np.searchsorted(ev.lt,ev.lt[end-1]-days*86400/ev.dt)); a=times(ev,int(ev.t[e0]) if e0 else 0,s0,every(ev)); ya=change(ev,a); Pa=past(ev,a); dd="full" if days is None else "2 days"
        F["same",days,"own"]=np.repeat(np.quantile(ya,Q,axis=0).T[None],len(b),0); T=clock(); Md=M if days is None else discover(ev,end=end,start=e0)[0]; Xd=X if days is None else run(ev,Z0,Md)
        for m in Md: m.end=s0; m.begin=int(ev.t[e0]) if e0 else 0
        F["E",days,"own"]=E=quant(ahead(ev,Md,Xd,b)); took(f"E {dd}",T); T=clock(); Wa,_=words(ev,Md,Xd,a); Wb,nm=words(ev,Md,Xd,b); k=int(.85*len(a)); R=Rules(Wa[:k],squash(ya[:k]),ya[:k],least=100).choose(Wa[k:],ya[k:]); F["R",days,"own"]=R(Wb); res.setdefault("rules",{})[dd]=(R.keep,R.show(nm)); took(f"R {dd}",T)
        for kind in("L","N"): T=clock(); F[kind,days,"own"]=learner(Pa,ya,Pb,kind); took(f"{kind} {dd}",T)
        WR,_=words(ev,[],[],a)
        for p,(x,w,y,lin,net) in brought.items():
            T=clock(); F["L",days,p]=learner(Pa,ya,Pb,"L",start=lin,rate=1e-3); took(f"L {dd} from {p}",T); T=clock(); F["N",days,p]=learner(Pa,ya,Pb,"N",start=net,rate=1e-3); took(f"N {dd} from {p}",T); T=clock(); YR=np.r_[y,ya]; RB=Rules(np.r_[w,WR],squash(YR),YR,least=100); RB.keep=min(RB.keep,30); F["R",days,p]=RB(WN); took(f"R {dd} from {p}",T)
            Rp,Np=F["R",days,p],F["N",days,p]; F["E+R",days,p]=(E+Rp)/2; F["E+N",days,p]=(E+Np)/2; F["E+R+N",days,p]=(E+Rp+Np)/3; F["E+R+L",days,p]=(E+Rp+F["L",days,p])/3; F["E+R+R",days,p]=(E+Rp+F["R",days,"own"])/3        # the last two: a third voice that is not a network
    # --- fewer days, with and without the kinds of machines met in the development homes
    lib=Library()
    for o in RAW["DEV"]:
        if o!=h: e2,_,en2,_=home(o); lib.add(discover(e2,end=en2)[0],e2.dt,o)
    res["days_curve"]={}
    for q in(1,2,4,8):
        for nm,l in(("alone",None),("with kinds",lib)): e0=int(np.searchsorted(ev.lt,max(ev.lt[end-1]-q*86400/ev.dt,0))); T=clock(); Mq=discover(ev,end=end,start=e0,lib=l)[0]; c=clock()-T; res["days_curve"][q,nm]=(round(c,3),[(m,np.packbits(x[1])) for m,x in zip(Mq,run(ev,Z0,Mq))])
    pickle.dump(res,open(f"{OUT}/said_{h}.pkl","wb")); print(h,"said",C,flush=True)
def lessons_until(ev,M,end):
    y,n=see.lessons(ev,M); return y,n                                                               # machines only carry labels up to `end`
def judge(hs):
    from score import real,total
    J={}
    for h in hs:
        ev,t0,end,s0=home(h); r=pickle.load(open(f"{OUT}/said_{h}.pkl","rb")); n=ev.Y.shape[1]; un=lambda L_:([m for m,_ in L_],[(None,np.unpackbits(x)[:n].astype(bool)) for _,x in L_]); j=dict(mach={},fore={},curve={},cost=r["cost"],days=round(r["days"],1),rules=r["rules"],fail=r.get("fail"))
        for k,L_ in r["mach"].items(): M,X=un(L_); q=real(h,ev,t0,X,M,s0,n); j["mach"][k]=dict(total=total(q),each=[(np.round(m.da).astype(int).tolist(),z[1],z[0],z[2],z[3]) for m,z in zip(M,q)],laws=[[round(float(v),2) for v in Library.vec(float(m.da.sum()),m.fit,ev.dt)] if hasattr(m,"fit") else None for m in M])
        nmS=[z[1] for z in j["mach"]["S"]["each"]]; f=[z[2] for z in j["mach"]["S"]["each"]]; j["ties"]={s:[(i,k,nmS[i],f[i],nmS[k],f[k],g,v,q,round(u,1)) for i,k,g,v,q,u in z] for s,z in r["ties"].items()}
        for k,L_ in r["days_curve"].items(): M,X=un(L_[1]); j["curve"][f"{k[0]} {k[1]}"]=(L_[0],len(M))+total(real(h,ev,t0,X,M,s0,n))
        day=(r["b"]*ev.dt//86400).astype(int)
        for k,q in r["fore"].items(): e=pin(q,r["y"]); j["fore"]["|".join(map(str,k))]=dict(mean=round(float(e.mean()),3),by=[round(float(v),2) for v in e.mean(0)],day=[round(float(e[day==z].mean()),2) for z in np.unique(day)])
        J[h]=j
    json.dump(J,open(f"{OUT}/judged.json","w"),default=lambda o:o.item() if hasattr(o,"item") else str(o),indent=0); return J
if __name__=="__main__":
    c=sys.argv[1]
    if c=="gather": [gather(h) for h in sys.argv[2:]]
    elif c=="learn": [learn(h,(sys.argv[3].split(","))) for h in sys.argv[2].split(",")]
    elif c=="judge": judge(sys.argv[2:])
