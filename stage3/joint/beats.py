"""Scene 2: waves on several electrodes. A cause makes one shape again and again. Observation: x [channels, samples]."""
from one import *
D_="/home/claude/sesha003/fetal-project/data/cinc2013/set-a"; DEV=("a03","a05","a17","a19","a25"); FS=250; PRE,LEN=20,50
def signal(r,d=D_):
    from scipy.signal import butter,filtfilt,iirnotch
    x=np.fromfile(f"{d}/{r}.dat","<i2").reshape(-1,4).astype(float); x[x==-32768]=np.nan
    for c in range(4): v=x[:,c]; b=np.isnan(v); v[b]=np.interp(np.flatnonzero(b),np.flatnonzero(~b),v[~b]) if b.any() and not b.all() else 0
    for f in(50,60): b,a=iirnotch(f,30,1000); x=filtfilt(b,a,x,axis=0)
    b,a=butter(2,[5/500,80/500],"band"); x=filtfilt(b,a,x,axis=0)[::4]; return (x/(1.48*np.median(np.abs(x),0)+1e-9)).T.astype(np.float32)
class Beats:
    def __init__(s,x):
        s.x=x; s.c,s.n=x.shape; s.t=np.arange(s.n)/FS; s.seg=np.zeros(s.n,np.int32); s.lr=np.log2(FS); s.v=np.full(s.c,1.); z=x[:, :]; ac=np.mean([[(q[:-l]*q[l:]).mean()/(q*q).mean() for l in range(1,8)] for q in z],0); s.rho=float(1+2*np.sum(np.maximum(ac,0)))
    def whole(s): return s.x.copy()
    def dup(s,r): return r.copy()
    def price(s,c): return .5*np.log2(max(c.n,2))*(2+12*s.c/2)+16                                    # a shape has about six free numbers on each electrode
    def bit(s,e): return 1.5*np.log2(1+e*e/2)/s.rho                                                  # heavy tails: a wild sample is not worth much
    def won(s,r): return float((s.bit(s.x)-s.bit(r)).sum())
    def gain(s,c,rest):
        """bits won by one more shape at every place; it may be somewhat weaker or stronger each time"""
        from scipy.signal import fftconvolve
        w=1/(1+rest*rest/2)/s.rho/np.log(2)*.75; p=c.make; A=np.zeros(s.n); B=np.zeros(s.n)
        for q in range(s.c): B+=fftconvolve(w[q]*rest[q],p[q][::-1],"full")[LEN-1:LEN-1+s.n]; A+=fftconvolve(w[q],(p[q]**2)[::-1],"full")[LEN-1:LEN-1+s.n]
        h=np.clip(B/np.maximum(A,1e-6),.4,1.8); g=2*h*B-h*h*A-3*np.log2(np.maximum(h,1/h))-1; c.amp=np.ones(s.n,np.float32); c.amp[PRE:s.n-LEN+PRE]=h[:s.n-LEN]; o=np.full((1,s.n),-99.); o[0,PRE:s.n-LEN+PRE]=g[:s.n-LEN]; return o
    def take(s,r,c,sign):
        for i in np.flatnonzero(c.kind>=0): r[:,i-PRE:i-PRE+LEN]-=sign*c.amp[i]*c.make
    def learn(s,c,rest):
        i=np.flatnonzero(c.kind>=0); W=rest[:,i[:,None]+np.arange(-PRE,LEN-PRE)]/c.amp[i][None,:,None]; m=np.median(W,1); w=1/(1+(W-m[:,None])**2/4); m=(W*w).sum(1)/w.sum(1); taper=np.minimum(1,np.minimum(np.arange(LEN)+1,LEN-np.arange(LEN))/6); c.make=(m*taper).astype(np.float32); return True
    def cut(s,c,rest,r): return None
    def join(s,a,b,rest): return None
def from_rest(Sc,rest,r):
    """a birth: one lively moment of the rest, and the period at which things like it come back"""
    d=np.sqrt((np.diff(rest,axis=1,prepend=rest[:,:1])**2).sum(0)); d=np.convolve(d,np.ones(5)/5,"same"); d[:60]=0; d[-60:]=0; k=r.integers(0,Sc.n,60); i=int(k[np.argmax(d[k])]); i=int(np.argmax(d[max(60,i-25):i+25])+max(60,i-25)); p=rest[:,i-PRE:i-PRE+LEN].copy(); c=Cause(1,p,[np.log(.6)],[.6]); g=Sc.gain(c,rest)[0]; m=max(r.choice([.3,.4,.5])*g[i],2.5); from scipy.ndimage import maximum_filter1d as mf; j=np.flatnonzero((g==mf(g,2*50+1))&(g>m))
    if len(j)<8: return None
    c.make=np.median(rest[:,j[:,None]+np.arange(-PRE,LEN-PRE)],1).astype(np.float32); u=np.zeros(Sc.n); u[j]=np.minimum(g[j],3*m); u=np.convolve(u,np.hanning(13),"same"); u-=u.mean(); f=np.fft.rfft(u,2*Sc.n); ac=np.fft.irfft(f*f.conj())[:500]; lo=int(r.choice([60,60,90,150])); a=(lo+int(np.argmax(ac[lo:])))/FS; c.lm=np.array([np.log(a)]); c.ls=np.array([.12]); return c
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
def match(a,b,tol=.05):
    if not len(a) or not len(b): return 0.
    d=np.abs(a[:,None]-b[None]).min(1)<=tol; e=np.abs(a[:,None]-b[None]).min(0)<=tol; p,r=d.mean(),e.mean(); return round(2*p*r/(p+r+1e-9),3)
def peaks(x,thr=2.5):
    d=np.diff(x,axis=1,prepend=x[:,:1]); e=np.sqrt((d**2).sum(0)); e=np.convolve(e,np.ones(5)/5,"same"); m=np.median(e); w=int(.06*FS); from scipy.ndimage import maximum_filter1d as mf; i=np.flatnonzero((e==mf(e,2*w+1))&(e>thr*m)); i=i[(i>32)&(i<x.shape[1]-50)]; return i
def classic(x,ica=False):
    """the usual way: find the mother by the strongest beats, take her mean shape away, look for the regular rest"""
    from sklearn.decomposition import FastICA
    def regular(s,lo,hi):
        e=np.abs(np.diff(s,prepend=s[0])); e=np.convolve(e,np.ones(5)/5,"same"); w=int(lo*FS); from scipy.ndimage import maximum_filter1d as mf; i=np.flatnonzero((e==mf(e,2*w+1))&(e>2*np.median(e))); g=np.diff(i)/FS; return i,(np.std(g)/np.mean(g) if len(g)>20 else 9)
    src=FastICA(4,random_state=0,max_iter=500).fit_transform(x.T).T if ica else x; best=None; M=min((regular(s,.4,1.3)+(c,) for c,s in enumerate(src)),key=lambda z:z[1]); i=M[0]; left=x.copy(); a_,b_=int(.1*FS),int(.2*FS); i=i[(i>a_)&(i<x.shape[1]-b_)]
    for c in range(4): W=x[c][i[:,None]+np.arange(-a_,b_)]; m=W.mean(0); g=(W@m)/(m@m+1e-9); [left[c].__setitem__(slice(j-a_,j+b_),left[c][j-a_:j+b_]-h*m) for j,h in zip(i,g)]
    src=FastICA(4,random_state=0,max_iter=500).fit_transform(left.T).T if ica else left; F=min((regular(s,.25,.6) for s in src),key=lambda z:z[1]); return i/FS,F[0]/FS
