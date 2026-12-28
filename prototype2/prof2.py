from core import *; from laws import LAWS,draw
S=float(sys.argv[1]); r=[]; OPS_="sq cube sqrt exp log sin cos tanh abs inv".split()
for i in range(24):
    X,Y=draw(i,3,1200); sx=np.sqrt(np.mean(X**2,0)); sy=Y.std(); t=time.process_time(); F,k=search(X[:400]/sx,Y[:400]/sy,X[400:]/sx,Y[400:]/sy,OPS_,S,seed=2); r.append((min(z["v"] for z in F),time.process_time()-t))
print("below 1e-12:",sum(a<1e-12 for a,_ in r),"below 1e-6:",sum(a<1e-6 for a,_ in r),"median log10 %.1f"%np.median([math.log10(a+1e-32) for a,_ in r]),"cpu %.0f"%sum(b for _,b in r))
