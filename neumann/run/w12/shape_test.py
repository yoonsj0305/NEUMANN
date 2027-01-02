import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import json,numpy as np,axiom,one,shape,time; from apart import first
axiom.FEW=float(sys.argv[3]) if len(sys.argv)>3 else .1
O=json.load(open("/tmp/lab/w12/pat.json")); S=[(o["z"][0],o["z"][4]) for o in O if o["f"]<1e-5 and not o["z"][5] and all(a==1 and q=="p" for a,q in zip(o["z"][2],o["z"][1]))]; t=time.process_time(); P=shape.learn(S); print(len(S),P and {k:P[k] for k in("of","counting","seeing")},time.process_time()-t)
for w in sys.argv[1].split(","):
    m=__import__(w)
    for N in map(int,sys.argv[2].split(",")):
        for name,pr in(("none",None),("learned",P)):
            one.PRIOR=pr; r=q=0; t=time.process_time()
            for p in m.load("dev"):
                X,Z,_=m.rows(p,N); XT,_,YT=m.rows(p,1000,0.,1); R=axiom.relate(X,Z,.01*np.std(Z),{"1":171},{("p",1):516,("e",1):4,("p",2):8}); f=np.nan_to_num(np.mean((axiom.value(XT,R[0][2])-YT)**2)/np.var(YT),nan=9) if R else 9; r+=f<1e-5*400/N; q+=f<1e-4*400/N
            print(w,N,name,r,q,round(time.process_time()-t,1),flush=True)
