"""Is it the same law when other rows are seen? The laws found from two different random three quarters of a table are laid over each other: rms distance over all rows, and past the range (the last value of x up to 1.3 times), in units of the spread of y. python3 stable.py"""
import json,re,numpy as np,data; from shared import *; from compare import hide; from conditions import frame
def opfun(t):
    t=re.sub(r"X(\d+)",lambda m:f"Z[:,{int(m.group(1))-1}]",t.replace("^","**")); env={k:getattr(np,k) for k in("sin","cos","exp","log","sqrt","tanh","abs","square","cbrt")}; env.update(pow=np.power,Z=None); return lambda Z:eval(t,{**env,"Z":Z})*np.ones(len(Z))
O={}; k_={}
for nm in data.T:
    d=data.T[nm](); n_=len(d['y']); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; sd=y.std(); far=np.array([X[c==g,0].max() for g in range(G)]); XF=np.concatenate([X,(far[c]*(1+.3*np.random.default_rng(0).random(len(c))))[:,None]]) ; cF=np.r_[c,c]
    for M in("p3","p3k","operon"):
        P=[]
        for s in(1,2):
            r=json.load(open(f"run/cmp_{M}_{nm.replace(' ','-')}_60_{s}.json"))["random"]; h=hide(y,c,G,s); a=~h
            if M=="operon":
                try: f=opfun(r["text"]); q=f(np.c_[XF,cF]); e=nmse(q[:len(y)][h],y[h]); ok=abs(e-r["test"])<.05*r["test"]+1e-3
                except Exception as z: ok=False; q=np.full(len(XF),np.nan)
                if not ok: print("  text of operon does not reproduce its test",nm,s); q=q*np.nan
            else:
                sx,sy=frame(X[a],y[a]); k=r["e"]; f_e=[z for z in [r["e"]]][0]; from conditions import settle
                best=None
                from knowledge import starts
                for z in starts(f_e,np.random.default_rng(0),24): # only the five first digits were kept: settle the numbers again until the law on record is met
                    g=settle(X[a]/sx,y[a]/sy,c[a],G,z,80)[0]; q=value(XF/sx,cF,G,g)*sy; e=abs(np.log(nmse(q[:n_][h],y[h])/r["test"]))
                    if best is None or e<best[0]: best=(e,q)
                    if e<.02: break
                if best[0]>.1: print("  not met again:",nm,M,s,"%.2f"%best[0]); best=(0,best[1]*np.nan)
                q=best[1]
            P.append(q)
        n=len(y); u=np.clip(P[0]-P[1],-50*sd,50*sd); O[nm,M]=(np.sqrt(np.mean(u[:n]**2))/sd,np.sqrt(np.mean(u[n:]**2))/sd)
T=list(data.T); print("table".ljust(22)+"in range: p3 p3k operon | past it: p3 p3k operon")
for nm in T: print(nm.ljust(22)+" ".join("%8.3f"%O[nm,m][0] for m in("p3","p3k","operon"))+"  |"+" ".join("%8.3f"%O[nm,m][1] for m in("p3","p3k","operon")))
for i,w in enumerate(("in range","past it")): print(w,{m:round(float(np.nanmedian([O[t,m][i] for t in T])),3) for m in("p3","p3k","operon")},"nearer than operon: p3 %d p3k %d of %d"%tuple([sum(O[t,m][i]<O[t,"operon"][i] for t in T) for m in("p3","p3k")]+[sum(np.isfinite(O[t,"operon"][i]) for t in T)]))
same=lambda m:sum(shape(json.load(open(f"run/cmp_{m}_{t.replace(' ','-')}_60_1.json"))["random"]["e"])==shape(json.load(open(f"run/cmp_{m}_{t.replace(' ','-')}_60_2.json"))["random"]["e"]) for t in T); print("word for word the same form from both: p3",same("p3"),"p3k",same("p3k"),"of",len(T))

K=lambda m,t,s,q:json.load(open(f"run/cmp_{m}_{t.replace(' ','-')}_60_{s}.json"))["random"][q]
for m in("p3","p3k"): print(m,"as many differing numbers from both samples:",sum(K(m,t,1,"k")==K(m,t,2,"k") for t in T),"of 16;",{t:(K(m,t,1,"k"),K(m,t,2,"k")) for t in T if K(m,t,1,"k")!=K(m,t,2,"k")})
print("the network's count:",sum(K("p3",t,1,"codes")==K("p3",t,2,"codes") for t in T),"of 16")
