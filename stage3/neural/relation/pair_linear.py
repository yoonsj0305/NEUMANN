"""PLAN 3 and 4. A linear learner given the same agreeing pairs with the same marks as the reader's first lesson; then every relation on the five worlds, pair by pair and problem by problem."""
import sys,os,io,contextlib,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+"/../i0"); W5="/home/claude/i0/w5"
sys.argv=["train.py","/home/claude/i0/worlds","1200","N","0","-","1"]; import train as T; from net import *; import time
t0=time.process_time(); r=np.random.default_rng(11)
def rowfeat(d,idx):
    """average and largest pair facts and the exact world facts of the tables idx"""
    row=d["row"].astype(int); st=np.searchsorted(row,np.arange(len(d["own"])+1)); out=np.zeros((len(idx),2*NF+NG),np.float32); pf=d["pf"].astype(np.float32); ent=d["ent"].astype(int); E=[]
    for k,i in enumerate(idx): e=ent[st[i]:st[i+1]]; q=pf[e]; out[k,:NF]=q.mean(0); out[k,NF:2*NF]=q.max(0); out[k,2*NF:]=d["glob"][i]; E.append(set(e.tolist()))
    return out,E
def pairfeat(d,p):
    a,A=rowfeat(d,p[:,0]); b,B=rowfeat(d,p[:,1]); sh=np.array([[len(x&y)/64,len(x&y)/max(min(len(x),len(y)),1),min(len(x),len(y))/64] for x,y in zip(A,B)],np.float32); return np.concatenate([abs(a-b),a*b,sh,sh*sh],1)
X=[];Y=[]
for f in T.F[:900]:
    d=load(f); p=d["pairs"].astype(int); y=d["y"]
    if not len(p): continue
    s=(y[p[:,0]]>0)&(y[p[:,0]]==y[p[:,1]]); g=np.nonzero(s)[0]; h=np.nonzero(~s)[0]; g=r.permutation(g)[:48]; h=r.permutation(h)[:48]; k=np.concatenate([g,h]); X.append(pairfeat(d,p[k])); Y.append(s[k])
X=np.concatenate(X); Y=np.concatenate(Y).astype(np.float32); mu,sd=X.mean(0),X.std(0)+1e-3; X=(X-mu)/sd; print("pairs in the lessons",len(Y),"same law",int(Y.sum()),"features",X.shape[1],"CPU",round(time.process_time()-t0),flush=True); n=len(Y); va=r.random(n)<.1; best=None
def auc_(s,y): o=np.argsort(s); q=np.empty(len(s)); q[o]=np.arange(1,len(s)+1); m=y.sum(); return (q[y].sum()-m*(m+1)/2)/(m*(len(y)-m))
for lam in(1e-5,1e-3,1e-2):
    w=jnp.zeros(X.shape[1]); b=jnp.zeros(()); op=optax.adam(3e-3); P=(w,b); S=op.init(P); w1=np.where(Y>0,(1-Y).sum()/max(Y.sum(),1),1.).astype(np.float32)
    @jax.jit
    def up(P,S,x,y,c):
        L=lambda P:(c*jax.nn.softplus(-(2*y-1)*(x@P[0]+P[1]))).mean()+lam*(P[0]**2).sum(); g=jax.grad(L)(P); u,S=op.update(g,S,P); return optax.apply_updates(P,u),S
    tr=np.nonzero(~va)[0]
    for e in range(12):
        q=r.permutation(tr)
        for i in range(0,len(q)-512,512): P,S=up(P,S,X[q[i:i+512]],Y[q[i:i+512]],w1[q[i:i+512]])
    a=auc_(X[va]@np.asarray(P[0]),Y[va]>0); print("penalty",lam,"held-out lessons AUC %.3f"%a); best=max(best or (0,),(a,lam,np.asarray(P[0]),float(P[1])),key=lambda z:z[0])
print("CPU",round(time.process_time()-t0),flush=True)
R=json.load(open(H+"/../i0/run/choices.json")); json.dump({},open("/tmp/none.json","w")); sys.argv=["judge5.py",W5,"/tmp/none.json"]
with contextlib.redirect_stdout(io.StringIO()): import judge5 as J
tot={}
for w in range(1,6):
    d=load(f"{W5}/w{w}.npz"); p=d["pairs"].astype(int); s=((pairfeat(d,p)-mu)/sd)@best[2]; own=d["own"].astype(int); C,hs,posed,sb,so=J.W[w]; free=d["free"]; bits=np.minimum(d["glob"][p[:,0],4],d["glob"][p[:,1],4]); A=d["table"]; dv=np.array([len(set(a[(a>=0)&(b>=0)].tolist())) for a,b in zip(A[p[:,0]],A[p[:,1]])]); sc=dict(linear=s,N1=R["N1"][str(w)]["near"],N2=R["N2"][str(w)]["near"],N3=R["N3"][str(w)]["near"],U1=R["U1"][str(w)]["near"],bits=bits,values=dv)
    print("world",w,"pair AUC",{k:round(float(J.auc(np.array(v),J.SAME[w])),2) for k,v in sc.items()}); PP=sorted({(own[a],own[b]) for a,b in p}); PP=[(i,j) for i,j in PP if free[i] or free[j]]; share=np.array([any({posed[i],posed[j]}<=set(J.callers(C,posed,h)) for h in hs) for i,j in PP]); o1,o2=own[p[:,0]],own[p[:,1]]; line={}
    for k,v in sc.items():
        v=np.array(v); m=np.array([v[(o1==i)&(o2==j)].max() for i,j in PP]); q=np.argsort(-m,kind="stable")[:10]; line[k]=(round(float(J.auc(m,share)),2),int(share[q].sum())); tot.setdefault(k,[]).append(line[k])
    print("        problem pairs",len(PP),"that share a law",int(share.sum()),"| (AUC, sharing among the ten closest)",line,flush=True)
print("mean over worlds: AUC by problem pair",{k:round(np.mean([a for a,_ in v]),2) for k,v in tot.items()},"| sharing among the ten closest, five worlds",{k:sum(b for _,b in v) for k,v in tot.items()},"| CPU",round(time.process_time()-t0))
