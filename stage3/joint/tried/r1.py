"""Relations between the causes that were found together (open homes): formed on the experience, asked again on the unseen part, against the same search with one side's days moved. And: do tied causes share a source more often than others?"""
import sys,pickle; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from origin import *; from kin import ties,tie
T={0:[0,0],1:[0,0],2:[0,0]}; pair=[0,0]; allp=[0,0]; names=[]; sure=[]
for f in("/tmp/pa.pkl","/tmp/pb.pkl"):
    for h,K in pickle.load(open(f,"rb")).items():
        ev,t0,end,s0=load(h); n=ev.Y.shape[1]; X=[]
        for c,d in zip(K["C"],K["D"]):
            kd=np.r_[c.kind,d.kind]; lab=np.where(kd==0,1,np.where(kd==1,2,0)); x=np.zeros(n,bool); i=np.flatnonzero(kd>=0); [x.__setitem__(slice(ev.t[a],ev.t[b]),1) for a,b in zip(i[:-1],i[1:]) if kd[a]==0 and kd[b]==1]; X.append((lab,x))
        for z,c in zip(K["R"],K["C"]): p=.5*np.log2(max(c.n,2))*(4+ev.c)+14; sure.append((z["support"]==1 and z["unseen"]>p,z["f"]>=.5,z["pure"] is not None and z["pure"]>=.8,z["pure"] is not None))
        R=K["R"]; q=[(i,j) for i in range(len(R)) for j in range(len(R)) if i!=j and R[i]["src"] is not None and R[j]["src"] is not None]; allp[0]+=len(q); allp[1]+=sum(R[i]["src"]==R[j]["src"] for i,j in q)
        for sh in T:
            Z=ties(ev,X,s0,sh); hold=[tie(ev,X[i],X[j],s0,n,sh,m)[0]>0 for i,j,_,_,_,m in Z]; T[sh][0]+=len(Z); T[sh][1]+=sum(hold)
            if sh==0:
                P=set((i,j) for (i,j,*_),o in zip(Z,hold) if o); both=sum((j,i) in P for i,j in P); names.append((h,len(P),"both ways",both)); w=[(i,j) for i,j in P if (i,j) in q]; pair[0]+=len(w); pair[1]+=sum(R[i]["src"]==R[j]["src"] for i,j in w)
print("relations formed / hold on the unseen part, by days moved",T); print(names); print("share a source: tied",pair,"any two",allp)
s=np.array(sure); 
for nm,k in(("sure",s[:,0]),("open",~s[:,0])): print(nm,k.sum(),"whole",(k&s[:,1]).sum(),"one source",(k&s[:,2]).sum(),"of known",(k&s[:,3]).sum(),"whole or one source",(k&(s[:,1]|s[:,2])).sum(),"judgeable",(k&(s[:,1]|s[:,3])).sum())
