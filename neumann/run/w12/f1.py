import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import time,numpy as np; from fewer import *; from veil import behind; from axiom import relate; from apart import first; from store import value,fit
W={"1":171,"0":1,"2":1,"1t":1}; K={("p",1):516,("e",1):4,("p",2):8,("s",1):1}
def solve(X,Y,sg,log):
    R=relate(X,Y,sg,W,K,log); R=[(*z[:3],z[3]) for z in R]
    if (not R or R[0][1]>1.3) and X.shape[1]>1: R+=behind(X,Y,sg,W,K,log)
    return sorted(R,key=lambda z:z[0])
m=__import__(sys.argv[1]); only=[int(i) for i in sys.argv[3].split(",")] if len(sys.argv)>3 and sys.argv[3]!="-" else None; T=0; ok=near_=told=0
for i,p in enumerate(m.load(sys.argv[2])):
    if only and i not in only: continue
    X,Z,_=m.rows(p); XT,_,YT=m.rows(p,1000,0.,1); sg=first(X,Z)[2]; t=time.process_time(); R=lesser(X,Z,sg,solve,print if len(sys.argv)>4 else None); o=[]
    for c,f,e,w in R[:2]:
        e=fit(X,Z,e,30)[1]; f=float(np.mean((value(X,e)-Z)**2))/sg**2; o.append((c,f,np.nan_to_num(np.mean((value(XT,e)-YT)**2)/np.var(YT),nan=9,posinf=9),len(e.split()),w))
    t=time.process_time()-t; T+=t; o=[z for z in o if z[1]<1.3]; told+=bool(o); ok+=bool(o) and o[0][2]<1e-5; near_+=bool(o) and o[0][2]<1e-4
    print(i,p["d"],"%.2fs"%t,o and "chi %.2f off %.0e n %d %s"%(o[0][1],o[0][2],o[0][3],o[0][4]),"#",p["id"][-30:],flush=True)
print(told,ok,near_,T)
