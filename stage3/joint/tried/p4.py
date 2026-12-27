import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from origin import *; from score import real; import pickle
lim=float(sys.argv[1]); keep={}
def same(Sc,a,b):
    A,B=np.zeros(Sc.n+1),np.zeros(Sc.n+1); w=np.append(np.diff(Sc.t),0); f=lambda c:(lambda p,q:np.cumsum(np.bincount(p,minlength=Sc.n+1)-np.bincount(q,minlength=Sc.n+1))[:Sc.n]>0)(*Sc.spans(c)); x,y=f(a),f(b); return 2*(w*(x&y)).sum()/max((w*x).sum()+(w*y).sum(),1e-9)
for h in sys.argv[3:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]; lev=after(ev); Sc=Levels(ev,0,end,lev); T=time.process_time(); best,S=stories(Sc,from_rest,lim,3,same); Su=Levels(ev,end,ev.n,lev,Sc); D,rest=says(Su,best.C); cpu=time.process_time()-T
    M,X=traces(ev,Su,end,D); r=real(h,ev,t0,X,M,s0,n); nm,o=origin(h,ev,t0); R=[]
    for k,c in enumerate(D):
        i=end+np.flatnonzero(c.kind>=0); u=o[i]; u=u[u>=0]; pure=float(np.bincount(u).max()/len(u)) if len(u)>=5 else None; R.append(dict(make=np.round(c.make).astype(int).tolist(),n=int(best.C[k].n),later=int(c.n),law=[round(float(np.exp(v))) for v in c.lm],ls=np.round(c.ls,2).tolist(),support=best.C[k].support,unseen=round(worth(Su,D,rest,k)),f=float(r[k][0]),what=str(r[k][1]),pure=pure,known=len(u),src=int(np.bincount(u).argmax()) if len(u)>=5 else None))
    keep[h]=dict(R=R,bits=[s[1]["bits"] for s in S],cpu=round(cpu,1)); print(h,keep[h]["bits"],"cpu",keep[h]["cpu"],"real",len({z["what"] for z in R if z["f"]>=.5}),"of",len(R)); [print("    ",z) for z in R if z["f"]>=.5]
    g=lambda P:(sum(P(z) for z in R),sum(P(z) and z["f"]>=.5 for z in R),sum(P(z) and z["pure"] is not None and z["pure"]>=.8 for z in R),sum(P(z) and z["pure"] is not None for z in R)); print("   sure: all, whole, one source, known",g(lambda z:z["support"]==1 and z["unseen"]>20),"open",g(lambda z:not(z["support"]==1 and z["unseen"]>20)),flush=True)
    pickle.dump((keep,),open(sys.argv[2],"wb")); keep[h]["C"]=best.C; keep[h]["D"]=D; keep[h]["t"]=(Sc.t,Sc.seg,Su.t,Su.seg); pickle.dump(keep,open(sys.argv[2],"wb"))
