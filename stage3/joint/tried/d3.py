"""If the machines are made from the circuits themselves (known only because these homes are open): how many bits do they earn, and how well do they run? Tells a wrong yardstick from a poor search from a poor kind of machine."""
import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from power import *
def oracle(h,ev,t0,end,W):
    nm,T=truth(h,ev.dt,t0,ev.Y.shape[1]); g=max(4,12//ev.dt); O=[]
    for name,c in zip(nm,T):
        c=np.nan_to_num(c); 
        if (c>15).sum()<50: continue
        top=np.percentile(c[c>15],90)
        if top<30: continue
        on=c>max(15,.3*top); d=np.diff(on.astype(int)); I=[];K=[]
        for s,sg in((0,1),(1,-1)):
            for u in np.flatnonzero(d==sg):
                k=np.flatnonzero(np.abs(ev.t[max(0,np.searchsorted(ev.t,u)-4):np.searchsorted(ev.t,u)+5]-u)<=g)+max(0,np.searchsorted(ev.t,u)-4); k=k[(k<W.n)]; k=k[ev.D[k].sum(1)*sg>0]
                if len(k): b=k[np.argmin(np.abs(np.abs(ev.D[k].sum(1))-top))]; I.append(b); K.append(s)
        if len(I)<8: continue
        I=np.array(I); K=np.array(K); o=np.argsort(I,kind="stable"); I,K=I[o],K[o]; f=fit(W,I,K,2)
        if f: f["id"]=name; O.append(f)
    return Causes(O)
if __name__=="__main__":
    for h in sys.argv[2:]:
        ev,t0,end,s0=load(h); n=ev.Y.shape[1]; W,V,A=both(ev,end,marks(ev,None)); O=oracle(h,ev,t0,end,V)
        def say(nm,C):
            g,_,_=deal(V,C); M,X=traces(ev,A,C); r=real(h,ev,t0,X,M,s0,n); print(h,nm,"bits",round(g-cost(C,V)),"machines",len(C.c),"real/agree/nothing",[float(round(v,2)) for v in total(r)],[(c.get("id",""),str(z[1]),float(round(z[0],2))) for c,z in zip(C.c,r) if z[0]>=.4 or nm=="from the circuits"],flush=True)
        for c in O.c: c["n"]=c["n"]
        say("from the circuits",O); say("  then settled",settle(V,O,4)[1]); cur,_=grow(V,by_pair(),float(sys.argv[1])); say("found",cur[1]); 
