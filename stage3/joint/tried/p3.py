"""Yardstick or search, for the new substrate: machines made from the circuits (open homes) against those it found by itself."""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from origin import *; from score import real,total
for h in sys.argv[2:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]; lev=after(ev); Sc=Levels(ev,0,end,lev); Su=Levels(ev,end,ev.n,lev,Sc); nm,o=origin(h,ev,t0); s=State(Sc); r=np.random.default_rng(0)
    for k in np.argsort([-(o[:end]==k).sum() for k in range(len(nm))]):
        i=np.flatnonzero(o[:end]==k); D=Sc.D[i].sum(1); U,V=i[D>0],i[D<0]
        if min(len(U),len(V))<4: continue
        a=np.median(np.r_[Sc.D[U],-Sc.D[V]],0); q=np.searchsorted(V,U,"right"); ok=q<len(V); w=np.log(np.maximum(Sc.t[V[q[ok]]]-Sc.t[U[ok]],1)); g=np.log(np.maximum(np.diff(Sc.t[U]),1)); z=s.copy()
        if z.born(Cause(2,a,[np.median(w),np.median(g)],[.7,1.5])) and z.bits()>s.bits()+1: s=z
    s.sweep(r,2); b0=s.bits(); cur,i1=explain(Sc,from_rest,float(sys.argv[1])); more,i2=explain(Sc,from_rest,float(sys.argv[1]),start=s)
    for t,z,b in(("from the circuits",s,b0),("found",cur,i1["bits"]),("circuits, then searched",more,i2["bits"])): D,_=says(Su,z.C); M,X=traces(ev,Su,end,D); f=[float(round(v,2)) for v in total(real(h,ev,t0,X,M,s0,n))]; Su2=State(Su); Su2.C=D; Su2.rest=Su.whole(); [Su.take(Su2.rest,c,1) for c in D]; print(h,t,"bits",round(b),"machines",len(D),"real/agree/nothing",f,"unseen bits",round(Su.won(Su2.rest)+sum(c.law for c in D)),flush=True)
