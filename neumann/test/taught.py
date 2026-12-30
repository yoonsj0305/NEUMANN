"""What is experience worth when the same thing is never met again? python3 test/taught.py out.json scatter
44 systems of our own (records.py): one half is read from clean records, the other half then from scattered ones. With an empty head; with the 46 laws read from tables (physics, chemistry, engineering; no record in time among them); with these and the clean half."""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,records as R; from scipy.integrate import solve_ivp; from neumann import Neumann; sc=float(sys.argv[2]); O={}
def rec(f,u0,T,sc): t=np.linspace(0,T,900); U=solve_ivp(f,(0,T),u0,t_eval=t,rtol=1e-12,atol=1e-13,method="DOP853").y.T; return t,U+sc*U.std(0)*np.random.default_rng(3).normal(size=U.shape)
def judge(A,f,u0,T): t=np.linspace(0,T,900); v=solve_ivp(f,(0,T),np.array(u0)*1.15,t_eval=t,rtol=1e-11,atol=1e-12).y.T; d=np.array([f(0,u) for u in v]); p=np.stack([a(v) for a in A.values()],1); return float(np.mean((p-d)**2/np.var(d,0))) if np.all(np.isfinite(p)) else 9e9
H=[{**R.DEV,**R.LATER},{**R.LAST,**R.FINAL}]
for how in ("empty","tables","tables and the other half"):
    O[how]={}; t0=time.process_time()
    for a,b in ((0,1),(1,0)):
        n=Neumann("" if how=="empty" else None); n.store.facts.pop("sayings",None); n.store.path=None; n.home=""
        if how.endswith("half"):
            for k,(f,u0,T) in H[a].items():
                if k.split(" (")[0] in("two hot bodies that face each other","gene that shuts itself off","swing on a shaken hook","circuit with a bent resistor"): continue # not understood when clean either, and they take long
                n.record(*rec(f,u0,T,0.),frm=k)
        for k,(f,u0,T) in H[b].items(): t=time.process_time(); A,_=n.record(*rec(f,u0,T,sc),frm=k,keep=False); O[how][k]=dict(far=judge(A,f,u0,T),law=all(x.law for x in A.values()),cpu=time.process_time()-t); json.dump(O,open(sys.argv[1],"w"),indent=0)
    r=O[how].values(); tol=3e-3 if sc<.02 else 2e-2; print(f"{how}: right {sum(o['far']<tol for o in r)}/{len(r)}, sure and right {sum(o['law'] and o['far']<tol for o in r)}, sure and wrong {sum(o['law'] and o['far']>=tol for o in r)}, reading {sum(o['cpu'] for o in r):.0f} CPU s, with what it took to learn {time.process_time()-t0:.0f}",flush=True)
