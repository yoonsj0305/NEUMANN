import sys,warnings; warnings.filterwarnings("ignore"); H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import json,numpy as np,rates,physics,engineering,time; from neumann import Neumann; from store import value; from axiom import believed
P={p["id"]:(m,p) for m in(rates,physics,engineering) for p in m.load("life")}; n=Neumann(sys.argv[1]); print(believed(n.store),len(n.open)); t=time.process_time(); o=n.reconsider(); print(round(time.process_time()-t,1),len(o),len(n.open),believed(n.store))
def g(i,e):
    if e is None: return "none"
    m,p=P[i]; X,_,Y=m.rows(p,1000,0.,1); f=np.mean((value(X,e)-Y)**2)/np.var(Y); return "right" if f<1e-5 else "near" if f<1e-4 else "wrong"
T={z["frm"]:z for z in n.store.facts["traces"]}
for i,a,b in o:
    if a is None: z=T[i]; X,Y=np.array(z["X"]),np.array(z["Y"]); m,p=P[i]; _,_,c=m.rows(p,400); print(i[-12:],g(i,a),g(i,b),"chi",round(float(np.mean((value(X,b)-Y)**2))/z["sg"]**2,2),"sg guess/true",round(z["sg"]/(.01*np.std(c)),2),len(b.split()),b[:60],"|",p["e"][:70] if "e" in p else "")
print([(i[-10:],g(i,a),g(i,b)) for i,a,b in o if a is not None])
