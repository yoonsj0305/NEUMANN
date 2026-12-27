"""PLAN.md 4: hint.py with uninformative matches removed"""
"""PLAN.md. Uses the frozen G1 programs unchanged; labels only from the evaluator's side."""
import sys,os,random,itertools,collections,time,json
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../inquiry/g1"]
from after import W,fam,callers,G,Learner,FIRST,np,ev
from choose import lib,match
import math
L=lib(); t0=time.process_time(); D=[]; loose=0
for w,C,hs,posed,sb,so in W:
    nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; S=Learner(G.UNARY,G.BINARY,None,0,len(posed),[],lambda i,x:G.safe(C[posed[i]][2],x,[c[2] for c in C])); n=len(posed); xs=list(range(FIRST)); T=[];K=[]
    for i in range(n): [S.ask(i,x) for x in xs]; a,b=S.tables(i,xs); T.append(a); K.append(b)
    A=np.concatenate(T); f=[collections.Counter(A[:,u][A[:,u]>=0].tolist()) for u in range(S.nz)]; tot=[sum(c.values()) for c in f]
    def bits(M):
        B=np.zeros(M.shape,np.float32)
        for u in range(S.nz):
            q=np.nonzero(M[:,u]>=0)[0]; B[q,u]=[-math.log2((f[u][v]+1)/(tot[u]+len(f[u])+1)) for v in M[q,u].tolist()]
        return B
    Z=S.dom[:85]; other=[np.array([(-9 if (v:=g(u)) is None else S.ids.get(v,-9)) for u in Z]) for w2,C2,hs2,*_ in W if w2!=w for h in hs2 for g in fam(h,C2)]; R={h:[np.array([(-9 if (v:=g(u)) is None else S.ids.get(v,-9)) for u in Z]) for g in fam(h,C)] for h in nd}; un=[i for i in range(n) if posed[i] not in sb]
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
            is_=[h for h in nd if any((t[k][q]==r[q]).all() for r in R[h])]; loose+=bool(is_); is_=[] if is_ and any((t[k][q]==r[q]).all() for r in other) else is_; D.append((w,i,int(q.sum()),K[i][k][2],len(set(t[k][q].tolist())),float(sup[k]),float(best[k]),float(b[k].sum()),tuple(is_)))
    print("world",w,"needed",len(nd),"unsolved",len(un),"CPU",round(time.process_time()-t0),flush=True)
X=np.array([d[2:8] for d in D]); y=np.array([len(d[8])>0 for d in D]); wv=np.array([d[0] for d in D]); N=["places","size of the outside","different values","other problems that agree","strongest agreement, bits","bits of its own values"]
def auc(s,y): r=np.empty(len(s)); o=np.argsort(s,kind="stable"); s2=s[o]; r[o]=np.arange(1,len(s)+1); u,inv,c=np.unique(s,return_inverse=True,return_counts=True); m=np.bincount(inv,r)/c; r=m[inv]; p=y.sum(); return (r[y].sum()-p*(p+1)/2)/(p*(len(y)-p))
print("middles of unsolved problems",len(y),"| that are a needed principle, up to one step",int(y.sum()),"= %.1f%%"%(100*y.mean()),"| with >=30 places",int((X[:,0]>=30).sum()),"of which needed %.1f%%"%(100*y[X[:,0]>=30].mean()))
for k,nm in enumerate(N): print("  AUC %-28s %.2f   by world %s"%(nm,auc(X[:,k],y),[round(auc(X[wv==w,k],y[wv==w]),2) for w in range(1,6)]))
def ten(score,ok,r=None):
    """ten a world, at most two from one problem, among the middles allowed by ok"""
    c=0
    for w in range(1,6):
        te=np.nonzero((wv==w)&ok)[0]; per=collections.Counter(); pick=[]
        for k in te[np.argsort(-score[te],kind="stable")]:
            if per[D[k][1]]<2 and len(pick)<10: per[D[k][1]]+=1; pick.append(k)
        c+=len(set().union(*[set(D[k][8]) for k in pick]))
    return c
F=np.column_stack([X,X[:,0]**2,X[:,3]**2,X[:,0]*X[:,3]]); found=0; ca=[]
for w in range(1,6):
    tr=wv!=w; mu,sd=F[tr].mean(0),F[tr].std(0)+1e-9; Q=np.column_stack([(F-mu)/sd,np.ones(len(F))]); b=np.zeros(Q.shape[1])
    for _ in range(400): p=1/(1+np.exp(-Q[tr]@b)); b+=.5*(Q[tr].T@(y[tr]-p)/tr.sum()-1e-3*b)
    s=Q@b; te=np.nonzero(~tr)[0]; ca.append(round(auc(s[te],y[te]),2)); pick=[]; per=collections.Counter()
    for k in te[np.argsort(-s[te],kind="stable")]:
        if per[D[k][1]]<2 and len(pick)<10: per[D[k][1]]+=1; pick.append(k)
    found+=len(set().union(*[set(D[k][8]) for k in pick]))
rr=np.random.default_rng(1); al=np.zeros(len(F))
for w in range(1,6):
    tr=wv!=w; mu,sd=F[tr].mean(0),F[tr].std(0)+1e-9; Q=np.column_stack([(F-mu)/sd,np.ones(len(F))]); b=np.zeros(Q.shape[1])
    for _ in range(400): p=1/(1+np.exp(-Q[tr]@b)); b+=.5*(Q[tr].T@(y[tr]-p)/tr.sum()-1e-3*b)
    al[~tr]=(Q@b)[~tr]
for nm,ok in(("all middles",np.ones(len(y),bool)),(">=20 places and >=8 different values",(X[:,0]>=20)&(X[:,2]>=8)),(">=30 places and >=12 different values",(X[:,0]>=30)&(X[:,2]>=12))):
    print("  distinct needed of 18 |",nm,"| random %.1f"%np.mean([ten(rr.random(len(y)),ok) for _ in range(200)]),"| linear",ten(al,ok),"| most other problems that agree, then bits",ten(X[:,3]*1e4+X[:,4],ok),"| share needed %.1f%%"%(100*y[ok].mean()))
print("linear judgement learned on four worlds, AUC on the fifth",ca,"| ten a world, at most two from one problem: distinct needed principles",found,"of 18")
print("matches before / after removing middles that also match a principle of another world",loose,int(y.sum()))
for a in("D","S1","S2_20000","S2_60000","S2_200000"):
    n0=n1=0
    for w,C,hs,posed,sb,so in W:
        nd=[h for h in hs if any(i not in sb and i in so for i in callers(C,posed,h))]; fo=[g for w2,C2,hs2,*_ in W if w2!=w for h in hs2 for g in fam(h,C2)]; g0=set(); g1=set()
        for z in json.load(open(f"{H}/../inquiry/g1/run/{a}_w{w}.json"))["chosen"]:
            t=[(tuple(u),tuple(v)) for u,v in z["table"]]
            if len(t)<8: continue
            m={h for h in nd if any(all(g(u)==v for u,v in t) for g in fam(h,C))}; g0|=m
            if m and not any(all(g(u)==v for u,v in t) for g in fo): g1|=m
        n0+=len(g0); n1+=len(g1)
    print("G1 arm",a,"distinct needed: as judged",n0,"| only middles that match no other world's principle",n1)
print("CPU",round(time.process_time()-t0))
