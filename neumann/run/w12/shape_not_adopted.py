"""What do relations look like that came true? Which products of quantities stand above the line and which below it is not told by anybody. A small network looks at the relations that proved themselves: for every product that could stand in one, given which others do, does it? What it has learned is a price: a product that belongs to what is there already is cheap, one that never stood so is dear. The rows decide; where they leave two relations almost equal, the likelier one is taken. It learns from its own laws only, and is believed only if it foretells the shapes of laws kept aside better than counting by size does."""
import math,itertools,numpy as np
FULL=2
def tables(d,_={}):
    if d not in _:
        M=np.array(list(itertools.product((0,1),repeat=d))); D=(M[:,None]!=M[None]).sum(2)==1; up=D&(M.sum(1)[:,None]<M.sum(1)[None]); _[d]=(M,up.astype(float),up.T.astype(float))
    return _[d]
def looks(keep,d):
    """-> for each product above, then below the line: how it stands among the others"""
    M,sup,sub=tables(d); m=len(M); k=np.asarray(keep,float).reshape(-1,m)[:2]; n=M.sum(1); o=[]
    for s in(0,1):
        a,b=k[s],k[1-s]; others=a.sum()-a; f=lambda Q,v:(Q@v)/np.maximum(Q.sum(1),1)
        o.append(np.stack([np.full(m,s),n/d,n==0,n==d,np.full(m,d/4),np.minimum(others,6)/3,np.full(m,min(b.sum(),6)/3),f(sub,a),f(sup,a),b,f(sub,b),f(sup,b),f(sub,a)*(sub.sum(1)>0)*(others>0),(sub@a>0)*1.,(sup@a>0)*1.,(others==0)*1.],1))
    return np.concatenate(o)
def logit(P,X): return (np.tanh(((X-P["m"])/P["s"])@P["A"]+P["a"])@P["B"]+P["b"])[:,0]
def learn(S,seed=0,h=8,steps=500,lr=.02,l2=2e-3):
    """S: [(keep, number of quantities)] of relations that came true, oldest first -> network or None"""
    S=[z for z in S if z[1]>1]
    if len(S)<12: return None
    g=np.random.default_rng(seed)
    def rows(S):
        X=[];y=[];w=[]
        for k,d in S: X.append(looks(k,d)); y.append(np.asarray(k[:2*2**d],float)); w.append(np.full(len(y[-1]),1/math.sqrt(len(y[-1]))))
        return np.concatenate(X),np.concatenate(y),np.concatenate(w)
    def fit(S):
        X,y,w=rows(S); w=w/w.sum(); P=dict(A=g.normal(size=(X.shape[1],h))*.3,a=np.zeros(h),B=np.zeros((h,1)),b=np.array([math.log(y.mean()/(1-y.mean()))])); m,s=X.mean(0),X.std(0)+.05; X=(X-m)/s; U={k:np.zeros_like(v) for k,v in P.items()}; V={k:np.zeros_like(v) for k,v in P.items()}
        for i in range(1,steps+1):
            H=np.tanh(X@P["A"]+P["a"]); e=((1/(1+np.exp(-(H@P["B"]+P["b"])[:,0]))-y)*w)[:,None]; q=(e@P["B"].T)*(1-H*H); G=dict(A=X.T@q+l2*P["A"],a=q.sum(0),B=H.T@e+l2*P["B"],b=e.sum(0))
            for k in P: U[k]=.9*U[k]+.1*G[k]; V[k]=.99*V[k]+.01*G[k]**2; P[k]=P[k]-lr*(U[k]/(1-.9**i))/(np.sqrt(V[k]/(1-.99**i))+1e-8)
        return dict(P,m=m,s=s)
    def count(S): # what counting says: by side and size
        C={}
        for k,d in S:
            n=tables(d)[0].sum(1)
            for s in(0,1):
                for a,b in zip(n,np.asarray(k).reshape(-1,2**d)[s]): z=C.setdefault((s,min(a,3)if a<d else 9),[1.,4.]); z[0]+=b; z[1]+=1
        return C
    loss=lambda p,y:-np.sum(y*np.log(p+1e-9)+(1-y)*np.log(1-p+1e-9)); k=max(3,len(S)//5); I=np.arange(len(S)); aside=[S[i] for i in I[-k:]]; rest=[S[i] for i in I[:-k]]; P=fit(rest); C=count(rest); a=b=0.
    for kp,d in aside:
        y=np.asarray(kp[:2*2**d],float); b+=loss(1/(1+np.exp(-logit(P,looks(kp,d)))),y); n=tables(d)[0].sum(1); a+=loss(np.array([(lambda z:z[0]/z[1])(C.get((s,min(v,3)if v<d else 9),[1.,4.])) for s in(0,1) for v in n]),y)
    if b>=a: return None
    return dict({k:np.round(v,4).tolist() for k,v in fit(S).items()},of=len(S),counting=round(a/k,2),seeing=round(b/k,2))
def prices(P,keep,d):
    """what each product costs beyond its number, in nats: how much less likely it is to stand there than not"""
    z=-logit({k:np.asarray(P[k]) for k in("A","a","B","b","m","s")},looks(keep,d)); z=np.clip(z,-FULL,4.); return z if len(keep)==len(z) else np.r_[z,np.zeros(len(keep)-len(z))]
