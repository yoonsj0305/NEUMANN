"""After the judgement: things that are seen and have one size, yet were not found. The machine is given the circuit's own sizes (known only now) and every gate of the exact part is read out."""
from after import *
sub={}
for h in sys.argv[1:]:
    w,_=why(h); ev,t0,end,s0=home(h); n=ev.Y.shape[1]; nm,T=truth(h,ev.dt,t0,n); Z=np.zeros((ev.n,1),np.float32); hi=int(np.searchsorted(ev.lt,.7*ev.lt[end-1])); Ts,Tv=float(ev.lt[hi]),float(ev.lt[end-1]-ev.lt[hi]); M=discover(ev,end=end)[0]; used=np.zeros(ev.n,np.uint8)
    for m in M: used[m.lab>0]=1
    for z in w:
        if z[1]=="rare" or z[4]<.8 or z[5]<.75: continue
        c=np.nan_to_num(T[nm.index(z[0])]); top=np.percentile(c[c>15],90); on=c>max(15,.3*top); d=np.diff(on.astype(int)); g=max(4,12//ev.dt); pick=[]
        for s in(1,-1):
            u=np.flatnonzero(d==s); u=u[u<s0]; j=np.searchsorted(ev.t,u); q=[]
            for jj,uu in zip(j,u):
                k=np.arange(max(0,jj-3),min(ev.n,jj+4)); k=k[(np.abs(ev.t[k]-uu)<=g)&(ev.D[k].sum(1)*s>0)]
                if len(k): q.append(k[np.argmin(np.abs(np.abs(ev.D[k].sum(1))-z[3]))])
            pick.append(np.array(sorted(set(q)),int))
        if min(map(len,pick))<4: print(h,z[0],"too few"); continue
        da,db=[np.median(ev.D[p],0) for p in pick]; best=None
        for r in RAD:
            m=Machine(da=da,db=db,za=Z[0],zb=Z[0],r=float(r),rho=0.); lab=lab_of(ev,Z,np.zeros(ev.n,np.uint8),m); lab[end:]=0; f=Fit(); L.judge(P(ev.t),P(ev.seg),P(lab),0,hi,ct.c_double(Ts),ct.byref(f),0); v=Fit.from_buffer_copy(f); L.judge(P(ev.t),P(ev.seg),P(lab),hi,end,ct.c_double(Tv),ct.byref(v),1); own=np.isin(np.flatnonzero(lab[:end]),np.r_[pick[0],pick[1]]).mean() if lab.any() else 0; caught=np.mean(lab[np.r_[pick[0],pick[1]]]>0)
            row=dict(r=round(float(r),2),gain=round(f.gain),later=round(v.gain),broken=round(f.bad/max(f.na+f.nb,1),2),later_broken=round(v.bad/max(v.na+v.nb,1),2),own=round(float(own),2),caught=round(float(caught),2),taken=round(float(used[lab>0].mean()) if lab.any() else 0,2)); 
            if best is None or row["gain"]>best["gain"]: best=row
        b=best; stop=[k for k,q in(("gain",b["gain"]<12),("later gain",b["later"]<6),("broken",b["broken"]>.25),("later broken",b["later_broken"]>.3)) if q]; print(h,z[0],z[1],"up",np.round(da).astype(int).tolist(),"down",np.round(db).astype(int).tolist(),b,"STOPPED BY",stop or "nothing",flush=True)
