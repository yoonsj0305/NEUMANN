"""From readings of instruments to a network that can be asked "what if".  python3 netlearn.py <seconds> <seed>   -> run/pipes_<seed>.json (what was learned), run/whatif_<seed>.json (whole-network answers to changes never seen, against EPANET)
Instruments: flow meters on 40% of the pipes (2% noise), pressure at the nodes (5 cm noise), 24 states of ordinary operation. No pipe was ever closed while watching."""
import sys,json,os,time; from principle import *; from network import *; from world import World
H_=os.path.dirname(os.path.abspath(__file__))
def states(w,K,seed):
    r=np.random.default_rng(seed); W=w.what; o=[]
    for k in range(K): g=r.uniform(.4,1.8); o.append(dict(demand={j:float(g*np.exp(.3*r.normal())) for j in W["demand"]},tank={t:float(r.uniform(.2,.9)*(b-a)+a) for t,(a,b) in W["tanks"].items()},opened=["10"] if "10" in [l["name"] for l in W["links"] if l["kind"]=="pump"] and r.random()<.5 else []))
    return o
def observe(w,S,seed,metered=.4,nq=.02,nh=.05):
    """rows of links: link number, flow, drop, what is written on the link"""
    r=np.random.default_rng(seed+1000); W=w.what; L=W["links"]; pi=[i for i,l in enumerate(L) if l["kind"]=="pipe" and l["length"]>5]; m=sorted(r.choice(pi,int(metered*len(pi)),replace=False)); pu=[i for i,l in enumerate(L) if l["kind"]=="pump"]; A=[];B=[]; seen=[]
    for s in S:
        o=w.ask(**s)
        if not o["ok"]: continue
        H={n:v+nh*r.normal() for n,v in o["head"].items()}; F={L[i]["name"]:o["flow"][L[i]["name"]]*(1+nq*r.normal()) for i in m+pu}; seen.append((H,F))
        for i in m+pu:
            l=L[i]; q=o["flow"][l["name"]]
            if l["kind"]=="pump" and q<1e-6: continue
            (A if l["kind"]=="pipe" else B).append((i,abs(q)*(1+nq*r.normal())+1e-4*abs(r.normal()),(H[l["a"]]-H[l["b"]])*np.sign(q),l.get("length",0),l.get("diameter",0),l.get("rough",0)))
    return np.array(A),np.array(B),seen
def table_of(O,desc=True):
    ids=np.unique(O[:,0]); c=np.searchsorted(ids,O[:,0]); i=np.lexsort((O[:,1],c)); O=O[i]; c=c[i]; U=np.array([O[c==g,3:6][0] for g in range(len(ids))]); return dict(X=O[:,1:2],y=O[:,2],c=c,G=len(ids),x=["flow"],yn="drop",U=U if desc else None,desc=["length","diameter","rough"])
def law_of(ex,sx,sy): # an explained law -> drop(flow, written on the link)
    e,su=ex["e"],np.asarray(ex["su"]); return lambda q,u:value(np.c_[q/sx,np.tile(np.asarray(u)/su,(len(q),1))],np.zeros(len(q),int),1,e)*sy
def learn(w,sec,seed,log=print):
    A,B,seen=observe(w,states(w,24,seed),seed); d=table_of(A); log(f"pipes: {len(A)} readings of {d['G']} links"); l=understand(d,sec,seed=seed,log=log); tell(l,log); E=sorted(l.explains,key=lambda z:-z[1]); E=[z for z in E if z[1]>.01*E[0][1]][:6]; o=dict(sx=float(l.sx[0]),sy=l.sy,law=l.text,held=l.held,explained=[dict(e=x["e"],su=np.asarray(x["su"]).tolist(),text=x["text"],w=float(w_)) for x,w_ in E],cpu=l.cpu)
    for x in o["explained"]: log(f"  {x['w']:.2f} drop = {l.sy:.4g} * {x['text'][:200]}")
    o["pumps"]={}
    for i in np.unique(B[:,0]) if len(B) else []:
        b=B[B[:,0]==i]; nm=w.what["links"][int(i)]["name"]
        if len(b)<6: continue
        z=np.argsort(b[:,1]); y=-b[z,2]; g=understand(dict(X=b[z,1:2],y=y,c=np.zeros(len(b),int),G=1,x=["flow"],yn="gain"),min(20,sec/2),seed=seed,log=lambda s:None); log(f"pump {nm}: gain = {g.sy:.4g} * {g.text[:120]}"); o["pumps"][nm]=dict(e=g.e,sx=float(g.sx[0]),sy=g.sy,lo=float(b[:,1].min()),hi=float(b[:,1].max()))
    return o
class Whole:
    """the network as NEUMANN knows it: what is drawn on the map, and the laws it found"""
    def __init__(s,W,known,which=0,law=None):
        s.W=W; s.ix={n:i for i,n in enumerate(W["nodes"])}; s.P=[l for l in W["links"] if l["kind"]!="pump"]; s.pumps=[l for l in W["links"] if l["kind"]=="pump"]; s.known=known; s.f=law or law_of(known["explained"][which],known["sx"],known["sy"]); s.law=LinkLaw(s.f); s.U=[(l["length"],l["diameter"],l["rough"]) for l in s.P]; s.T=s.law.table(s.U); s.T=s.T+(np.array(known["own"])[:,None] if known.get("own") else 0); s.net=Net(len(s.ix),[s.ix[l["a"]] for l in s.P],[s.ix[l["b"]] for l in s.P],s.T)
    def gain(s,nm,q): k=s.known["pumps"][nm]; q=np.clip(q,.7*k["lo"],1.3*k["hi"]); return float(value(np.array([[q/k["sx"]]]),np.zeros(1,int),1,k["e"])[0]*k["sy"])
    def ask(s,demand={},tank={},closed=(),opened=(),off=()):
        W=s.W; draw=np.zeros(len(s.ix)); 
        for n,d in W["demand"].items(): draw[s.ix[n]]=d*demand.get(n,demand.get("*",1.))*s.known.get("drawn",1.)
        fx={s.ix[n]:h+(tank[n]-0 if False else 0) for n,h in W["fixed"].items()}
        for t,v in tank.items(): fx[s.ix[t]]=W["elevation"][t]+v
        on=[(l["open"] and l["name"] not in closed) or l["name"] in opened for l in s.P]; run_=[l for l in s.pumps if (l["open"] or l["name"] in opened) and l["name"] not in closed]; q={l["name"]:(s.known["pumps"].get(l["name"],{}).get("hi",.1)+s.known["pumps"].get(l["name"],{}).get("lo",.1))/2 for l in run_}
        def one(q):
            d=draw.copy()
            for l in run_: d[s.ix[l["a"]]]+=q[l["name"]]; d[s.ix[l["b"]]]-=q[l["name"]]
            return s.net.run(fx,d,on)
        for it in range(40 if run_ else 1): # a pump gives what its own law gives at the lift the network asks for
            H,f,ok,_=one(q); mv=0
            for l in run_:
                if l["name"] not in s.known["pumps"]: continue
                a,b=s.ix[l["a"]],s.ix[l["b"]]; need=H[b]-H[a]; g=s.gain(l["name"],q[l["name"]]); q1=dict(q); q1[l["name"]]=q[l["name"]]*1.02; H1=one(q1)[0]; sl=((H1[b]-H1[a])-need-(s.gain(l["name"],q1[l["name"]])-g))/(.02*q[l["name"]]); st=(g-need)/sl if sl>0 else 0; st=float(np.clip(st,-.3*q[l["name"]],.3*q[l["name"]])); q[l["name"]]+=st; mv=max(mv,abs(st)/q[l["name"]])
            if mv<1e-4: break
        return dict(head={n:float(H[i]) for n,i in s.ix.items()},flow={l["name"]:float(v) for l,v in zip(s.P,f)},ok=ok,why=s.net.why,pump=q)
def whole_back(w,o,S,seen,log=print,links=True,which=0,its=12):
    """the readings of the whole correct the parts: first the numbers of the law, then, held back by how well the law already says it, a factor of its own for every link"""
    W=w.what; ex=o["explained"][which]; e0=ex["e"]; e0+="".join(f" x{j} 0 ^ *" for j in range(4) if j==0 or f"x{j}" not in e0.split()); # what is known but not used, and the flow itself, may still have a say: a power that starts at nothing
    num=[i for i,t in enumerate(e0.split()) if isn(t)]; x0=np.array([float(e0.split()[i]) for i in num]); nodes=[n for n in W["nodes"] if n in W["demand"]]; Hs=np.array([[h[0][n] for n in nodes] for h in seen]); mt=[l for l in seen[0][1] if any(l==x["name"] for x in W["links"] if x["kind"]=="pipe")]; Fs=np.array([[h[1][l] for l in mt] for h in seen]); fs=.03*np.abs(Fs)+.02*np.abs(Fs).mean(); pk=[(nm,k,i) for nm,k in o["pumps"].items() for i,t in enumerate(k["e"].split()) if isn(t)]; y0=np.array([float(o["pumps"][nm]["e"].split()[i]) for nm,k,i in pk]+[1.]) # the last: is as much drawn as the map says?
    def make(p,g=None):
        T=e0.split(); 
        for i,v in zip(num,p): T[i]="%.10g"%v
        k=json.loads(json.dumps(o,default=float)); k["explained"]=[dict(ex,e=" ".join(T))]
        k["drawn"]=float(p[-1])
        for (nm,_,i),v in zip(pk,p[len(num):]): t=k["pumps"][nm]["e"].split(); t[i]="%.10g"%v; k["pumps"][nm]["e"]=" ".join(t)
        if g is not None: k["own"]=g.tolist()
        return k
    def miss(k,sub,both=False): 
        Q=Whole(W,k); r=[];f=[]
        for j in sub: a=Q.ask(**S[j]); r.append([a["head"][n] for n in nodes]); f.append([a["flow"][l] for l in mt])
        r=np.clip((np.array(r)-Hs[sub])/.05,-1e4,1e4); return (r,(np.array(f)-Fs[sub])/fs[sub]) if both else np.concatenate([r,np.clip((np.array(f)-Fs[sub])/fs[sub],-1e3,1e3)],1)
    sub=list(range(0,len(S),2)); hid=list(range(1,len(S),4)); p=np.r_[x0,y0]; s0=np.maximum(np.abs(p),.2*(p==0))+1e-6; rob=lambda r:np.mean(np.minimum(r**2,400**2)); heads=lambda k,sub:float(.05*np.sqrt(np.mean(np.minimum(miss(k,sub,True)[0]**2,1e6)))); f=rob(miss(make(p),sub)); log(f"  the whole, from the laws of the parts alone: heads missed by {heads(make(p),sub):.2f} m (states kept aside {heads(make(p),hid):.2f})"); lam=1e-2
    for it in range(its):
        r=miss(make(p),sub).ravel(); w_=1/np.maximum(1,np.abs(r)/(3*np.median(np.abs(r))+1)); J=np.zeros((len(r),len(p)))
        for i in range(len(p)): q=p.copy(); q[i]+=1e-4*s0[i]; J[:,i]=(miss(make(q),sub).ravel()-r)/1e-4
        A=(J.T*w_)@J; b=J.T@(w_*r); ok=False
        for _ in range(6):
            d=-np.linalg.solve(A+lam*np.diag(np.diag(A)+1e-9)+np.eye(len(p))*1.,b); q=p+d*s0; g=rob(miss(make(q),sub))
            if g<f: ok=True; lam/=5; break
            lam*=6
        if not ok: break
        dn=(f-g)/f; p,f=q,g
        if dn<1e-3: break
    k=make(p); log(f"  after the whole corrected the numbers of the laws: {heads(k,sub):.3f} m (kept aside {heads(k,hid):.3f}); drawn: {p[-1]:.3f} times what the map says")
    k["aside"]=heads(k,hid); k["text"]=say(k["explained"][0]["e"],["flow","length","diameter","rough"],np.r_[o["sx"],ex["su"]])
    if links:
        Q=Whole(W,k); m=len(Q.P); g=np.zeros(m); best=rob(miss(k,hid)); fl=np.abs(np.array([[Q.ask(**S[j])["flow"][l["name"]] for l in Q.P] for j in sub[:4]])).mean(0); act=np.argsort(-fl)[:70]
        for tau in(.05,.15):
            h=np.zeros(m)
            for it in range(3):
                r=miss(make(p,h),sub).ravel(); w_=1/np.maximum(1,np.abs(r)/(3*np.median(np.abs(r))+1)); J=np.zeros((len(r),len(act)))
                for a,i in enumerate(act): q=h.copy(); q[i]+=.01; J[:,a]=(miss(make(p,q),sub).ravel()-r)/.01
                h[act]+=np.linalg.solve((J.T*w_)@J+np.eye(len(act))/tau**2,-(J.T@(w_*r))-h[act]/tau**2)
            v=rob(miss(make(p,h),hid))
            if v<.8*best: best,g=v,h
        k=make(p,g) if np.any(g) else k; log(f"  and gave links numbers of their own: kept-aside states missed by {heads(k,hid):.3f} m (instruments: 0.05); largest own factor {np.exp(np.abs(g).max()):.2f}")
    k["text"]=say(k["explained"][0]["e"],["flow","length","diameter","rough"],np.r_[o["sx"],ex["su"]]); log("  drop = %.4g * %s"%(o["sy"],k["text"])); return k
def decide(w,o,S,seen,log=print):
    """explanations the parts could not tell apart are put to the whole; the one that says states kept aside goes on"""
    R=[]
    for i,x in enumerate(o["explained"]): 
        try: k=whole_back(w,o,S,seen,lambda s:None,False,i,5); R.append((k["aside"],i)); log(f"  asked of the whole: {k['aside']:.3f} m on states kept aside | {k['text'][:150]}")
        except Exception as e: log(f"  reading {i} cannot be run as a whole ({str(e)[:60]})")
    best=min(R)[0]; i=min([r for r in R if r[0]<=1.1*best],key=lambda r:plain(o["explained"][r[1]]["e"]))[1]; k=whole_back(w,o,S,seen,log,True,i); k["decided"]=R; return k
def questions(w,seed):
    """changes never seen: a pipe closed, a node drawing much more, a pump off, a normally closed link opened"""
    r=np.random.default_rng(seed+77); W=w.what; base=w.ask(); L=[l for l in W["links"] if l["kind"]=="pipe" and l["open"] and l["length"]>5]; L.sort(key=lambda l:-abs(base["flow"][l["name"]])); Q=[]
    for l in L[:45]: Q.append(("a pipe is closed",dict(closed=[l["name"]])))
    J=[j for j,v in W["demand"].items() if v>1e-5]
    for j in r.choice(J,10,replace=False): Q.append(("one node draws much more",dict(demand={"*":1.,str(j):1.+.08/W["demand"][j]})))
    Q.append(("all draw 1.7 times",dict(demand={"*":1.7}))); Q+= [("another pump is started",dict(opened=["10"]))] if any(l["name"]=="10" and l["kind"]=="pump" for l in W["links"]) else []
    return base,Q
if __name__=="__main__":
    sec,seed=float(sys.argv[1]),int(sys.argv[2]); w=World("water Net3"); f=f"{H_}/run/pipes_{seed}.json"
    if os.path.exists(f): o=json.load(open(f))
    else:
        o=learn(w,sec,seed); t0=time.process_time(); S0=states(w,24,seed); _,_,seen=observe(w,S0,seed); o["parts_only"]=dict(explained=o["explained"],pumps=o["pumps"]); b=decide(w,o,S0,seen); b["cpu_back"]=time.process_time()-t0; o=b; json.dump(o,open(f,"w"),default=float)
    base,Q=questions(w,seed); S=Whole(w.what,o); nodes=[n for n in w.what["nodes"] if n in w.what["demand"]]; b=np.array([base["head"][n] for n in nodes]); m0=S.ask(); m0h=np.array([m0["head"][n] for n in nodes]); print("as it is: rms error of heads %.3f m"%np.sqrt(np.mean((m0h-b)**2))); R={}
    for k,q in Q:
        t=w.ask(**q)
        if not t["ok"]: continue
        th=np.array([t["head"][n] for n in nodes])
        if th.min()<-50: R.setdefault("cuts nodes off",[]).append((q.get("closed"),None,None)); continue
        a=S.ask(**q)
        if not a["ok"]: R.setdefault(a["why"],[]).append((q.get("closed"),None,None)); continue
        ah=np.array([a["head"][n] for n in nodes]); R.setdefault(k,[]).append((q.get("closed") or q.get("demand"),float(np.sqrt(np.mean((ah-th)**2))),float(np.sqrt(np.mean((b-th)**2))),float(np.sqrt(np.mean((ah-m0h-(th-b))**2))),bool(a["ok"])))
    for k,v in R.items():
        if v[0][1] is None: print(k,len(v),[x[0] for x in v]); continue
        z=np.array([x[1:4] for x in v],float); print(f"{k}: {len(v)} changes; the whole moves by {np.sqrt(np.mean(z[:,1]**2)):.2f} m (rms), foreseen to {np.sqrt(np.mean(z[:,0]**2)):.2f} m, the change itself to {np.sqrt(np.mean(z[:,2]**2)):.2f} m; median {np.median(z[:,1]):.2f} -> {np.median(z[:,0]):.2f}; not solved {sum(not x[4] for x in v)}")
    json.dump(R,open(f"{H_}/run/whatif_{seed}.json","w")); w.close()
