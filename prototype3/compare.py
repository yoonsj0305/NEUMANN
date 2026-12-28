"""Measured tables where one phenomenon was seen under several conditions. python3 compare.py <method> <seconds> <lane> <of>
   p3: this prototype   p2: prototype 2 (the condition is just another column)   operon: C++ genetic programming   net: the network with codes   book: what a person who knows the field would write"""
import sys,os,json,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); M=sys.argv[1] if __name__=="__main__" else ""
sys.path.insert(0,H+"/../prototype2" if M in("p2","operon") else H)
import data,textbook
if M not in("p2","operon"):
    from conditions import *; from knowledge import *
else:
    from core import nmse
    sys.path.append(H)
def hide(y,c,G,seed): # a quarter of each condition's rows, and once the last fifth of each
    r=np.random.default_rng(seed); h=np.zeros(len(y),bool)
    for g in range(G): i=np.flatnonzero(c==g); h[r.choice(i,max(1,int(round(.25*len(i)))),replace=False)]=True
    return h
def edge(X,c,G):
    h=np.zeros(len(X),bool)
    for g in range(G): i=np.flatnonzero(c==g); h[i[np.argsort(X[i,0])[-max(1,int(round(.2*len(i)))):]]]=True
    return h
def book(nm,X,y,c,G,a,h,seed):
    from conditions import settle,isn
    f=textbook.F.get(nm)
    if not f: return None,""
    sx=np.sqrt((X**2).mean(0))+1e-300; sy=float(np.sqrt((y**2).mean())); r=np.random.default_rng(seed); best=None
    for k in [0]+[.6]*15:
        g=" ".join(("?" if q[0]=="?" else "")+f"{(float(q.strip('?') or 1))*np.exp(k*r.normal()):.5g}" if isn(q) or q=="?" else q for q in f.split()); z=settle(X[a]/sx,y[a]/sy,c[a],G,g,200)
        if best is None or z[3]<best[3]: best=z
    from shared import value,say
    return nmse(value(X[h]/sx,c[h],G,best[0])*sy,y[h]),say(best[0],["x"],sx)
def KS(nm,seed):
    """systems found in the other records"""
    import system as SY,glob; o=[]
    for f in glob.glob(f"{H}/run/cmp_p3s_*_{seed}.json"):
        r=json.load(open(f))
        if r["table"]!=nm: o+=[SY.regroup(r["random"]["s"])]+r["random"]["alts"][:2]
    return o
TIME=["theophylline","indomethacin","cefamandole","tetracycline","orange trees","pine trees","soybean leaves"]
def KN(nm,seed):
    """what is known when table nm is met: only what the other tables taught (made by common.py)"""
    A=json.load(open(f"{H}/run/common_{seed}.json")); K=Knowledge()
    for f in A["forms"]:
        fr=[t for t in f["from_"] if t!=nm]; on=[t for t in f["on"] if t!=nm]
        if fr:
            for t in on or fr: K.add(f["e"],t,t in fr)
    return K
if __name__=="__main__":
    sec,lane,of=float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); seeds=[int(z) for z in (sys.argv[5] if len(sys.argv)>5 else "1,2").split(",")]; T=sys.argv[6].split(",") if len(sys.argv)>6 else TIME if M in("p3s","p3sk") else list(data.T)
    for i,(nm,seed) in enumerate([(n,s) for n in T for s in seeds]):
        F=f"{H}/run/cmp_{M}_{nm.replace(' ','-')}_{int(sec)}_{seed}.json"
        if i%of!=lane or os.path.exists(F): continue
        d=data.T[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; o={}
        for part,h in (("random",hide(y,c,G,seed)),("edge",edge(X,c,G))):
            a=~h; t=time.process_time()
            if M=="operon":
                from operon import run; Z=np.concatenate([X,c[:,None]],1); P,tx,cp=run(Z[a],y[a],sec,seed); o[part]=dict(test=nmse(P(Z[h]),y[h]),text=tx,cpu=cp)
            elif M=="p2":
                from neumann import solve as s2; Z=np.concatenate([X,c[:,None]],1); l=s2(Z[a],y[a],d["x"]+["condition"],sec=sec,seed=seed,log=lambda s:None); o[part]=dict(test=nmse(l["predict"](Z[h]),y[h]),full=nmse(l["full"](Z[h]),y[h]),text=l["text"],cpu=l["cpu"])
            elif M=="book": e,tx=book(nm,X,y,c,G,a,h,seed); o[part]=dict(test=e,text=tx,cpu=time.process_time()-t)
            elif M in("p3s","p3sk"): # the same table as a record over time: holders and links, seen or not
                import system as SY; L_=("const","lin","diff","sat","prod"); u_=d["U"]; dose=None
                if d["desc"] and "Dose" in d["desc"]: dose=(u_[:,d["desc"].index("Dose")]/u_[:,d["desc"].index("Dose")].mean())
                do=lambda k:None if dose is None else dose[k]
                g_=np.unique(c[a],return_inverse=True); assert len(g_[0])==G
                l=SY.discover(c[a],c[a],X[a,0],y[a],dose=do(c[a]),sec=sec,seed=seed,act=True,laws=L_,log=lambda s:None,seeds=KS(nm,seed) if M=="p3sk" else ())
                run_=lambda s:SY.predict(l,c,c,X[:,0],dose=do(c),s=s)[h]; P=run_(None); Q=[P]
                for s_ in l.alt:
                    try: Q.append(run_(s_))
                    except Exception: pass
                o[part]=dict(test=nmse(P,y[h]),mix=nmse(np.nanmedian(np.array(Q),0),y[h]),text=l.text,shape=l.shape,s=l.s,cpu=l.cpu,hidden=l.hidden,beyond=l.beyond,holds=l.holds,alt=len(l.alt),alts=[SY.regroup(z) for z in l.alt],k=len(SY.varying(l.s)))
            elif M=="net":
                from codes import Codes,seen; sx=np.sqrt((X**2).mean(0)); N=Codes(seen(X[a]/sx),y[a],c[a],G,seed=seed,steps=2500,raw=X[a]/sx); o[part]=dict(test=nmse(N(X[h]/sx,c[h]),y[h]),text=f"{N.k} codes",cpu=time.process_time()-t)
            else:
                l=discover(dict(d,X=X[a],y=y[a],c=c[a]),sec,seed=seed,log=lambda s:None,known=KN(nm,seed) if M=="p3k" else None); P,B=predict(l,X[h],c[h],True); net_=None
                if l.net is not None:
                    net_=nmse(l.net(X[h]/l.sx,c[h])*l.sy,y[h])
                o[part]=dict(test=nmse(P,y[h]),mix=nmse(mixed(l,X[h],c[h]),y[h]),e=bare(l.e),top=[(bare(q[1]),q[2]) for q in l.top],tried=l.tried,searched=l.searched,known=l.known,text=l.text,cpu=l.cpu,k=l.k,codes=l.codes,holds=l.holds,floor=l.floor,hidden=l.hidden,beyond=l.beyond,alt=len(l.alt),inband=float(np.mean(np.abs(P-y[h])<2*B)),net=net_,explained=None if not l.explained else dict(text=l.explained["text"],fit=l.explained["fit"],err=l.explained["err"]))
        json.dump(dict(table=nm,method=M,seed=seed,sec=sec,**{k:v for p,z in o.items() for k,v in [(p,z)]}),open(F,"w")); print(f"{M:7s} {nm:22s} seed {seed} random {o['random']['test']!r:.8} edge {o['edge']['test']!r:.8} cpu {o['random']['cpu']:.0f}  {str(o['random']['text'])[:120]}",flush=True)
