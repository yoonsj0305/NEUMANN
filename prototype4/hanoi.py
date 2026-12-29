"""The Hanoi water network (Fujiwara and Khang 1990): 34 pipes, six diameters, every node at least 30 m. The cheapest known design that holds in EPANET costs 6.081 million.
NEUMANN brings the pipe law it read from another, real network (netlearn.py). It designs on that, has the design carried out (EPANET), corrects its law by what the instruments then show, and designs again.
python3 hanoi.py <seconds per design> <seed> [law: found | true] """
import sys,json,os; from redesign import *; from world import World; from netlearn import law_of,LinkLaw,isn,H_
IN=[12,16,20,24,30,40]; price=lambda L,d:1.1*L*d**1.5/1e6 # million
def setup(W,f,removable=True):
    ix={n:i for i,n in enumerate(W["nodes"])}; P=W["links"]; T=np.stack([LinkLaw(f).table([(l["length"],d*.0254,l["rough"]) for l in P]) for d in IN]); cost=np.array([[0.]+[price(l["length"],d) for d in IN] for l in P]); draw=np.array([W["demand"].get(n,0.) for n in W["nodes"]]); fx={ix[n]:h for n,h in W["fixed"].items()}; return Build(len(ix),[ix[l["a"]] for l in P],[ix[l["b"]] for l in P],fx,draw,T,cost,np.full(len(ix),30.),removable)
def carry_out(w,z): 
    P=w.what["links"]; r=w.ask(diameter={l["name"]:IN[max(t,1)-1]*.0254 for l,t in zip(P,z)},closed=[l["name"] for l,t in zip(P,z) if t==0]); H=np.array([r["head"][n] for n in w.what["nodes"]]); return float(np.min([h for n,h in r["head"].items() if n not in w.what["fixed"]])),H
def corrected(o,trials,W):
    """what the instruments showed on designs that were carried out corrects the numbers of the law (its form stays)"""
    ex=o["explained"][0]; e0=ex["e"]; T0=e0.split(); num=[i for i,t in enumerate(T0) if isn(t)]; x0=np.array([float(T0[i]) for i in num]); s0=np.maximum(np.abs(x0),.2*(x0==0))+1e-6
    def f_of(p): 
        T=list(T0)
        for i,v in zip(num,p): T[i]="%.10g"%v
        return law_of(dict(ex,e=" ".join(T)),o["sx"],o["sy"])," ".join(T)
    def miss(p):
        B=setup(W,f_of(p)[0]); r=[]
        for z,H in trials: B.net.T=np.ascontiguousarray(B.T[np.maximum(z-1,0),np.arange(B.m)]); h,_,ok,_=B.net.run(B.fixed,B.draw,(z>0).astype(np.int32)); r.append((h-H)[B.free])
        return np.clip(np.concatenate(r)/.1,-1e3,1e3)
    p=x0.copy(); prior=np.eye(len(p))*25.; f=lambda p:np.sum(miss(p)**2)+25*np.sum(((p-x0)/s0)**2)
    v=f(p); lam=1e-3
    for it in range(8):
        r=miss(p); J=np.stack([(miss(p+1e-4*s0*(np.arange(len(p))==i))-r)/1e-4 for i in range(len(p))],1); ok=False
        for _ in range(6):
            d=-np.linalg.solve(J.T@J+prior+lam*np.diag(np.diag(J.T@J)+1e-9),J.T@r+25*(p-x0)/s0); q=p+d*s0; g=f(q)
            if g<v: ok=True; lam/=5; break
            lam*=8
        if not ok: break
        dn=(v-g)/v; p,v=q,g
        if dn<1e-3: break
    return dict(o,explained=[dict(ex,e=f_of(p)[1])]),float(np.sqrt(np.mean(miss(p)**2))*.1)
if __name__=="__main__":
    sec,seed,law=float(sys.argv[1]),int(sys.argv[2]),(sys.argv[3] if len(sys.argv)>3 else "found"); w=World("water Hanoi"); W=w.what; o=json.load(open(f"{H_}/run/pipes_{int(os.environ.get('PIPES','1'))}.json")); r=np.random.default_rng(seed); trials=[]; R=dict(seed=seed,rounds=[]); true=lambda q,u:10.667*u[0]*q**1.852/(u[2]**1.852*u[1]**4.871)
    if law=="true": B=setup(W,true); b,c=redesign(B,sec,seed); m,_=carry_out(w,b[1]); print("with the true law:",b[0],"calls",B.calls,"EPANET worst node",m,b[1]); sys.exit()
    slack=.3
    for k in range(5):
        B=setup(W,law_of(o["explained"][0],o["sx"],o["sy"])); good=[(q["cost"],np.array(q["sizes"])) for q in R["rounds"] if q["worst"]>=30]; b,c=rethink(B,sec,seed+k,slack=slack)[:2] if not good or k%2==0 else redesign(B,sec,seed+k,start=min(good,key=lambda g:g[0])[1],slack=slack); m,H=carry_out(w,b[1]); h=B.look(b[1],True)[2]; off=float(np.sqrt(np.mean((h-H)[B.free]**2))); R["rounds"].append(dict(cost=b[0],worst=m,expected=30+B.look(b[1])[1],off=off,calls=B.calls,sizes=b[1].tolist(),removed=int((b[1]==0).sum()))); print(f"design {k+1}: cost {b[0]:.4f} million, {int((b[1]==0).sum())} pipes taken away; expected worst node {30+B.look(b[1])[1]:.2f} m, carried out {m:.2f} m; heads foreseen to {off:.2f} m; {B.calls} own solutions",flush=True)
        trials.append((b[1],H+.05*r.normal(size=len(H)))); o,left=corrected(o,trials,W); slack=max(.01,min(.3,left/4)) 
    good=[x for x in R["rounds"] if x["worst"]>=30]; R["best"]=min(good,key=lambda x:x["cost"]) if good else None; print("best that holds in EPANET:",R["best"] and (round(R["best"]["cost"],4),R["best"]["worst"],R["best"]["removed"]),"after",w.n,"trials on the true system"); json.dump(R,open(f"{H_}/run/hanoi_{os.environ.get('PIPES','1')}_{seed}.json","w"))
