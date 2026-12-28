from core import *
d=sys.argv[1]; S=float(sys.argv[2]); o,N,y=official(d); X,Y=o["train"]; r=np.random.default_rng(0); q=r.permutation(len(Y)); n=300; tr,va=q[:n],q[n:n+500]; sx=np.sqrt(np.mean(X**2,0)); sy=Y.std()
F,k=search(X[tr]/sx,Y[tr]/sy,X[va]/sx,Y[va]/sy,"sq cube sqrt exp log sin cos tanh abs inv".split(),S,seed=int(sys.argv[3]) if len(sys.argv)>3 else 0); print(d,"tried",k)
for z in F: print(z["n"],"%.2e %.2e"%(z["f"],z["v"]),"ID %.2e OOD %.2e"%tuple(nmse(value(o[t][0]/sx,z["e"])*sy,o[t][1]) for t in("test_id","test_ood")),say(z["e"],[f"{a}/{s:.3g}" for a,s in zip(N,sx)])[:170])
