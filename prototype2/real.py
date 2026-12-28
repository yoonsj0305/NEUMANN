"""Measured tables. python3 real.py <neumann|p1|operon> <seconds> <lane> <of> [names]      three random quarters hidden, and once the outermost fifth of the rows"""
import sys,os; M=sys.argv[1] if __name__=="__main__" else ""; H0=os.path.dirname(os.path.abspath(__file__)); P1=M=="p1"
if P1: sys.path.insert(0,H0+"/../discovery"); sys.path.remove(H0) if H0 in sys.path else None
from core import *; import csv
def R_(f): return list(csv.DictReader(open(os.environ.get("RDATA","/home/claude/vincentarelbundock/Rdatasets/csv")+f"/{f}.csv")))
def load(f,xs,y,lab=None,sel=lambda r:True,logy=False):
    o=[]
    for r in R_(f):
        try:
            if sel(r): o.append([float(r[x]) for x in xs]+[float(r[y])])
        except ValueError: pass
    a=np.array(o); return a[:,:-1],np.log(a[:,-1]) if logy else a[:,-1],lab or xs
def ss():
    o,N,y=official("stressstrain"); X=np.concatenate([o[k][0] for k in("train","test_id")]); Y=np.concatenate([o[k][1] for k in("train","test_id")]); return X,Y,N
def nelson():
    from pathlib import Path; t=open(os.environ.get("NIST","/home/claude/lmfit/lmfit-py/NIST_STRD")+"/Nelson.dat").read(); a=np.array([[float(z) for z in l.split()] for l in t[t.rfind("Data:"):].splitlines()[1:] if len(l.split())>=3]); return a[:,1:],np.log(a[:,0]),["weeks","celsius"]
TABLES={"stress of aluminium":ss,"concrete strength":lambda:load("modeldata/concrete",["cement","blast_furnace_slag","fly_ash","water","superplasticizer","coarse_aggregate","fine_aggregate","age"],"compressive_strength"),
"earthquake attenuation":lambda:load("datasets/attenu",["mag","dist"],"accel",logy=True),"timber volume":lambda:load("datasets/trees",["Girth","Height"],"Volume"),"viscometer":lambda:load("MASS/stormer",["Viscosity","Wt"],"Time"),"rubber wear":lambda:load("MASS/Rubber",["hard","tens"],"loss"),
"engine exhaust":lambda:load("lattice/ethanol",["C","E"],"NOx"),"blood dialyzer":lambda:load("nlme/Dialyzer",["QB","pressure"],"rate"),"car fuel":lambda:load("ISLR/Auto",["displacement","horsepower","weight","acceleration","year"],"mpg"),"hill races":lambda:load("DAAG/hills2000",["dist","climb"],"time"),"insulation breakdown":nelson,"computer speed":lambda:load("MASS/cpus",["syct","mmin","mmax","cach","chmin","chmax"],"perf",logy=True)}
def splits(X):
    n=len(X); z=(X-X.mean(0))/(X.std(0)+1e-12); m=np.sqrt((z**2).mean(1)); out=[]
    for s in range(3): q=np.random.default_rng(100+s).permutation(n); out.append((f"random{s}",q[n//4:],q[:n//4]))
    o=np.argsort(m); out.append(("edge",o[:-n//5],o[-n//5:])); return out
if __name__=="__main__":
    sec,lane,of=float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); names=sys.argv[5].split(",") if len(sys.argv)>5 else list(TABLES); J=[(n,k) for n in TABLES if any(n.startswith(a) for a in names) for k in range(4)]; tag=os.environ.get("TAG","")
    for i,(nm,k) in enumerate(J):
        F=f"{H0}/run/real_{M}{tag}_{nm.replace(' ','-')}_{k}.json"
        if i%of!=lane or os.path.exists(F): continue
        X,Y,v=TABLES[nm](); sp,a,b=splits(X)[k]
        if M=="operon": from operon import run; P,tx,cp=run(X[a],Y[a],sec,1); fl=None; z={}
        else:
            from neumann import solve; kw={} if P1 else {}; z=solve(X[a],Y[a],list(v),sec=sec,seed=1,log=(lambda t:print(t,flush=True)) if os.environ.get("V") else (lambda t:None),**kw); P,tx,cp=z["predict"],z["text"],z["cpu"]; fl=z.get("floor")
        p_=P(X[b]); e=nmse(np.where(np.isfinite(p_),p_,1e9),Y[b]); f_=z['full'](X[b]) if M=='neumann' and 'full' in z else p_; json.dump(dict(full=nmse(np.where(np.isfinite(f_),f_,1e9),Y[b]),table=nm,split=sp,method=M+tag,test=e,cpu=cp,text=tx,len=len(tx),floor=fl),open(F,"w")); print(f"{M+tag:9s} {nm:24s} {sp:8s} hidden rows {e:.4f} cpu {cp:.0f}  {tx[:170]}",flush=True)
