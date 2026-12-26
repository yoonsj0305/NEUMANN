"""the 26 directions of box-0 once more, only to choose the one-step kernel (development)"""
import pickle,json,time; from kern import *; D=pickle.load(open("run/own.pkl","rb")); TH=[dict(z,world=w) for w in D for z in D[w]["things"]]; B0=json.load(open("run/box0.json")); print("same as box-0",[(z["world"],z["k"],z["a"],z["b"]) for z in TH]==[(q["world"],q["thing"],q["a"],q["b"]) for q in B0])
print("network then",np.mean([q["arms"]["network"]["right"] for q in B0]))
for kind,ridge in(("linear",.01),("deep",.0001),("deep",.003),("deep",.03)):
    t=time.process_time(); r=[]; f=0; T=set()
    for z in TH:
        U=list(z["Ta"]); FA=seeall(U); I=solve_(FA,kind,ridge); Q=[u for u in z["Tb"] if u not in z["Ta"]]; P=read(kernel(seeall(Q),FA,kind)@(I@out_([z["Ta"][u] for u in U]))); e=np.mean([a==z["Tb"][u] for a,u in zip(P,Q)]); r.append(e)
        if e>=.12: T.add((z["world"],z["k"]))
    print(kind,ridge,"mean right",round(float(np.mean(r)),3),"things over .12",len(T),"first ten",np.round(r[:10],2),"cpu",round(time.process_time()-t,2))
