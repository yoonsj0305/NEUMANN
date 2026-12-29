"""The same what-if questions on Net3, answered by others. python3 whatifbase.py <seed>
textbook: the engineer's pipe law (Hazen-Williams) and the consumption written on the map. learned: a neural network that saw N true experiments, closures and all (NEUMANN saw 24 ordinary states and no closure)"""
import sys,json; from netlearn import *; from sklearn.neural_network import MLPRegressor; from sklearn.linear_model import Ridge
seed=int(sys.argv[1]); w=World("water Net3"); W=w.what; o=json.load(open(f"run/pipes_{seed}.json")); base,Q=questions(w,seed); nodes=[n for n in W["nodes"] if n in W["demand"]]; H=lambda r:np.array([r["head"][n] for n in nodes]); D=list(W["demand"]); L=[l["name"] for l in W["links"]]; TK=list(W["tanks"]); lv={t:W["fixed"][t]-W["elevation"][t] for t in TK}
def vec(q): return np.r_[[q.get("demand",{}).get(d,q.get("demand",{}).get("*",1.))*W["demand"][d]*20 for d in D],[1. if l in q.get("closed",()) else 0. for l in L],[1. if "10" in q.get("opened",()) else 0.],[(q.get("tank",{}).get(t,lv[t])-lv[t])/3 for t in TK]]
truth=[]
for k,q in Q:
    t=w.ask(**q); h=H(t); S=Whole(W,o); a=S.ask(**q)
    if t["ok"] and h.min()>-50 and a["ok"]: truth.append((k,q,h,H(a)))
b=H(base); rms=lambda A,B:float(np.sqrt(np.mean((np.array(A)-np.array(B))**2))); T=[t[2] for t in truth]; R=dict(questions=len(truth),nothing=rms([b]*len(T),T),neumann=rms([t[3] for t in truth],T)); hw=lambda q,u:10.667*u[0]*q**1.852/(u[2]**1.852*u[1]**4.871)
for nm,k in(("textbook, consumption from the map",dict(o,own=None,drawn=1.)),("textbook, consumption as NEUMANN found it",dict(o,own=None))): S=Whole(W,k,law=hw); R[nm]=rms([H(S.ask(**t[1])) for t in truth],T)
r=np.random.default_rng(seed+5); op=[l["name"] for l in W["links"] if l["kind"]=="pipe" and l["open"] and l["length"]>5]; X=[];Y=[]
while len(X)<3000:
    s=states(w,1,int(r.integers(1e9)))[0]; s["closed"]=list(r.choice(op,int(r.choice([0,1,1,2])),replace=False)); t=w.ask(**s)
    if t["ok"] and H(t).min()>-50: X.append(vec(s)); Y.append(H(t))
X,Y=np.array(X),np.array(Y); m,sd=Y.mean(0),Y.std(0).mean()+1e-9
for N in(100,300,1000,3000):
    e=[]
    for z in range(2): M=MLPRegressor(hidden_layer_sizes=(256,256),alpha=1e-3,max_iter=400 if N<=1000 else 150,early_stopping=N>=300,random_state=z).fit(X[:N],(Y[:N]-m)/sd); e.append(rms([M.predict(vec(t[1])[None])[0]*sd+m for t in truth],T))
    R[f"neural network after {N} true experiments"]=min(e)
R["ridge after 3000"]=rms([Ridge(1.).fit(X,Y).predict(vec(t[1])[None])[0] for t in truth[:1]]*len(T),T) if False else None
for k,v in R.items(): print(f"  {k}: {v if not isinstance(v,float) else round(v,3)}")
json.dump(R,open(f"run/whatifbase_{seed}.json","w"))
