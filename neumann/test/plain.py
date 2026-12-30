"""Measured tables without conditions, the same twelve and the same hidden rows as prototype 2: python3 test/plain.py <out.json> [store folder] [a:b]      then: python3 test/plain.py sum <out.json> [...]
hidden: three random quarters, and once the outermost fifth of the rows. Compared with what prototype 2 and Operon (60 s each) wrote down then"""
import sys,os,json,time,glob,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); P2=T_+"/../../prototype2"
import numpy as np
if __name__=="__main__" and sys.argv[1]=="sum":
    O=[o for f in sys.argv[2:] for o in json.load(open(f))]; old=lambda w:{(z["table"],z["split"]):z for z in(json.load(open(f)) for f in glob.glob(f"{P2}/run/real_{w}_*_[0-3].json"))}
    for w in("neumann","operon"):
        R=old(w)
        for nm,part in(("random quarters",[o for o in O if o["split"]!="edge"]),("outermost fifth",[o for o in O if o["split"]=="edge"])):
            P=[(o["test"],R[o["table"],o["split"]]["test"],o["cpu"],R[o["table"],o["split"]]["cpu"]) for o in part if (o["table"],o["split"]) in R]; print(f"  {nm} against {'prototype 2.0' if w=='neumann' else 'Operon'}: closer on {sum(a<b for a,b,_,_ in P)} of {len(P)}, error ratio {np.exp(np.mean([np.log(max(a,1e-12)/max(b,1e-12)) for a,b,_,_ in P])):.2f}, CPU s a table {np.mean([p[2] for p in P]):.1f} against {np.mean([p[3] for p in P]):.1f}")
    sys.exit()
if __name__=="__main__":
    import importlib.util; sys.path.append(P2); s=importlib.util.spec_from_file_location("p2real",P2+"/real.py"); real=importlib.util.module_from_spec(s); s.loader.exec_module(real); sys.path[:0]=[T_+"/..",T_]; [sys.modules.pop(m,None) for m in("neumann",)]
    from neumann import Neumann; n=Neumann(sys.argv[2] if len(sys.argv)>2 else ""); J=[(nm,k) for nm in real.TABLES for k in range(4)]; a,b=(sys.argv[3] if len(sys.argv)>3 else ":").split(":"); O=[]
    for nm,k in J[int(a or 0):int(b or len(J))]:
        try: X,Y,v=real.TABLES[nm]()
        except Exception as e: print("left out",nm,repr(e)[:80]); continue
        sp,tr,te=real.splits(X)[k]; r=n.see(X[tr],Y[tr],list(v),frm=nm,keep=False,sec=20.,seed=1); p=r(X[te]); e=float(np.mean((np.where(np.isfinite(p),p,1e9)-Y[te])**2)/np.var(Y[te])); O.append(dict(table=nm,split=sp,test=e,cpu=r.cpu,law=r.law,text=r.text[:300],how=r.how)); json.dump(O,open(sys.argv[1],"w"),indent=0); print(f"{nm:24s} {sp:8s} hidden rows {e:.4f}  {r.cpu:5.1f} s  {r.text[:110]}",flush=True)
