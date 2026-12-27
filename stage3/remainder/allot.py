"""Which examples belong to one law? A learned picture of the inputs answers with bits: how much shorter the share is told when it is predicted, each example from the others.
What the picture is learned from: what the kept, checked laws make of the inputs (their length, first, last, sum). The structural part supplies the lessons, the picture ranks the shares."""
import numpy as np; from parts import *
def raw(x): x=list(x)[:12]; a=np.zeros(27); a[:len(x)]=[min(v,99)/10 for v in x]; a[12:12+len(x)]=1; a[24]=len(x)/6; a[25]=min(sum(x),500)/50; a[26]=1; return a
class Picture:
    def __init__(s,kind,laws,Xs,seed=0,steps=1500):
        """kind: net (learned), rand (the same net, not learned), lin (the inputs as they are)"""
        t=cpu(); s.kind=kind; r=np.random.default_rng(seed); A=np.array([raw(x) for x in Xs]); s.m,s.d=A.mean(0),A.std(0)+1e-6; A=(A-s.m)/s.d; s.W=r.normal(size=(27,64))/5; s.c=r.normal(size=64)/2
        if kind=="net" and laws:
            T=[]
            for k in laws:
                o=runs(k,Xs); T+=[[(-1 if z is None else f(z)) for z in o] for f in(len,lambda z:z[0] if z else -1,lambda z:z[-1] if z else -1,lambda z:min(sum(z),500))]
            T=np.array(T,float).T; T=np.sign(T)*np.log1p(abs(T)); T=(T-T.mean(0))/(T.std(0)+1e-6); T=T[:,T.std(0)>.5]; V=r.normal(size=(64,T.shape[1]))/8; P=[s.W,s.c,V]; M=[np.zeros_like(p) for p in P]; Q=[np.zeros_like(p) for p in P]
            for i in range(1,steps+1):
                b=r.integers(0,len(A),64); h=np.tanh(A[b]@P[0]+P[1]); e=(h@P[2]-T[b])/64; g=(e@P[2].T)*(1-h*h); G=[A[b].T@g,g.sum(0),h.T@e]
                for j in range(3): M[j]=.9*M[j]+.1*G[j]; Q[j]=.999*Q[j]+.001*G[j]**2; P[j]=P[j]-3e-3*(M[j]/(1-.9**i))/(np.sqrt(Q[j]/(1-.999**i))+1e-8)
            s.W,s.c=P[0],P[1]
        s.cpu=cpu()-t
    def see(s,X): A=(np.array([raw(x) for x in X])-s.m)/s.d; H=A if s.kind=="lin" else np.tanh(A@s.W+s.c); return np.hstack([H,np.ones((len(X),1))])
    def bits(s,X,masks):
        """for every share: bits saved by predicting each example's side from the other examples (leave one out, ridge)"""
        H=s.see(X); n=len(X); K=H@H.T; K=K/np.trace(K)*n; I=np.linalg.inv(K+.3*np.eye(n)); out=[]
        for m in masks:
            y=np.array([1. if m>>e&1 else -1. for e in range(n)]); p=y-(I@y)/np.diag(I); q=1/(1+np.exp(-np.clip(3*p*y,-20,20))); k=(y>0).mean(); out.append(float(np.log2(np.clip(q,1e-3,1)).sum()+n*(-(k*np.log2(k)+(1-k)*np.log2(1-k)) if 0<k<1 else 0)))
        return out
    def rule(s,led,P):
        if not P: return P
        b=s.bits(led.X[:led.n],[z[2] for z in P]); return [z for _,z in sorted(zip([-(z[0]+w) for z,w in zip(P,b)],P),key=lambda q:q[0])]
