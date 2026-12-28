"""What the network finds in a table before any law is known. python3 invariants.py"""
import numpy as np,time,laws,laws2,laws3,structure
def one(L,draw,key,sec=21):
    i=[k for k,l in enumerate(L) if key in l[0]][0]; X,Y=draw(i,1,2000)[:2]; s=np.sqrt(np.mean(X**2,0)); X=X/s; Y=Y/np.sqrt(np.mean(Y**2)); print(L[i][0],"("+L[i][1]+")",flush=True); t=time.process_time(); structure.reduce(X[:1600],Y[:1600],X[1600:],Y[1600:],names=L[i][1].split(),sec=sec); print("  %.0f s"%(time.process_time()-t),flush=True)
if __name__=="__main__":
    for k in("reduced frequency","distance from force"): one(laws.LAWS,laws.draw,k)
    for k in("finned","two inhibitors","Antoine","impedance"): one(laws2.LAWS,laws2.draw,k)
