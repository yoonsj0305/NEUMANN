"""PLAN.md. Uses the frozen G1 programs unchanged; labels only from the evaluator's side."""
import sys,os,random,itertools,collections,time,json
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../inquiry/g1"]
from after import W,fam,callers,G,Learner,FIRST,np,ev
from choose import lib,match
import math
L=lib(); t0=time.process_time(); D=[]
for w,C,hs,posed,sb,so in W:
    nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; S=Learner(G.UNARY,G.BINARY,None,0,len(posed),[],lambda i,x:G.safe(C[posed[i]][2],x,[c[2] for c in C])); n=len(posed); xs=list(range(FIRST)); T=[];K=[]
    for i in range(n): [S.ask(i,x) for x in xs]; a,b=S.tables(i,xs); T.append(a); K.append(b)
    A=np.concatenate(T); f=[collections.Counter(A[:,u][A[:,u]>=0].tolist()) for u in range(S.nz)]; tot=[sum(c.values()) for c in f]
    def bits(M):
        B=np.zeros(M.shape,np.float32)
        for u in range(S.nz):
            q=np.nonzero(M[:,u]>=0)[0]; B[q,u]=[-math.log2((f[u][v]+1)/(tot[u]+len(f[u])+1)) for v in M[q,u].tolist()]
        return B
    Z=S.dom[:85]; R={h:[np.array([(-9 if (v:=g(u)) is None else S.ids.get(v,-9)) for u in Z]) for g in fam(h,C)] for h in nd}; un=[i for i in range(n) if posed[i] not in sb]
    for i in un:
        t=T[i]; b=bits(t); sup=np.zeros(len(t)); best=np.zeros(len(t))
        for j in range(n):
            if j==i or not len(T[j]) or not len(t): continue
            o,sc=match(L,S,t,T[j],b,25.); top=np.zeros(len(t))
            if len(o): np.maximum.at(top,o[:,0],sc)
            sup+=top>0; best=np.maximum(best,top)
        for k in range(len(t)):
            q=t[k]>=0
            if q.sum()<8: continue
            is_=[h for h in nd if any((t[k][q]==r[q]).all() for r in R[h])]; D.append((w,i,int(q.sum()),K[i][k][2],len(set(t[k][q].tolist())),float(sup[k]),float(best[k]),float(b[k].sum()),tuple(is_)))
    print("world",w,"needed",len(nd),"unsolved",len(un),"CPU",round(time.process_time()-t0),flush=True)
X=np.array([d[2:8] for d in D]); y=np.array([len(d[8])>0 for d in D]); wv=np.array([d[0] for d in D]); N=["places","size of the outside","different values","other problems that agree","strongest agreement, bits","bits of its own values"]
def auc(s,y): r=np.empty(len(s)); o=np.argsort(s,kind="stable"); s2=s[o]; r[o]=np.arange(1,len(s)+1); u,inv,c=np.unique(s,return_inverse=True,return_counts=True); m=np.bincount(inv,r)/c; r=m[inv]; p=y.sum(); return (r[y].sum()-p*(p+1)/2)/(p*(len(y)-p))
print("middles of unsolved problems",len(y),"| that are a needed principle, up to one step",int(y.sum()),"= %.1f%%"%(100*y.mean()),"| with >=30 places",int((X[:,0]>=30).sum()),"of which needed %.1f%%"%(100*y[X[:,0]>=30].mean()))
for k,nm in enumerate(N): print("  AUC %-28s %.2f   by world %s"%(nm,auc(X[:,k],y),[round(auc(X[wv==w,k],y[wv==w]),2) for w in range(1,6)]))
F=np.column_stack([X,X[:,0]**2,X[:,3]**2,X[:,0]*X[:,3]]); found=0; ca=[]
for w in range(1,6):
    tr=wv!=w; mu,sd=F[tr].mean(0),F[tr].std(0)+1e-9; Q=np.column_stack([(F-mu)/sd,np.ones(len(F))]); b=np.zeros(Q.shape[1])
    for _ in range(400): p=1/(1+np.exp(-Q[tr]@b)); b+=.5*(Q[tr].T@(y[tr]-p)/tr.sum()-1e-3*b)
    s=Q@b; te=np.nonzero(~tr)[0]; ca.append(round(auc(s[te],y[te]),2)); pick=[]; per=collections.Counter()
    for k in te[np.argsort(-s[te],kind="stable")]:
        if per[D[k][1]]<2 and len(pick)<10: per[D[k][1]]+=1; pick.append(k)
    found+=len(set().union(*[set(D[k][8]) for k in pick]))
print("linear judgement learned on four worlds, AUC on the fifth",ca,"| ten a world, at most two from one problem: distinct needed principles",found,"of 18")
print("CPU",round(time.process_time()-t0))
