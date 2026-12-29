"""The official stress-strain problem of LLM-SR (measured). Conditions = temperatures. python3 official.py <seconds> <seed>
ID: other rows of temperatures that were met. OOD: a temperature never met, only described"""
import sys,json; from principle import *; import data
sec,seed=float(sys.argv[1]),int(sys.argv[2]); d=data.stress(("train",)); l=understand(d,sec,seed=seed,log=lambda s:None); T=d["U"][:,0]; tell(l); o=dict(sec=sec,seed=seed,text=l.text,k=l.k,held=l.held,open=l.open,cpu=l.cpu,explains=[(e["text"],w) for e,w in l.explains])
for f in("test_id","test_ood"):
    a=np.genfromtxt(f"{data.SS}/stressstrain/{f}.csv",delimiter=",",names=True); x,t,y=[a[n] for n in a.dtype.names]; X=x[:,None]; o[f]={}; m,s=foretell_many(l,X,t[:,None]); o[f]["described"]=nmse(m,y); o[f]["one"]=nmse(foretell(l,X,t[:,None]),y)
    c=np.array([int(np.argmin(abs(T-v))) for v in t])
    if np.allclose(T[c],t): m,lo,hi=foresee(l,X,c); o[f]["met"]=nmse(m,y); o[f]["covered"]=float(np.mean((y>=lo)&(y<=hi)))
    print(f,o[f])
json.dump(o,open(f"run/official_{int(sec)}_{seed}.json","w"),default=float)
