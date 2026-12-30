"""What wrong knowledge does: python3 test/wrong.py <out.json>
1. a wrong law of changes is in the store: is it noticed before it is relied on, and what does it cost?
2. the only law known is the wrong one for the rows at hand (few and rough): is it taken all the same, and how much is lost?
3. a law that is contradicted under its own names is put out of use"""
import sys,os,json,time,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]; from neumann import *; O=[]; quiet=lambda *a:None
n=Neumann("")
for text in("-s*t*(-K + k)","-s*t*(-K + k)/(-K*R + R*k + 1)","-s*t*(-K + k)/(-K*R + R*k - 1)"):
    n.store.facts["changes"]=dict(text=text,used=["K","R","k","s","t"],cost=0.,on=True,held=9,failed=0,seen=["a mistake"],rows=0); t=time.process_time(); L=n.changes("frame",quiet); o=dict(was=text,now=L.text,cpu=time.process_time()-t); O.append(o); print(o,flush=True)
law0=lambda P,s,l:1000*l*(P*1e3/s/200e3+2e-3*(P*1e3/s/400)**5); R=((20,180),(300,900),(1,4)); n=Neumann(""); m=Neumann(""); r=np.random.default_rng(1); X=np.stack([r.uniform(a,b,1500) for a,b in R],1); print(n.see(X,law0(*X.T),["pull","section","length"],frm="bars"))
other={"square":lambda P,s,l:l*(P/s*9)**2,"root":lambda P,s,l:l*np.sqrt(P/s),"beam":lambda P,s,l:P*l**3/s,"soft":lambda P,s,l:l*P/(s+400-2*P),"exp":lambda P,s,l:l*np.exp(P/s*9),"sum":lambda P,s,l:P/s*40+l,"the same":law0}
for nm,f in other.items():
    for rows in(20,50):
        e={"knows a wrong law":[],"knows nothing":[]}; took=0
        for sd in range(5):
            r=np.random.default_rng(50*rows+sd); X=np.stack([r.uniform(a,b,rows) for a,b in R],1); Y=f(*X.T); Y=Y+.03*np.std(Y)*r.normal(size=rows); XT=np.stack([r.uniform(a,b,2000) for a,b in R],1)
            for who,M in(("knows a wrong law",n),("knows nothing",m)): a=M.see(X,Y,["pull","section","length"],keep=False,sec=4.); p=a(XT); e[who].append(float(nmse(p,f(*XT.T))) if np.all(np.isfinite(p)) else 9.); took+=who!="knows nothing" and any("known from" in h for h in a.how)
        o=dict(truth=nm,rows=rows,took_it=took,of=5,**{k:float(np.median(v)) for k,v in e.items()}); O.append(o); print({k:(float("%.2g"%v) if isinstance(v,float) else v) for k,v in o.items()},flush=True)
L=[l for D in n.store.laws.values() for l in D][0]; print("before:",L["held"],L["failed"],L["on"])
for k in range(int(L["held"])+1): X=np.stack([np.random.default_rng(k+70).uniform(a,b,1500) for a,b in R],1); n.see(X,other["soft"](*X.T),["pull","section","length"],frm="other bars")
print("contradicted under its own names:",L["held"],L["failed"],"in use:",L["on"]); O.append(dict(held=L["held"],failed=L["failed"],on=L["on"])); json.dump(O,open(sys.argv[1],"w"),indent=0)
