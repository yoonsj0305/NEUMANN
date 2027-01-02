import sys; H="/home/claude/neumann/neumann"; sys.path[:0]=[H,H+"/test"]
import warnings; warnings.filterwarnings("ignore"); import itertools,time,numpy as np; from veil import *; from apart import first
def steep(X,y,sg,deg=3):
    """how many per cent the answer moves with one per cent of each quantity, at every row"""
    L=np.log(X); s=L.std(0)+1e-9; m=L.mean(0); U=(L-m)/s; d=X.shape[1]; M=[c for k in range(deg+1) for c in itertools.combinations_with_replacement(range(d),k)]
    A=np.stack([np.prod(U[:,list(c)],1) if c else np.ones(len(U)) for c in M],1); w=y/sg; z=np.log(y); Q=A*w[:,None]; c=np.linalg.solve(Q.T@Q+1e-3*np.eye(A.shape[1])*np.trace(Q.T@Q)/A.shape[1]*1e-3,Q.T@(z*w)); E=np.zeros((len(U),d))
    for j in range(d):
        for a,C in zip(c,M):
            k=C.count(j)
            if k: r=list(C); r.remove(j); E[:,j]+=a*k*(np.prod(U[:,r],1) if r else 1.)
    return E/s
m=__import__(sys.argv[1])
for i in map(int,sys.argv[2].split(",")):
    p=m.load("dev")[i]; X,Z,_=m.rows(p); d=p["d"]
    if np.any(Z<=0): print(i,"signs",p["d"],p.get("name",""),p["e"][:60]); continue
    t=time.process_time(); E=steep(X,Z,first(X,Z)[2]); e=E-E.mean(0); v,V=np.linalg.eigh(e.T@e/len(e)); print(i,np.round(np.sqrt(np.maximum(v,0)),3),"dir",np.round(V[:,-1]/np.abs(V[:,-1]).max(),2),"mean",np.round(E.mean(0),2),p["d"],str(p.get("d_",""))[:5],p["id"],round(time.process_time()-t,3),p["e"][:70])
