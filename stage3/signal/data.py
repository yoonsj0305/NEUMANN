"""Reading the measurements. `mains` gives a learner the total signal only; `truth` (the circuits) is opened by the judge alone."""
import numpy as np,os,sys
R="/home/claude/wuhanstudio/redd-lowfreq"; U="/home/claude/ken89mathcompsci/ukdale-nilm"; C="/home/claude/signal_cache"; os.makedirs(C,exist_ok=True)
def grid(t,v,dt,t0,n,most):
    """values on an even grid, the last reading kept for at most `most` seconds; nan where nothing was measured"""
    g=t0+np.arange(n)*dt; k=np.searchsorted(t,g,"right")-1; ok=k>=0; out=np.full(n,np.nan,np.float32); k0=np.maximum(k,0); ok&=(g-t[k0])<=most; out[ok]=v[k0[ok]]; return out
def raw(f): 
    c=f"{C}/{f.replace('/','_')}.npy"
    if not os.path.exists(c): np.save(c,np.fromstring(open(f"{R}/{f}").read(),sep=" ").reshape(-1,2))
    a=np.load(c); return a[:,0],a[:,1].astype(np.float32)
def mains(h):
    """-> dt, t0, signal [channels, samples]. p1, p3: the development homes made to look like the other source (one channel, 6 s)"""
    if h[0]=="p": _,t0,Y=mains("r"+h[1:]); return 6,t0,Y.sum(0)[None,::3].copy()
    if h[0]=="r":
        n=h[1:]; a,b=[raw(f"house_{n}/channel_{c}.dat") for c in(1,2)]; t0=max(a[0][0],b[0][0]); m=int(min(a[0][-1],b[0][-1])-t0)//2; return 2,t0,np.stack([grid(*z,2,t0,m,10) for z in(a,b)])
    import csv,datetime
    X=[]
    for s in("train","validation","test"):
        X+= [l.split(",",2)[1] for l in open(f"{U}/APR-new-House{h[1:]}-dataset/UKDALE_HF_{s}.csv").read().split("\n")[1:] if l]
    return 6,0,np.array(X,np.float32)[None]
def truth(h,dt,t0,n):
    """-> names, signals on the same grid. Only for scoring"""
    if h[0] in "rp":
        lab=[l.split() for l in open(f"{R}/house_{h[1:]}/labels.dat") if l.strip()]; out=[(f"{b}_{a}",grid(*raw(f"house_{h[1:]}/channel_{a}.dat"),dt,t0,n,30)) for a,b in lab if b!="mains"]; return [a for a,_ in out],np.stack([b for _,b in out])
    X=[]
    for s in("train","validation","test"): X+=[l.split(",")[2:] for l in open(f"{U}/APR-new-House{h[1:]}-dataset/UKDALE_HF_{s}.csv").read().split("\n")[1:] if l]
    return ["dishwasher","fridge","microwave","washing_machine"],np.array(X,np.float32).T
