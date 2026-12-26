"""own languages of c1..c10 kept in a file, so that they are not worked out again"""
from lib2 import *; import pickle; from static2x import things; D={}
for r in R:
    w=r["world"]; p,W_,M,Z,X,A=own(w); m,P0=learn_(A); D[w]=dict(m=[dump(a)["machine"] for a in m],P0=P0,left=p["left"],need=r["need"],rows={n:[W_.ask(n,x) for x in X] for n in p["left"]},X=X,E={n:evidence(W_,n) for n in p["left"]},things=things(w,p,W_,Z)); print(w,len(P0),round(time.process_time()),flush=True)
pickle.dump(D,open(B_+"/run/own.pkl","wb"))
