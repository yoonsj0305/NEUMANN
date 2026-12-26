"""A concept worked out in one step: every question is compared with every question seen (a kernel of a wide untrained network, or of a plain linear one), and all tables over the same questions share the work."""
import numpy as np
NP,NO=9,12
def seeall(U):
    n=len(U); F=np.zeros((n,2,NP,5),np.float32); G_=np.zeros((n,22),np.float32)
    for k,u in enumerate(U):
        m=len(u)
        for i in range(NP): F[k,0,i,u[i] if i<m else 4]=1; F[k,1,i,u[m-1-i] if i<m else 4]=1
        G_[k,min(m,11)]=1; G_[k,12]=m%2; G_[k,13]=m/8.
        for a in range(4): G_[k,14+a]=u.count(a)/4.; G_[k,18+a]=a in u
    return np.concatenate([F.reshape(n,-1),G_],1)
def kernel(A,B,kind,deep=3):
    K=A@B.T/ A.shape[1]
    if kind=="linear": return K
    a=np.sqrt((A*A).mean(1)); b=np.sqrt((B*B).mean(1)); s=np.outer(a,b); c=np.clip(K/s,-1,1)
    for _ in range(deep): t=np.arccos(c); c=np.clip((np.sin(t)+(np.pi-t)*c)/np.pi,-1,1)
    return c
def out_(V):
    """answers as what stands at each place, end included"""
    Y=np.zeros((len(V),NO,5),np.float32)
    for k,v in enumerate(V):
        for i in range(NO): Y[k,i,v[i] if i<len(v) else 4]=1
    return Y.reshape(len(V),-1)-.2
def solve_(FA,kind,ridge): K=kernel(FA,FA,kind); return np.linalg.inv(K+ridge*np.trace(K)/len(K)*np.eye(len(K)))
def read(Z):
    l=Z.reshape(len(Z),NO,5).argmax(2); out=[]
    for r in l: k=np.nonzero(r==4)[0]; out.append(tuple(int(a) for a in r[:k[0] if len(k) else NO]))
    return out
