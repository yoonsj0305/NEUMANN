"""Which experiment next? python3 test/ask.py A|B out.json scatter [knowledge folder] [records at most]
The systems of ODEBench as a laboratory: records may be asked for from any start. NEUMANN chooses the starts itself, against as many starts drawn blindly from the same region. right as in odebench.py: on the two paths of the benchmark, of which the second is never shown."""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,odebench as ob
def off(A,f,U): V=np.concatenate(U); D=f(0,V.T).T; W=np.stack([a(V) for a in A.values()],1); return float(np.sqrt(np.max(np.mean((W-D)**2,0)/(np.var(D,0)+1e-300)))) if np.all(np.isfinite(W)) else 9.
if __name__=="__main__":
    from neumann import Neumann; a=sys.argv[1:]; sc=float(a[2]); n=Neumann(a[3] if len(a)>3 else ""); most=int(a[4]) if len(a)>4 else 4; O=[]
    for p in ob.problems(a[0]):
        f=ob.field(p); t=np.linspace(0,10,150); U=[ob.run(f,np.array(u,float),t) for u in p["init"]]; d=p["dim"]; row=dict(id=p["id"]); q=time.process_time()
        for how in ("own","blind"):
            g=np.random.default_rng(p["id"]); r=np.random.default_rng(100+p["id"]); seen=[]
            def lab(u0):
                if how=="blind" and seen: # anywhere in the region from which its own questions are chosen
                    lo,hi=np.min(seen[0],0),np.max(seen[0],0); one=(lo>0)|(hi<0); w=hi-lo; z=r.random(d); u0=np.where(one,np.sign(hi)*np.exp(np.log(np.minimum(abs(lo),abs(hi))*.2+1e-300)+z*np.log((np.maximum(abs(lo),abs(hi))*2.5+1e-300)/(np.minimum(abs(lo),abs(hi))*.2+1e-300))),lo-w+3*w*z)
                V=ob.run(f,np.asarray(u0,float),t); seen.append(V); return None if V is None or np.abs(V).max()>1e6 else (t,V*(1+sc*g.normal(size=V.shape)))
            A,asked=n.explore(lab,np.array(p["init"][0],float),[f"u{i+1}" for i in range(d)],most=most,keep=False); row[how]=dict(off=off(A,f,U),law=all(x.law for x in A.values()),records=len(asked))
        row["cpu"]=time.process_time()-q; O.append(row); json.dump(O,open(a[1],"w"),indent=0); print(row if a[0]=="A" else p["id"],flush=True)
    for how in ("own","blind"): R=[o[how] for o in O]; print(how,f"right {sum(o['off']<3e-2 for o in R)}/{len(R)}, sure and right {sum(o['law'] and o['off']<3e-2 for o in R)}, sure and wrong {sum(o['law'] and not o['off']<3e-2 for o in R)}, records {sum(o['records'] for o in R)}")
