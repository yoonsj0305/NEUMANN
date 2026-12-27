"""Scenes whose truth is known: two or three causes, each with a shape and a law nobody is told. The law is a small machine over the last waits (three lengths of wait); some laws look at one wait, some at two, some count. Weak causes lie under strong ones and noise."""
import numpy as np; from beats import *; from scipy.signal import butter,filtfilt
def shape(r,c=4):
    t=(np.arange(LEN)-PRE)/FS; p=np.zeros((c,LEN))
    for _ in range(r.integers(2,5)): m,w,f=r.normal(0,.02),np.exp(r.uniform(np.log(.006),np.log(.03))),r.uniform(0,30); p+=r.normal(0,1,(c,1))*np.exp(-.5*((t-m)/w)**2)*np.cos(2*np.pi*f*(t-m)+r.uniform(0,6.3))
    return p*np.minimum(1,np.minimum(np.arange(LEN)+1,LEN-np.arange(LEN))/6)/np.sqrt((p**2).mean())
def scene(seed,sec=60,strong=3.,weak=None,fade=None):
    r=np.random.default_rng(seed); n=sec*FS; b,a=butter(2,[5/125,80/125],"band"); x=filtfilt(b,a,r.normal(0,1,(4,n)),axis=1); x/=x.std(1,keepdims=True); W=[];Lw=[]; weak=weak or float(np.exp(r.uniform(np.log(.9),np.log(1.8))))
    for k,amp in enumerate([strong,weak][:2]):
        p=shape(r)*amp; T=np.exp(r.uniform(np.log(.45),np.log(.8))); lens=T*np.array([.72,1.,1.38])
        while True:
            d=int(r.integers(1,3)); tab=r.integers(0,3,(3,)*d); h=[0]*d; s=[]
            for _ in range(60): z=int(tab[tuple(h[-d:])]); s.append(z); h.append(z)
            if len({tuple(s[i:i+1]) for i in range(20,60)})>1: break                                 # not simply one wait for ever
        h=[int(q) for q in r.integers(0,3,d)]; t=.4+r.uniform(0,.3); E=[]
        while t<sec-.4: E.append(t); z=int(tab[tuple(h[-d:])]) if r.random()>.05 else int(r.integers(3)); h.append(z); t+=lens[z]*np.exp(r.normal(0,.015))
        for t in E: i=int(t*FS); x[:,i-PRE:i-PRE+LEN]+=p*r.uniform(.85,1.15)*(1. if fade is None or k==0 or (t%20)<12 else fade)
        W.append(np.array(E)); Lw.append((d,tab.tolist()))
    return (x/(1.48*np.median(np.abs(x),1,keepdims=True))).astype(np.float32),W,Lw
