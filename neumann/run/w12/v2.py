import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import time,numpy as np; from veil import *; from apart import first; from store import value,fit
W={"1":171,"0":1,"2":1,"1t":1}; K={("p",1):516,("e",1):4,("p",2):8,("s",1):1}
m=__import__(sys.argv[1]); only=[int(i) for i in sys.argv[3].split(",")] if len(sys.argv)>3 and sys.argv[3]!="-" else None; T=0; ok=near=0
for i,p in enumerate(m.load(sys.argv[2])):
    if only and i not in only or p["d"]>5 or p["d"]<2: continue
    X,Z,_=m.rows(p); XT,_,YT=m.rows(p,1000,0.,1); sg=first(X,Z)[2]; t=time.process_time(); R=behind(X,Z,sg,W,K,print if len(sys.argv)>4 else None); o=[]
    for c,f,e,w in R:
        e=fit(X,Z,e,30)[1]; o.append((float(np.mean((value(X,e)-Z)**2))/sg**2,np.nan_to_num(np.mean((value(XT,e)-YT)**2)/np.var(YT),nan=9,posinf=9),len(e.split()),w[1],w[0]))
    t=time.process_time()-t; T+=t; o.sort(key=lambda z:(z[0]>1.3,z[2])); ok+=bool(o) and o[0][0]<1.3 and o[0][1]<1e-5; near+=bool(o) and o[0][0]<1.3 and o[0][1]<1e-4
    print(i,p["d"],"%.2fs"%t,o and "chi %.2f off %.0e n %d %s | %s"%(o[0][0],o[0][1],o[0][2],o[0][3][:80],o[0][4]),"#",p["e"][:50],flush=True)
print(ok,near,T)
