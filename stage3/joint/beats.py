"""Scene 2: waves on several electrodes. A cause makes one shape again and again. Observation: x [channels, samples]."""
from one import *
D_="/home/claude/sesha003/fetal-project/data/cinc2013/set-a"; PRE_=0; DEV=("a03","a05","a17","a19","a25"); FS=250; PRE,LEN=20,50
def signal(r,d=D_):
    from scipy.signal import butter,filtfilt,iirnotch
    x=np.fromfile(f"{d}/{r}.dat","<i2").reshape(-1,4).astype(float); x[x==-32768]=np.nan
    for c in range(4): v=x[:,c]; b=np.isnan(v); v[b]=np.interp(np.flatnonzero(b),np.flatnonzero(~b),v[~b]) if b.any() and not b.all() else 0
    for f in(50,60): b,a=iirnotch(f,30,1000); x=filtfilt(b,a,x,axis=0)
    b,a=butter(2,[5/500,80/500],"band"); x=filtfilt(b,a,x,axis=0)[::4]; return (x/(1.48*np.median(np.abs(x),0)+1e-9)).T.astype(np.float32)
def together(x,cut=None):
    """noise that the electrodes share says nothing new four times over. Seen in axes where the quiet part is alike and unrelated in every direction, a small cause stands out that no single electrode shows"""
    y=x if cut is None else x[:,:cut]; e=(np.clip(y,-9,9)**2).sum(0); from scipy.ndimage import uniform_filter1d as uf; e=uf(e,15); q=y[:,e<np.quantile(e,.4)]; S=q@q.T/q.shape[1]; w,U=np.linalg.eigh(S); return (U/np.sqrt(np.maximum(w,w.max()*1e-3))@U.T@x).astype(np.float32)
class Beats:
    def __init__(s,x):
        s.x=x; s.c,s.n=x.shape; s.t=np.arange(s.n)/FS; s.seg=np.zeros(s.n,np.int32); s.lr=np.log2(FS); z=np.clip(x,-1.5,1.5); ac=np.mean([[(q[:-l]*q[l:]).mean()/(q*q).mean() for l in range(1,8)] for q in z],0); s.rho=float(1+2*np.sum(ac[:4]**2))
    def whole(s): return s.x.copy()
    def dup(s,r): return r.copy()
    def price(s,c): return .5*np.log2(max(c.n,2))*(2+12*s.c/2*c.make.shape[1]/LEN)+16               # a shape has about six free numbers on each electrode, a longer one more
    def bit(s,e): return 1.5*np.log2(1+e*e/2)/s.rho                                                  # heavy tails: a wild sample is not worth much
    def won(s,r): return float((s.bit(s.x)-s.bit(r)).sum())
    def gain(s,c,rest):
        """bits won by one more shape at every place; it may be somewhat weaker or stronger each time"""
        from scipy.signal import fftconvolve
        w=1/(1+rest*rest/2)/s.rho/np.log(2)*.75; p=c.make; A=np.zeros(s.n); B=np.zeros(s.n); l,e=p.shape[1],c.pre
        for q in range(s.c): B+=fftconvolve(w[q]*rest[q],p[q][::-1],"full")[l-1:l-1+s.n]; A+=fftconvolve(w[q],(p[q]**2)[::-1],"full")[l-1:l-1+s.n]
        h=np.clip(B/np.maximum(A,1e-6),.4,1.8); g=2*h*B-h*h*A-3*np.log2(np.maximum(h,1/h))-1; c.amp=np.ones(s.n,np.float32); c.amp[e:s.n-l+e]=h[:s.n-l]; o=np.full((1,s.n),-99.); o[0,e:s.n-l+e]=g[:s.n-l]; return s.true(c,rest,o)
    def true(s,c,rest,o):
        """the quick reckoning only says where to look; there the bits are counted as the yardstick counts them"""
        from scipy.ndimage import maximum_filter1d as mf
        g=o[0]; i=np.flatnonzero((g==mf(g,7))&(g>-12)); l,e=c.make.shape[1],c.pre; o[:]=-99.
        if len(i): R=rest[:,i[:,None]+np.arange(-e,l-e)]; P=c.amp[i][None,:,None]*c.make[:,None]; q=R*R; u=(R-P)**2; h=c.amp[i]; o[0,i]=1.5/s.rho*np.log2((1+q/2)/(1+u/2)).sum((0,2))-3*np.log2(np.maximum(h,1/h))-1
        return o
    def take(s,r,c,sign):
        l,e=c.make.shape[1],c.pre
        for i in np.flatnonzero(c.kind>=0): r[:,i-e:i-e+l]-=sign*c.amp[i]*c.make
    def learn(s,c,rest):
        l,e=c.make.shape[1],c.pre; i=np.flatnonzero(c.kind>=0); W=rest[:,i[:,None]+np.arange(-e,l-e)]/c.amp[i][None,:,None]; m=np.median(W,1); w=1/(1+(W-m[:,None])**2/4); m=(W*w).sum(1)/w.sum(1); taper=np.minimum(1,np.minimum(np.arange(l)+1,l-np.arange(l))/6); c.make=(m*taper).astype(np.float32); return True
    def bind(s,a,b,rest):
        """a relation: b always comes the same while after a. Then they are not two causes but two parts of one, with one clock"""
        i,j=np.flatnonzero(a.kind>=0),np.flatnonzero(b.kind>=0)
        if min(len(i),len(j))<8: return None
        d=j[np.abs(j[None]-i[:,None]).argmin(1)]-i; m=int(np.median(d)); 
        if abs(m)>150 or (np.abs(d-m)<=3).mean()<.7: return None
        lo=max(a.pre,b.pre-m); hi=max(a.make.shape[1]-a.pre,b.make.shape[1]-b.pre+m)
        if lo+hi>220: return None
        z=np.zeros((s.c,lo+hi),np.float32); z[:,lo-a.pre:lo-a.pre+a.make.shape[1]]+=a.make; q=lo+m-b.pre; z[:,q:q+b.make.shape[1]]+=b.make; c=Cause(1,z,a.lm.copy(),np.maximum(a.ls,.05)); c.pre=lo; c.drift=a.drift; c.parts=a.parts+[(m,b.n)]+b.parts; return c
    def places(s,G):
        """an event can only be where it wins more than just beside"""
        from scipy.ndimage import maximum_filter1d as mf; g=G[0]; return np.flatnonzero(g>-3)
    def cut(s,c,rest,r):
        """the same shape with another rhythm: half, twice, a third, three times"""
        z=c.copy(); z.drift=None; z.ls=np.array([.15]); z.lm=c.lm+r.choice([-1,-1,1,-1.585,1.585])*np.log(2); return [z] if .2<np.exp(z.lm[0])<2.5 else None
    def join(s,a,b,rest):
        """two that make nearly the same shape, perhaps a little shifted, become one"""
        from scipy.signal import fftconvolve
        if a.make.shape!=b.make.shape: return None
        q=sum(fftconvolve(b.make[k],a.make[k][::-1],"full") for k in range(s.c)); d=int(np.argmax(q))-(a.make.shape[1]-1); v=q.max()/np.sqrt((a.make**2).sum()*(b.make**2).sum()+1e-9)
        if v<.6 or abs(d)>15: return None
        i=np.sort(np.r_[np.flatnonzero(a.kind>=0),np.flatnonzero(b.kind>=0)+d]); w=np.diff(i)/FS; w=w[w>.2]
        if len(w)<6: return None
        z=(a if a.n>=b.n else b).copy(); z.drift=None; z.lm=np.array([np.log(np.median(w))]); z.ls=np.array([.15]); return z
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
