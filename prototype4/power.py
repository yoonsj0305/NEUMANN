"""Distribution networks: which lines to have switched on so that the least is lost, and where a new line would help. python3 power.py <case33bw | mv_oberrhein> <seed>
The laws of a line are read from instruments by prototype 2 (as it is); the whole follows from them and from what flows in flowing out. The relaxed network (all lines on) is solved by the same solver as water: potential = what one more unit of flow would cost."""
import sys,json,os,re,subprocess,tempfile,time; from network import *; from world import World
H_=os.path.dirname(os.path.abspath(__file__))
def of_text(t,names):
    """a law as it is written -> a function"""
    t=t.split("=",1)[1].strip().replace("·","*").replace("^","**").replace("[","(").replace("]",")").replace("²","**2"); env={k:getattr(np,k) for k in("sqrt","exp","log","tanh")}; env.update(max=np.maximum,min=np.minimum); c=compile(t,"law","eval"); return lambda *a:eval(c,{**env,**dict(zip(names,a))})
def readings(w,K,seed):
    r=np.random.default_rng(seed); W=w.what; O=[]; kv=W["kv"]
    for k in range(K):
        o=w.ask(load={n:float(np.clip(r.uniform(.4,1.5)*np.exp(.3*r.normal()),.1,3)) for n in W["load"]})
        for l in W["links"]:
            if l["name"] in o["line"]:
                P,Q,P2,Q2,I=o["line"][l["name"]]; Va,Vb=o["v"][l["a"]],o["v"][l["b"]]
                if P<0: P,Q,P2,Q2,Va,Vb=P2,Q2,P,Q,Vb,Va
                O.append((-P2,-Q2,Vb*kv,l["r"],l["x"],(Va-Vb)*kv,(P+P2)*1e3))
    O=np.array(O); n=lambda s:s*r.normal(size=len(O)); O[:,5]=O[:,5]*(1+n(.01))+n(2e-4*kv/12.66*5); O[:,6]=O[:,6]*(1+n(.01))+n(.01*np.median(np.abs(O[:,6]))); O[:,0]*=1+n(.005); O[:,1]*=1+n(.005); O[:,2]*=1+n(1e-4); return O
def learn(w,seed,sec=60):
    O=readings(w,24,seed); O=O[(O[:,0]>1e-4)&(O[:,3]>0)]; i=np.random.default_rng(seed).permutation(len(O))[:700]; O=O[i]; o={}
    for nm,c in(("drop",5),("loss",6)):
        f=tempfile.mktemp(".csv"); np.savetxt(f,np.c_[O[:,:5],O[:,c]],delimiter=",",header="P,Q,V,r,x,"+nm,comments=""); t=subprocess.run([sys.executable,"-W","ignore",H_+"/../prototype2/neumann.py",f,str(sec)],capture_output=True,text=True,cwd=H_+"/../prototype2").stdout; o[nm]=[l for l in t.splitlines() if l.startswith(nm+" =")][-1]; print("  ",o[nm])
    return o
class Grid:
    def __init__(s,W,law,new=(),held=None):
        s.held=held or {}
        s.W=W; s.nodes=W["nodes"]; s.ix={n:i for i,n in enumerate(s.nodes)}; L=W["links"]+list(new); s.L=L; s.a=np.array([s.ix[l["a"]] for l in L]); s.b=np.array([s.ix[l["b"]] for l in L]); s.r=np.array([l["r"] for l in L]); s.x=np.array([l["x"] for l in L]); s.src=[s.ix[b] for b in W["source"]]; s.n=len(s.nodes); s.kv=W["kv"]; s.vs=np.array([s.held.get(n,1.)*s.kv for n in s.nodes]); s.P=np.zeros(s.n); s.Q=np.zeros(s.n)
        for n,(p_,q_) in W["load"].items(): 
            if n in s.ix: s.P[s.ix[n]]=p_; s.Q[s.ix[n]]=q_
        N=["P","Q","V","r","x"]; s.drop=of_text(law["drop"],N); s.lossf=of_text(law["loss"],N); s.calls=0; s.memo={}; s.adj=[[] for _ in range(s.n)]
        for l in range(len(L)): s.adj[s.a[l]].append((int(s.b[l]),l)); s.adj[s.b[l]].append((int(s.a[l]),l))
        s.V0=np.full(s.n,s.kv)
    def tree(s,on):
        up=np.full(s.n,-1); ul=np.full(s.n,-1); seen=np.zeros(s.n,bool); order=[]; st=list(s.src); seen[st]=True
        while st:
            u=st.pop(); order.append(u)
            for v,l in s.adj[u]:
                if on[l] and l!=ul[u]:
                    if seen[v]: return None
                    seen[v]=True; up[v]=u; ul[v]=l; st.append(v)
        return (up,ul,order) if seen.all() else None
    def look(s,on,full=False):
        """-> what is lost (kW), lowest potential (share of nominal); None if not every node is fed or a loop is closed"""
        k=on.tobytes()
        if not full and k in s.memo: return s.memo[k]
        T=s.tree(on)
        if T is None: s.memo[k]=None; return None
        s.calls+=1; up,ul,order=T; D=np.zeros((s.n,s.n)) # D[v]: nodes fed through the line that ends in v
        for v in reversed(order): 
            D[v,v]=1
            if up[v]>=0: D[up[v]]+=D[v]
        ch=[v for v in order if up[v]>=0]; ch=np.array(ch); E=D[ch]; r,x=s.r[ul[ch]],s.x[ul[ch]]; V0=np.zeros(len(ch)); top=np.empty(s.n)
        for v in order: top[v]=s.vs[v] if up[v]<0 else top[up[v]]
        V0=top[ch]; V=V0.copy(); ls=np.zeros(len(ch)); lq=np.zeros(len(ch)); P0,Q0=E@s.P,E@s.Q; F=E[:,ch]-np.eye(len(ch))
        for _ in range(6):
            P=P0+F@ls; Q=Q0+F@lq; A=np.maximum(np.abs(P),1e-9); B=np.maximum(np.abs(Q),1e-9); ls1=np.maximum(s.lossf(A,B,V,r,x),0)/1e3; lq=np.maximum(s.lossf(A,B,V,x,x),0)/1e3; dv=s.drop(P,Q,V,r,x); V1=V0-E[:,ch].T@dv; m=np.abs(ls1-ls).sum()+np.abs(V1-V).max(); V,ls=V1,ls1
            if m<1e-9: break
        o=(float(ls.sum()*1e3),float(V.min()/s.kv)); s.memo[k]=o
        if full: vv=s.vs.copy(); vv[ch]=V; f=np.zeros(len(s.L)); f[ul[ch]]=P; return o+(vv,f)
        return o
    def relaxed(s,on,U=None):
        """all these lines at once: flows for which one more unit costs the same on every way"""
        qg=QG; S=np.hypot(s.P,s.Q)*np.sign(s.P+1e-12); c=float(np.abs(s.P).sum()/(np.hypot(s.P,s.Q).sum()+1e-12)); T=np.zeros((len(s.L),len(qg)))
        for l in range(len(s.L)): f=lambda q:np.maximum(s.lossf(np.maximum(q*c,1e-9),np.maximum(q*np.sqrt(1-c*c),1e-9),s.kv,max(s.r[l],1e-5),s.x[l]),0); T[l]=np.log(np.maximum((f(qg*1.02)-f(qg*.98))/(.04*qg),1e-12)); T[l]=np.maximum.accumulate(T[l]+np.arange(len(qg))*1e-6)
        s.T=T; N=Net(s.n,s.a,s.b,T); H,q,ok,_=N.run({i:0. for i in s.src},S,on.astype(np.int32)); return H,q,ok
    def restore(s,on=None):
        """from the relaxed whole back to a tree: again and again the link the whole uses least is opened"""
        on=np.ones(len(s.L),bool) if on is None else on.copy(); steps=0
        while on.sum()>s.n-len(s.src):
            H,q,ok=s.relaxed(on); steps+=1
            for l in np.argsort(np.abs(q)+1e9*(~on)):
                t=on.copy(); t[l]=False
                if s.fed(t): on=t; break
            else: break
        return on,steps
    def fed(s,on):
        seen=np.zeros(s.n,bool); st=list(s.src); seen[st]=True
        while st:
            u=st.pop()
            for v,l in s.adj[u]:
                if on[l] and not seen[v]: seen[v]=True; st.append(v)
        return seen.all()
    def loop(s,on,c):
        """lines that would form the loop if line c were closed"""
        T=s.tree(on); up,ul,_=T; path=lambda v:(lambda o:o)([*iter_up(v,up,ul)]); A,B=path(s.a[c]),path(s.b[c]); return [l for l in set(A)^set(B)]
    def exchange(s,on,calls=400,worth=True,seed=0,rounds=50):
        """close one, open one of the loop it makes; where flows would like to go is asked first"""
        rng=np.random.default_rng(seed); best=s.look(on); c0=s.calls
        for _ in range(rounds):
            C=[]; V,f=s.look(on,True)[2:]; got=False
            for c in np.flatnonzero(~on):
                lp=s.loop(on,c); dv=V[s.a[c]]-V[s.b[c]]; low=s.b[c] if dv>0 else s.a[c]; T=s.tree(on); P=[*iter_up(low,T[0],T[1])]
                for l in lp: C.append(((abs(dv)/(1e-9+abs(f[l])) if l in P else 0.) if worth else rng.random(),c,l))
            C.sort(key=lambda z:-z[0])
            for _,c,l in C:
                if s.calls-c0>calls: return on,best
                t=on.copy(); t[c]=True; t[l]=False; r=s.look(t)
                if r and r[0]<best[0]-1e-6: on,best,got=t,r,True; break
            if not got: break
        return on,best
def iter_up(v,up,ul):
    while up[v]>=0: yield int(ul[v]); v=up[v]
def healed(G,on,sample=60,seed=0):
    """if one line in use fails: how often can switching on one line that is off feed everybody again?"""
    use=np.flatnonzero(on); r=np.random.default_rng(seed); use=r.choice(use,min(sample,len(use)),replace=False); ok=0
    for l in use:
        t=on.copy(); t[l]=False
        for c in np.flatnonzero(~on):
            u=t.copy(); u[c]=True
            if c!=l and G.fed(u): ok+=1; break
    return ok/len(use)
def new_line(W,law,held,on,km=2.,top=40,by="worth",seed=0):
    """a line that does not exist: between which two nodes? every pair near enough is asked first how much the difference of potentials between them could save for its length; only the best are worked out"""
    G=Grid(W,law,held=held); L=W["links"]; V,f=G.look(on,True)[2:]; xy=np.array([W["xy"][n] for n in G.nodes]); lat=np.cos(np.radians(xy[:,1].mean())); D=np.hypot((xy[:,None,0]-xy[None,:,0])*lat,xy[:,None,1]-xy[None,:,1])*111.32; have={(min(a,b),max(a,b)) for a,b in zip(G.a,G.b)}; rk=np.median([l["r"]/l["length"] for l in L if l["length"]>.05]); xk=np.median([l["x"]/l["length"] for l in L if l["length"]>.05]); lk=[D[a,b]/l["length"] for a,b,l in zip(G.a,G.b,L) if l["length"]>.2]; way=1/np.median(lk) # lines are longer than the straight way
    T=G.tree(on); up,ul,_=T; paths=[list(iter_up(v,up,ul)) for v in range(G.n)]; C=[]
    for a in range(G.n):
        for b in range(a+1,G.n):
            d=D[a,b]*way
            if d>km or (a,b) in have or d<.02: continue
            lo=a if V[a]<V[b] else b; dv=abs(V[a]-V[b]); fl=abs(f[paths[lo][0]]) if paths[lo] else 0; C.append((dv*fl/(1+0*d),a,b,d)) # what the difference would move
    r=np.random.default_rng(seed); C=sorted(C,key=lambda z:-z[0])[:top] if by=="worth" else [C[i] for i in r.permutation(len(C))[:top]]; best=None; calls=0
    for _,a,b,d in C:
        nw=[dict(name="new",a=G.nodes[a],b=G.nodes[b],r=float(rk*d),x=float(xk*d),length=float(d))]; g=Grid(W,law,nw,held); t=np.r_[on,True]; t0=np.r_[on,False]; lp=g.loop(t0,len(on)); 
        for l in lp:
            u=t.copy(); u[l]=False; q=g.look(u)
            if q and (best is None or q[0]<best[0]): best=(q[0],q[1],nw,u,d)
        calls+=g.calls
    g=Grid(W,law,best[2],held); on2,b2=g.exchange(best[3],400); return b2,best[2],on2,calls+g.calls,g,len(C)
def carry_out(w,G,on,new=()): 
    n=len(w.what["links"]); r=w.ask(closed=[l["name"] for l,o in zip(G.L[:n],on[:n]) if o],opened=[l["name"] for l,o in zip(G.L[:n],on[:n]) if not o],new=[(l["name"],l["a"],l["b"],l["r"],l["x"]) for l,o in zip(G.L[n:],on[n:]) if o]); return r["loss"]*1e3 if r["ok"] else None,min(r["v"].values()) if r["ok"] else None
if __name__=="__main__":
    case,seed=sys.argv[1],int(sys.argv[2]); w=World("power "+case); W=w.what; f=f"{H_}/run/lines_{case}_{seed}.json"
    if os.path.exists(f): law=json.load(open(f))
    else: print("laws of a line, read from 24 ordinary states:"); law=learn(w,seed); json.dump(law,open(f,"w"))
    n0=w.n; st=w.ask(); held={b:st["v"][b] for b in W["source"]}; G=Grid(W,law,held=held); on0=np.array([l["open"] for l in W["links"]]); a=G.look(on0); t=carry_out(w,G,on0); R=dict(asis=dict(expected=a,true=t)); print(f"as it is: lost {a[0]:.2f} kW, lowest potential {a[1]:.4f} (true {t[0]:.2f}, {t[1]:.4f})")
    c0=time.process_time(); on,steps=G.restore(); r=G.look(on); print(f"relaxed and brought back in {steps} steps: {r[0]:.2f} kW"); on,b=G.exchange(on); t=carry_out(w,G,on); R["rebuilt"]=dict(expected=b,true=t,off=[l["name"] for l,o in zip(G.L,on) if not o],calls=G.calls+steps,cpu=time.process_time()-c0); print(f"then exchanged: {b[0]:.2f} kW, lowest {b[1]:.4f}; carried out: {t[0]:.2f} kW, {t[1]:.4f}; lines off {R['rebuilt']['off']}; {G.calls+steps} own solutions, {time.process_time()-c0:.1f} s, {w.n-n0} trials on the true system")
    for nm,wo in(("exchange only, best promise first",True),("exchange only, in random order",False)):
        o=[]
        for s in range(1 if wo else 10): g=Grid(W,law,held=held); x,b_=g.exchange(on0,4000,wo,s); o.append((b_[0],g.calls))
        R[nm]=o; print(f"  {nm}: {np.median([z[0] for z in o]):.2f} kW (best {min(o)[0]:.2f}), {np.median([z[1] for z in o]):.0f} own solutions")
    H0,H1=healed(G,on0),healed(G,on); R["healed"]=[H0,H1]; print(f"  if one line fails, switching heals: as it is {H0:.0%}, rebuilt {H1:.0%}")
    if W["xy"]:
        for km in(() if "33" in case else (.5,1.,2.)): # the drawing of the 33-node network is not to scale: lengths of new lines there would mean nothing
            b2,nw,on2,cl,g,nc=new_line(W,law,held,on,km); t=carry_out(w,g,on2); rb=new_line(W,law,held,on,km,by="random")[0]; R[f"new_{km}"]=dict(expected=b2,true=t,line=nw,calls=cl,random=rb,healed=healed(g,on2)); print(f"one new line of at most {km} km: {nw[0]['a']}-{nw[0]['b']} ({nw[0]['length']:.2f} km): expected {b2[0]:.1f} kW, carried out {t[0]:.1f} kW, lowest {t[1]:.4f}; heals {R[f'new_{km}']['healed']:.0%}; {cl} own solutions of {nc} places (as many places at random: {rb[0]:.1f} kW)")
    f=f"{H_}/run/power_{case}_{seed}.json"
    if not os.path.exists(f): json.dump(R,open(f,"w"),default=float) # a first result is never written over
    w.close()
