"""Does it find its own mistakes, and what does it do about them? python3 test/mistaken.py <head> [how many] [seed]
Of the tables it lived through it still has rows. In so many of its laws the form is replaced by another one (the numbers settled as well as they can be), together with all that the law had taught and what others had taken from it. It is told nothing. Then it reconsiders what it knows."""
import sys,os,time,json,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np,rates,physics; from neumann import Neumann; from store import value; from core import fit; from met import forget; from sayings import heard
n=Neumann(sys.argv[1]); m=int(sys.argv[2]) if len(sys.argv)>2 else 20; g=np.random.default_rng(int(sys.argv[3]) if len(sys.argv)>3 else 0); P={p["id"]:(w,p) for w in(rates,physics) for p in w.load("life")}
def right(i,e):
    if e is None: return "none"
    w,p=P[i]; X,_,Y=w.rows(p,1000,0.,1); v=value(X,e); return "right" if np.all(np.isfinite(v)) and np.mean((v-Y)**2)/np.var(Y)<1e-5 else "wrong"
T={z["frm"]:z for z in n.store.facts["traces"] if z["e"]}; before={i:right(i,z["e"]) for i,z in T.items()}; L=[i for i in T if before[i]=="right"]; L=[L[i] for i in g.permutation(len(L))[:m]]; gone=[]
for i in L:
    z=T[i]; X,Y=np.array(z["X"]),np.array(z["Y"]); d=X.shape[1]; c=float(np.mean(Y)); O=[]
    for k in range(4): a,b=g.integers(0,d,2); O.append([f"x{a} {1/np.median(np.abs(X[:,a])+1e-9)!r} * sin {c!r} *",f"x{a} {-.5/np.median(np.abs(X[:,a])+1e-9)!r} * exp x{b} * {c!r} * {c!r} +",f"x{a} x{b} sq 1.0 + inv * {c!r} * {c!r} +",f"x{a} x{b} * abs 0.5 ^ {c!r} *"][k])
    f,e=min([fit(X,Y,e,60) for e in O],key=lambda v:v[0]); forget(n.store,i); z["e"]=e; heard(n.store,[e],i,table=d,X=X); gone.append(round(f/z["sg"]**2,1))
t=time.process_time(); o=n.reconsider(); t=time.process_time()-t; now={i:right(i,z["e"]) for i,z in T.items()}; C={}
for i in T: k=("made wrong" if i in L else before[i],now[i]); C[k]=C.get(k,0)+1
print(dict(misses_of_the_false_laws=gone,outcome={f"{a} -> {b}":v for (a,b),v in C.items()},cpu=round(t,1),reconsidered=len(o)))
