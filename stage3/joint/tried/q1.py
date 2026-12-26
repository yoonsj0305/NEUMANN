import sys,pickle; sys.path.insert(0,"/home/claude/neumann/stage3/joint"); from levels import *; from principle import *; from beats import *
L_=[]                                                                                               # (world, scene, sure, kind, rows learned, rows unseen)
H_=pickle.load(open("/tmp/h10.pkl","rb"))
for rec,(r,C,S,D) in H_.items():
    for z,c,d in zip(r["causes"],C,D): L_.append(("beats",rec,z["support"]==1 and z["unseen"]>20,0,waits(np.arange(len(c.kind))/FS,c.kind,1)[0],waits(np.arange(len(d.kind))/FS,d.kind,1)[0]))
for f in("/tmp/pa.pkl","/tmp/pb.pkl"):
    for h,k in pickle.load(open(f,"rb")).items():
        t,g,t2,g2=k["t"]
        for z,c,d in zip(k["R"],k["C"],k["D"]):
            a,b=waits(t,c.kind,2,g),waits(t2,d.kind,2,g2)
            for s in(0,1): L_.append(("levels "+("on","off")[s],h,z["support"]==1 and z["unseen"]>20,s,a[s],b[s]))
L_=[q for q in L_ if len(q[4])>=8 and len(q[5])>=5]; r=np.random.default_rng(0); W=("beats","levels on","levels off")
forms={"usual":(),"last":(1,),"lately":(2,),"other phase":(3,),"lately+other":(2,3)}
for sure in(True,False):
    for w in W:
        Q=[q for q in L_ if q[0]==w and q[2]==sure]
        if len(Q)<2: continue
        o={k:[] for k in [*forms,"UNIVERSAL lately","UNIVERSAL lately, order shuffled","own usual, order shuffled"]}
        for q in Q:
            A,B=q[4],q[5]; none=bits_none(B[:,0],np.exp(A[:,0]).mean()).mean()
            for k,u in forms.items(): b,s=fit(A,u); o[k].append(bits(B[:,0],say(B,u,b),s).mean()-none)
            oth=[z for z in Q if z[1]!=q[1]]; sd=np.median([1.48*np.median(np.abs(z[4][:,0]-z[4][:,2])) for z in oth]) if oth else .3; own=np.exp(B[:,2]); v=lambda B: (bits(B[:,0],B[:,2],max(sd,.015))).mean()
            o["UNIVERSAL lately"].append(v(B)-none); s=[]; 
            for _ in range(20): p=r.permutation(B[:,0]); R=[(p[i],0,np.median(p[i-5:i]),0) for i in range(5,len(p))]; s.append(v(np.array(R))-none) if len(R)>3 else None
            o["UNIVERSAL lately, order shuffled"].append(np.mean(s) if s else np.nan)
        print(("sure" if sure else "open"),w,"laws",len(Q),{k:(round(float(np.nanmedian(v)),2),f"{sum(np.array(v)>0)}/{len(v)}") for k,v in o.items() if v}, "| lately beats usual in",sum(a>b for a,b in zip(o["UNIVERSAL lately"],o["usual"])),"of",len(Q))
