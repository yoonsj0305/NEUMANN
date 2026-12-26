import sys; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from origin import *; from score import real,total
tot={}
for h in sys.argv[2:]:
    ev,t0,end,s0=load(h); n=ev.Y.shape[1]; lev=after(ev); Sc=Levels(ev,0,end,lev); cur,info=explain(Sc,from_rest,float(sys.argv[1])); Su=Levels(ev,end,ev.n,lev,Sc); D,rest=says(Su,cur.C); M,X=traces(ev,Su,end,D); r=real(h,ev,t0,X,M,s0,n); nm,o=origin(h,ev,t0); who=np.full(ev.n,-1)
    for k,c in enumerate(D): i=end+np.flatnonzero(c.kind>=0); who[i[who[i]<0]]=k
    p=purity(who,o,end,ev.n); f=[float(round(v,2)) for v in total(r)]; print(h,"bits",info["bits"],info["stat"],"machines",len(D),"real/agree/nothing",f,p,"cpu",info["cpu"],[(np.round(c.make).astype(int).tolist(),c.n,str(z[1]),float(round(z[0],2))) for c,z in zip(D,r) if z[0]>=.4],flush=True); tot.setdefault("p",[]).append(p); tot.setdefault("f",[]).append(f)
print({q:round(float(np.mean([x[q] for x in tot["p"]])),3) for q in tot["p"][0]},np.sum(tot["f"],0))
