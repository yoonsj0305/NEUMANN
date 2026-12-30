"""Does it get better by living? python3 test/grown.py A|B out.json scatter
The systems of ODEBench come one after another. fresh: each is met with an empty head; living: what was understood teaches how laws are said, and between them it sleeps and looks again at what it did not understand. The scoring is that of odebench.py."""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,odebench as ob; from ask import off
from neumann import Neumann; a=sys.argv[1:]; sc=float(a[2]); P=sorted(ob.problems(a[0]),key=lambda p:p["id"]); O={}; F={}
for how in("fresh","living"):
    n=Neumann(""); t0=time.process_time(); R={}
    for i,p in enumerate(P):
        if how=="fresh": n=Neumann("")
        f=ob.field(p); t=np.linspace(0,10,150); U=[ob.run(f,np.array(u,float),t) for u in p["init"]]; g=np.random.default_rng(p["id"]); A,_=n.record(t,U[0]*(1+sc*g.normal(size=U[0].shape)),[f"u{j+1}" for j in range(p["dim"])],frm=str(p["id"])); F[p["id"]]=(f,U); R[p["id"]]=dict(first=off(A,f,U),law=all(x.law for x in A.values()),slept=None)
        if how=="living" and i%8==7:
            before={q["frm"]:q for q in n.open}; n.sleep(sec=10.,most=200.)
            for q in before: # what does it say of the old questions now?
                X=before[q]["X"]; B,_=n.record(X[:,1],X[:,2:],before[q]["names"],run=X[:,0],frm=q,keep=False); R[int(q)]["slept"]=off(B,*F[int(q)])
    tol=3e-2 if sc else 1e-3; last=lambda r:r["first"] if r["slept"] is None else r["slept"]; O[how]=dict(cpu=time.process_time()-t0,R=R); json.dump(O,open(a[1],"w"),indent=0,default=float)
    print(how,f"right at once {sum(r['first']<tol for r in R.values())}/{len(P)}, in the end {sum(last(r)<tol for r in R.values())}, sure and wrong {sum(r['law'] and r['first']>=tol for r in R.values())}, {O[how]['cpu']:.0f} CPU s; heard {len(n.store.facts.get('sayings',[]))}, still open {len(n.open)}",flush=True)
