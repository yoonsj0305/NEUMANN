"""The official stress-strain problem of LLM-SR (measured; rows of the authors). Conditions = temperatures. python3 official.py <seconds> <seed>
ID rows: temperatures that were met, other rows. OOD rows: a temperature never met -> only the description of the condition (its temperature) is known"""
import sys,json,os; from conditions import *; import data
sec,seed=float(sys.argv[1]),int(sys.argv[2]); d=data.stress(("train",)); l=discover(d,sec,seed=seed); T=d["U"][:,0]; o=dict(sec=sec,seed=seed,text=l.text,e=l.e,k=l.k,codes=l.codes,cpu=l.cpu,explained=l.explained and dict(text=l.explained["text"],err=l.explained["err"]))
print(l.text); print(l.explained and l.explained["text"])
for f in("test_id","test_ood"):
    a=np.genfromtxt(f"{data.SS}/stressstrain/{f}.csv",delimiter=",",names=True); x,t,y=[a[n] for n in a.dtype.names]; o[f]={}
    if l.explained: o[f]["described"]=nmse(foretell(l,x[:,None],t[:,None]),y)
    c=np.array([int(np.argmin(abs(T-v))) for v in t]); 
    if np.allclose(T[c],t): o[f]["met"]=nmse(predict(l,x[:,None],c),y); o[f]["net"]=nmse(l.net(x[:,None]/l.sx,c)*l.sy,y)
    else: # between the two temperatures around it
        i=np.clip(np.searchsorted(T,t),1,len(T)-1); w=(t-T[i-1])/(T[i]-T[i-1]); p=lambda k:predict(l,x[:,None],k); o[f]["between"]=nmse((1-w)*p(i-1)+w*p(i),y)
    print(f,o[f])
json.dump(o,open(f"run/official_{int(sec)}_{seed}{os.environ.get('TAG','')}.json","w"))
