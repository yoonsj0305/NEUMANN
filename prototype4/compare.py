"""Measured tables where one phenomenon was seen under several conditions; the same hidden rows as prototype 3.  python3 compare.py <method> <seconds> <lane> <of> <seeds> [tables] ; TAG in the environment names a variant
   p4: this prototype   p4k: with what the other tables taught (common.py)   gp: hierarchical Gaussian process (one curve for all plus one for each condition), the usual strong method that also gives intervals"""
import sys,os,json,time,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import data; from shared import nmse
def hide(y,c,G,seed):
    r=np.random.default_rng(seed); h=np.zeros(len(y),bool)
    for g in range(G): i=np.flatnonzero(c==g); h[r.choice(i,max(1,int(round(.25*len(i)))),replace=False)]=True
    return h
def edge(X,c,G):
    h=np.zeros(len(X),bool)
    for g in range(G): i=np.flatnonzero(c==g); h[i[np.argsort(X[i,0])[-max(1,int(round(.2*len(i)))):]]]=True
    return h
def interval(y,m,lo,hi,a=.05): # coverage, mean width, interval score (width plus fines for misses), in units of the spread of y
    s=np.std(y)+1e-300; w=hi-lo; f=w+2/a*np.maximum(lo-y,0)+2/a*np.maximum(y-hi,0); return dict(cover=float(np.mean((y>=lo)&(y<=hi))),width=float(np.mean(w)/s),score=float(np.mean(f)/s))
def gp(X,y,c,G,Xt,ct,seed=0):
    from scipy.optimize import minimize; from scipy.linalg import cho_factor,cho_solve; best=None; m,s=y.mean(),y.std(); t=(y-m)/s; x0=X[:,0]; logs=[False]+([True] if x0.min()>=0 and x0.max()>0 else [])
    if len(y)>700: i=np.sort(np.random.default_rng(seed).choice(len(y),700,replace=False)); X,t,c=X[i],t[i],c[i]
    for lg in logs:
        f=lambda X:np.concatenate([np.log(X[:,:1]+.02*x0.max()) if lg else X[:,:1],X[:,1:]],1); A=f(X); mu,sd=A.mean(0),A.std(0)+1e-12; A=(A-mu)/sd; B=(f(Xt)-mu)/sd; D=lambda P,Q:np.sqrt(np.maximum(((P[:,None]-Q[None])**2).sum(-1),1e-12)); mat=lambda r:(1+5**.5*r+5/3*r*r)*np.exp(-5**.5*r); same=lambda a,b:(a[:,None]==b[None])*1.; DA=D(A,A); SA=same(c,c)
        def K(p,d,q,P,Q): e=np.exp(p); return e[0]*mat(d/e[1])+q*(e[2]*mat(d/e[3])+e[4]+e[5]*(P@Q.T))
        def nll(p):
            try: L=cho_factor(K(p,DA,SA,A,A)+(np.exp(p[6])+1e-8)*np.eye(len(t)),lower=True)
            except Exception: return 1e9
            return .5*t@cho_solve(L,t)+np.log(np.diag(L[0])).sum()+.02*np.sum(p**2)
        for z in(np.log([1,1,.1,1,.1,.05,.02]),np.log([1,.5,.5,2,.3,.3,.1])):
            r=minimize(nll,z,method="L-BFGS-B",bounds=[(-9,4)]*7,options=dict(maxiter=60))
            if best is None or r.fun<best[0]: best=(r.fun,r.x,A,B,DA,SA,D,same,K,lg)
    _,p,A,B,DA,SA,D,same,K,lg=best; L=cho_factor(K(p,DA,SA,A,A)+(np.exp(p[6])+1e-8)*np.eye(len(t)),lower=True); k=K(p,D(B,A),same(ct,c),B,A); mm=k@cho_solve(L,t); e=np.exp(p); v=e[0]+e[2]+e[4]+e[5]*(B**2).sum(1)+e[6]-np.einsum("ij,ji->i",k,cho_solve(L,k.T)); h=1.96*np.sqrt(np.maximum(v,1e-12)); return mm*s+m,(mm-h)*s+m,(mm+h)*s+m,"log" if lg else "lin"
if __name__=="__main__":
    M,sec,lane,of=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); seeds=[int(s) for s in sys.argv[5].split(",")]; tag=os.environ.get("TAG",""); src=data.NEW if os.environ.get("NEW") else data.T; T=sys.argv[6].replace("_"," ").split(",") if len(sys.argv)>6 else list(src); jobs=[(t,s) for t in T for s in seeds]
    for i,(nm,seed) in enumerate(jobs):
        f=f"{H}/run/cmp_{M}{tag}_{nm.replace(' ','-')}_{int(sec)}_{seed}.json"
        if i%of!=lane or os.path.exists(f): continue
        d=src[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; o=dict(table=nm,seed=seed,method=M+tag)
        for part in("random","edge"):
            h=hide(y,c,G,seed) if part=="random" else edge(X,c,G); a=~h; t0=time.process_time()
            if part=="edge" and M=="gp" and seed>seeds[0]: continue
            if M=="gp":
                m,lo,hi,k=gp(X[a],y[a],c[a],G,X[h],c[h],seed); o[part]=dict(test=nmse(m,y[h]),said=nmse(m,y[h]),**interval(y[h],m,lo,hi),text="gp "+k,cpu=time.process_time()-t0)
            elif M=="operon": # C++ genetic programming; the condition is one more column
                sys.path.append(H+"/../prototype2"); from operon import run as op; P,tx,cp=op(np.c_[X[a],c[a]],y[a],sec,seed); m=P(np.c_[X[h],c[h]]); o[part]=dict(test=nmse(m,y[h]),said=nmse(m,y[h]),cover=np.nan,score=np.nan,text=tx,cpu=cp)
            else:
                from principle import *
                kn=None
                if M=="p4k": from common import without; kn=without(nm,seed)
                l=understand(dict(d,X=X[a],y=y[a],c=c[a]),sec,seed=seed,log=lambda s:None,known=kn,explain=False); P=predict(l,X[h],c[h]); m,lo,hi=foresee(l,X[h],c[h]); m8,l8,h8=foresee(l,X[h],c[h],.8); one=l.net(X[h]/l.sx,c[h])*l.sy
                o[part]=dict(test=nmse(P,y[h]),said=nmse(m,y[h]),net=nmse(one,y[h]),**interval(y[h],m,lo,hi),cover80=float(np.mean((y[h]>=l8)&(y[h]<=h8))),text=l.text,e=l.e,hidden=l.hidden,beyond=l.beyond,k=l.k,ways=l.ways,held=l.held,open=l.open,evidence=l.evidence,readings=[(e if e is None else LB.master(e),round(w,3)) for e,w in l.readings],netw=[float(l.wi[-1]),float(l.wo[-1])],searched=l.searched,known=l.known,tried=l.tried,next=l.next,cpu=l.cpu)
            print(f"{M}{tag} {nm:22s} {seed} {part:6s} law {o[part]['test']:.4f} together {o[part]['said']:.4f} covered {o[part]['cover']:.2f} score {o[part]['score']:.2f} cpu {o[part]['cpu']:.0f}  {o[part]['text'][:110]}",flush=True)
        json.dump(o,open(f,"w"))
