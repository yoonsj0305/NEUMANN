"""The same explainer on something else: four electrodes on a mother's belly. Two hearts and noise add up. Nobody says how many beats, hearts or shapes there are. Dev records only: the five that are also in the older database (a03 a05 a17 a19 a25)."""
import numpy as np,time; from joint import *
D_="/home/claude/sesha003/fetal-project/data/cinc2013/set-a"; DEV=("a03","a05","a17","a19","a25"); FS=250
def signal(r):
    x=np.fromfile(f"{D_}/{r}.dat","<i2").reshape(-1,4).astype(float); x[x==-32768]=np.nan
    for c in range(4): v=x[:,c]; b=np.isnan(v); v[b]=np.interp(np.flatnonzero(b),np.flatnonzero(~b),v[~b]) if b.any() and not b.all() else 0
    from scipy.signal import butter,filtfilt,iirnotch
    for f in(50,60): b,a=iirnotch(f,30,1000); x=filtfilt(b,a,x,axis=0)
    b,a=butter(2,[3/500,90/500],"band"); x=filtfilt(b,a,x,axis=0)[::4]; return (x/(1.48*np.median(np.abs(x),0)+1e-9)).T
def beats(r):
    """the judge's: true moments of the hidden second heart, in seconds"""
    b=open(f"{D_}/{r}.fqrs","rb").read(); t=0;o=[];i=0
    while i+1<len(b):
        v=b[i]|b[i+1]<<8; i+=2; k,d=v>>10,v&1023
        if k==59: t+=(b[i]|b[i+1]<<8)<<16|b[i+2]|b[i+3]<<8; i+=4
        elif k==63: i+=d+(d&1)
        elif k==0 and d==0: break
        elif k in(60,61,62): pass
        else: t+=d; o.append(t)
    return np.array(o)/1000
PRE,POST=int(.05*FS),int(.07*FS)
def peaks(x,thr=2.5):
    d=np.diff(x,axis=1,prepend=x[:,:1]); e=np.sqrt((d**2).sum(0)); e=np.convolve(e,np.ones(5)/5,"same"); m=np.median(e); w=int(.06*FS); from scipy.ndimage import maximum_filter1d as mf; i=np.flatnonzero((e==mf(e,2*w+1))&(e>thr*m)); i=i[(i>PRE+12)&(i<x.shape[1]-POST-12)]; return i
def cutout(x,i): return x[:,i[:,None]+np.arange(-PRE,POST)].transpose(1,0,2).reshape(len(i),-1)
def world(x,i,basis=None,dur=60.,q=6):
    w=cutout(x,i); m,V=(w.mean(0),None) if basis is None else basis
    if V is None: u,s,V=np.linalg.svd(w-m,full_matrices=False); V=V[:q]
    z=(w-m)@V.T; sc=np.abs(z).max()/6+1e-9; W=World(i/FS,np.zeros(len(i),int),z/sc,dur); W.size=z/sc; W.sign=np.ones(len(i)); W.at=i; return W
def alike(W,who,r):
    free=np.flatnonzero(who<0); i=int(r.choice(free) if len(free) and r.random()<.8 else r.integers(W.n)); d=np.linalg.norm(W.z-W.z[i],axis=1); a=np.argsort(d)[:int(r.choice([25,45,70,100,140]))]; a=np.sort(a); 
    if len(a)<8: return None
    g=np.diff(W.t[a]); p=np.median(g); return a,None
def explain(x,limit=4.,rounds=3,seed=0,say=False):
    """causes -> what they make is taken away -> what is left is looked at again -> all dealt out together anew"""
    n=x.shape[1]; at=peaks(x); T=time.process_time(); start=None; hist=[]
    for q in range(rounds):
        W=world(x,at); cur,info=grow(W,alike,limit/rounds,seed+q,most=8); C=cur[1]; rec=np.zeros_like(x); left=x.copy()
        for k in range(len(C.c)):                                                                       # the shape of each cause in the observation itself, all fitted at once
            pass
        K=[W.at[cur[2]==k] for k in range(len(C.c))]; a_,b_=int(.1*FS),int(.15*FS)
        if K:
            G=np.zeros((n,len(K)*(a_+b_)),np.float32)
            for k,i in enumerate(K):
                for j in range(a_+b_): z=i-a_+j; z=z[(z>=0)&(z<n)]; G[z,k*(a_+b_)+j]+=1
            A=G.T@G; A[np.diag_indices(len(A))]+=2; S=np.linalg.solve(A,G.T@x.T); rec=(G@S).T; left=x-rec
        hist.append((round(cur[0]),len(C.c),round(float((left**2).sum()/(x**2).sum()),3)))
        if q<rounds-1:
            more=peaks(left); more=np.array([m for m in more if np.abs(at-m).min()>int(.03*FS)],int); at=np.sort(np.r_[at,more]).astype(int)
    return W,cur,hist,time.process_time()-T
def match(a,b,tol=.05):
    if not len(a) or not len(b): return 0.
    d=np.abs(a[:,None]-b[None]).min(1)<=tol; e=np.abs(a[:,None]-b[None]).min(0)<=tol; p,r=d.mean(),e.mean(); return round(2*p*r/(p+r+1e-9),3)
def score(W,cur,truth): return max([(match(W.t[cur[2]==k],truth),k) for k in range(len(cur[1].c))] or [(0.,-1)])
def classic(x,ica=False):
    """the usual way: find the mother by the strongest beats, take her mean shape away, look for the regular rest"""
    from sklearn.decomposition import FastICA
    def regular(s,lo,hi):
        e=np.abs(np.diff(s,prepend=s[0])); e=np.convolve(e,np.ones(5)/5,"same"); w=int(lo*FS); from scipy.ndimage import maximum_filter1d as mf; i=np.flatnonzero((e==mf(e,2*w+1))&(e>2*np.median(e))); g=np.diff(i)/FS; return i,(np.std(g)/np.mean(g) if len(g)>20 else 9)
    src=FastICA(4,random_state=0,max_iter=500).fit_transform(x.T).T if ica else x; best=None; M=min((regular(s,.4,1.3)+(c,) for c,s in enumerate(src)),key=lambda z:z[1]); i=M[0]; left=x.copy(); a_,b_=int(.1*FS),int(.2*FS); i=i[(i>a_)&(i<x.shape[1]-b_)]
    for c in range(4): W=x[c][i[:,None]+np.arange(-a_,b_)]; m=W.mean(0); g=(W@m)/(m@m+1e-9); [left[c].__setitem__(slice(j-a_,j+b_),left[c][j-a_:j+b_]-h*m) for j,h in zip(i,g)]
    src=FastICA(4,random_state=0,max_iter=500).fit_transform(left.T).T if ica else left; F=min((regular(s,.25,.6) for s in src),key=lambda z:z[1]); return i/FS,F[0]/FS
