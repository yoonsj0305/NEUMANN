"""Laws formed by the engine itself, from causes already found, against words given by people, a line through the last five, and the last one or two signs. All tested on the unseen part."""
import sys,pickle; sys.path.insert(0,"/home/claude/neumann/stage3/whole"); from law import *; from principle import fit,say; import beats as B,levels
T=Tongue(sys.argv[1]); S=[]
H_=pickle.load(open("/tmp/h15.pkl","rb"))
for rec,(r,C,_,D) in H_.items():
    if rec=="a54": continue
    n,m=len(C[0].kind),len(D[0].kind); ta,tb=np.arange(n)/250,np.arange(m)/250
    for k,(z,c,d) in enumerate(zip(r["causes"],C,D)):
        if z["support"]==1 and z["unseen"]>100 and c.n>30: S.append(("beats",rec,k,0,Life(ta,c.kind,1,[ta[q.kind==0] for j,q in enumerate(C) if j!=k]),Life(tb,d.kind,1,[tb[q.kind==0] for j,q in enumerate(D) if j!=k])))
for f in"ab":
    for h,K in pickle.load(open(f"/tmp/p{f}.pkl","rb")).items():
        t,g,t2,g2=K["t"]
        for k,(z,c,d) in enumerate(zip(K["R"],K["C"],K["D"])):
            if c.n<40 or d.n<24: continue
            a,b=Life(t,c.kind,2,[t[q.kind==0] for j,q in enumerate(K["C"]) if j!=k],g),Life(t2,d.kind,2,[t2[q.kind==0] for j,q in enumerate(K["D"]) if j!=k],g2); S+=[("on" if q==0 else "off",h,k,q,a,b) for q in(0,1)]
print("lives",len(S)); import collections; R=collections.defaultdict(list); shown=0
for w,h,k,q,a,b in S:
    J=lambda L:[j for j in range(5*L.S,len(L.w)) if L.ok[j] and L.k[j]==q]; ja,jb=J(a),J(b)
    if len(ja)<12 or len(jb)<6: continue
    y=b.w[jb]; X=lambda L,j:np.array([[L.w[i],*[L.w[i-L.S*n] for n in range(1,6 if L.S==1 else 3)],L.w[i-1]] for i in j]); A_,B_=X(a,ja),X(b,jb); n0=numbers(np.zeros(len(ja)),a.w[ja]); plain=told(np.zeros(len(jb)),y,n0).mean(); o={}
    lag=A_.shape[1]-2; med=lambda M:np.c_[M[:,0],M[:,1],np.median(M[:,1:1+lag],1),M[:,-1]]; MA,MB=med(A_),med(B_); best=None
    for nm,u in(("last",(1,)),("lately",(2,)),("other",(3,))): c,s=fit(MA,u); o["people: "+nm]=dens(y,say(MB,u,c),s).mean()-plain; h_=int(.6*len(MA)); c2,s2=fit(MA[:h_],u); v=dens(MA[h_:,0],say(MA[h_:],u,c2),s2).mean(); best=max(best,(v,o["people: "+nm])) if best else (v,o["people: "+nm])
    c2=numbers(np.zeros(h_),a.w[ja][:h_]); o["people: the best of the four"]=best[1] if best[0]>told(np.zeros(len(ja)-h_),a.w[ja][h_:],c2).mean() else 0.
    c,s=fit(A_,tuple(range(1,1+lag))); o["line through the last ones"]=dens(y,say(B_,tuple(range(1,1+lag)),c),s).mean()-plain
    F=form(T,[a],q); l=law(T,a,q,F); o["engine: law of this life"]=(dens(y,*np.array([l.say(b,j) for j in jb]).T).mean()-plain) if l else 0.
    if l and o["engine: law of this life"]>.3 and shown<9: shown+=1; print("  ",w,h,k,"bits a wait",round(o["engine: law of this life"],2),"best of people",round(o["people: the best of the four"],2),l.show()[0],flush=True)
    for nm,v in o.items(): R[w,nm].append(v)
for (w,nm),v in sorted(R.items()): print(f"{w:6} {nm:30} n {len(v)} mean gain over the usual wait {np.mean(v):+.3f} bits, helps {sum(x>0.02 for x in v)}, harms {sum(x<-.02 for x in v)}")
