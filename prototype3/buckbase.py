"""The converter again: usual methods of system identification, trained on the first record and run freely on the second (its first 40 rows given). python3 buckbase.py"""
from buck import *; import itertools,json
(t,u,y),(tv,uv,yv)=load(); print("rows",len(t),len(tv),"step %.3g"%np.median(np.diff(t)),"V %.2f..%.2f"%(y.min(),y.max())); n=lambda u:(u-2.19)/(2.52-2.19); s=y.std(); m=y.mean(); U,Y,Uv,Yv=n(u),(y-m)/s,n(uv),(yv-m)/s; R=[]
def terms(P,deg): return [np.ones(len(P[0]))]+[np.prod([P[i] for i in c],0) for k in range(1,deg+1) for c in itertools.combinations_with_replacement(range(len(P)),k)]
def cols(U,Y,a,b,i): return [Y[i-k] for k in range(1,a+1)]+[U[i-k] for k in range(1,b+1)]
def free(w,U,Y,a,b,deg,start=40):
    z=Y.copy()
    for i in range(start,len(Y)):
        z[i]=float(np.dot(w,[float(np.ravel(q)[0]) for q in terms([np.array([c]) for c in cols(U,z,a,b,i)],deg)]))
        if not abs(z[i])<50: z[i:]=50; break
    return z
def err(z,Y,k=40): return float(np.sqrt(np.mean((z[k:]-Y[k:])**2))*s)
half=int(.7*len(Y))
for deg,lags in((1,(1,2,3,4,6)),(2,(1,2,3,4)),(3,(1,2))):
    for a in lags:
        for b in lags:
            for lam in(1e-8,1e-4,1e-2):
                i=np.arange(max(a,b),half); A=np.stack(terms(cols(U,Y,a,b,i),deg),1); w=np.linalg.solve(A.T@A+lam*len(i)*np.eye(A.shape[1]),A.T@Y[i])
                v=err(free(w,U[half-40:],Y[half-40:],a,b,deg),Y[half-40:]); i=np.arange(max(a,b),len(Y)); A=np.stack(terms(cols(U,Y,a,b,i),deg),1); w=np.linalg.solve(A.T@A+lam*len(i)*np.eye(A.shape[1]),A.T@Y[i]); R.append((deg,v,err(free(w,Uv,Yv,a,b,deg),Yv),a,b,lam,A.shape[1]))
sd=float(np.sqrt(np.mean((yv[40:]-yv[40:].mean())**2)))
for deg,nm in((1,"linear (ARX)"),(2,"polynomial of degree 2 (NARX)"),(3,"polynomial of degree 3 (NARX)")):
    q=[r for r in R if r[0]==deg]; b=min(q,key=lambda r:r[1]); c=min(q,key=lambda r:r[2]); print(f"{nm}: chosen on the first record -> second record {b[2]:.3f} V ({b[2]/sd:.3f}), {b[6]} numbers; the luckiest of {len(q)} {c[2]:.3f} V")
