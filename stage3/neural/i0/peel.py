"""From answers to questions to what a learner may see: the peeled middles of every problem of a world and exact features of them. Knows nothing of how the world was made.
Uses the frozen peeling of arch/inquiry/g1/learner.py unchanged."""
import sys,os,ctypes,subprocess,math,collections
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); S_=H+"/../.."; sys.path[:0]=[S_,S_+"/arch/inquiry/g1"]
import loop2 as G; from learner import Learner,FIRST
G.set_domain("list"); NZ=85; MINP=8
def clib():
    so=f"/tmp/i0_agg_{os.getpid()}.so"; subprocess.run(["gcc","-O3","-march=native","-shared","-fPIC",H+"/agg.c","-o",so],check=True); L=ctypes.CDLL(so); os.remove(so); L.agg.restype=ctypes.c_long; return L
def sub(a,b):
    i=0
    for t in b: i+=i<len(a) and a[i]==t
    return i==len(a)
def pairf(u,v):
    """exact facts about one place u and its middle value v (both short lists over 0..3). Chosen by us"""
    lu,lv=len(u),len(v); h=lambda t:[t.count(s) for s in range(4)]; hu,hv=h(u),h(v); one=lambda a,b:[float(bool(a and b and (b[0]-a[0])%4==d)) for d in range(4)]; r=u[::-1]
    f=[lu==0,lu==1,lu==2,lu==3,lv==0,lv==lu,lv==2*lu,lv>lu,min(lv,16)/8,min(lv/max(lu,1),8)/4,v==u,v==r,v==tuple(sorted(u)),v==u+u,v==tuple(t for t in u for _ in(0,1)),v==tuple(dict.fromkeys(u)),v[:lu]==u,v[-lu:]==u if lu else lv==0,v[:lu]==r,u[:lv]==v,u[lu-lv:]==v if lv<=lu else 0,sorted(u)==sorted(v),set(u)==set(v),set(v)<=set(u),set(u)<=set(v),sub(u,v),sub(v,u),v==v[::-1],list(v)==sorted(v),len(set(v))<=1,len(set(v))/4]
    f+=[hv[s]/max(lv,1) for s in range(4)]+[hu[s]/max(lu,1) for s in range(4)]+[float(sorted(hv)==sorted(hu))]+[float(lv>0 and lu>0 and set(v)=={(t+d)%4 for t in u}) for d in(1,2,3)]+one(u,v)+one(r,v[::-1])+one(r,v)
    f+=[sum(a==b for a,b in zip(v,v[1:]))/max(lv-1,1),float(lv%2==0),float(lv>=2 and v[:lv//2]==v[lv-lv//2:]),float(lv>=2 and v[::2]==v[1::2]),1.]
    return [float(x) for x in f]
NF=len(pairf((1,2),(2,)))
class Peeler:
    def __init__(s): s.L=clib(); s.S=Learner(G.UNARY,G.BINARY,None,0,1,[],None); s.fc={}
    def world(s,answers,seed=0):
        """answers: for each problem, its answer (or None) at the FIRST smallest inputs. Returns arrays for the learners and a sample of agreeing pairs"""
        S=s.S; n=len(answers); S.np=n; S.data=[{x:a[x] for x in range(FIRST)} for a in answers]; S.ask_=None; S.cnt.clear()
        T=[];size=[];conf=[];loc={}; V=[]
        for i in range(n):
            t,c=S.tables(i,list(range(FIRST))); keep=(t>=0).sum(1)>=MINP if len(t) else np.zeros(0,bool); t=t[keep]; c=[z for z,k in zip(c,keep) if k]; q=np.full(t.shape,-1,np.int16)
            for a,b in zip(*np.nonzero(t>=0)):
                v=int(t[a,b])
                if v not in loc: loc[v]=len(V); V.append(S.val[v])
                q[a,b]=loc[v]
            T.append(q); size.append([z[2] for z in c]); conf.append([z[3] for z in c])
        if len(V)>32000: return None
        A=np.concatenate(T); own=np.concatenate([np.full(len(t),i) for i,t in enumerate(T)]).astype(np.int32); f=[np.bincount(A[:,u][A[:,u]>=0],minlength=1) for u in range(NZ)]; W=np.zeros(A.shape,np.float32)
        for u in range(NZ):
            q=np.nonzero(A[:,u]>=0)[0]
            if len(q): c=f[u]; W[q,u]=-np.log2((c[A[q,u]]+1)/(c.sum()+(c>0).sum()+1))
        off=np.cumsum([0]+[len(t) for t in T]); best=np.zeros((len(A),n),np.float32); num=np.zeros((len(A),n),np.int32); prs=[]; P=lambda a,t:a.ctypes.data_as(ctypes.POINTER(t))
        for i in range(n):
            for j in range(n):
                if i==j or not len(T[i]) or not len(T[j]): continue
                b=np.zeros(len(T[i]),np.float32); c=np.zeros(len(T[i]),np.int32); pr=np.zeros((400,2),np.int32); ti=np.ascontiguousarray(T[i]); w=np.ascontiguousarray(W[off[i]:off[i+1]])
                k=s.L.agg(P(ti,ctypes.c_int16),ctypes.c_long(len(ti)),P(T[j],ctypes.c_int16),ctypes.c_long(len(T[j])),NZ,MINP,P(w,ctypes.c_float),P(b,ctypes.c_float),P(c,ctypes.c_int32),P(pr,ctypes.c_int32),ctypes.c_long(400 if i<j else 0),ctypes.c_uint64(seed*1000+i*50+j+7)); best[off[i]:off[i+1],j]=b; num[off[i]:off[i+1],j]=c
                if i<j and k: prs.append(pr[:k]+[off[i],off[j]])
        srt=-np.sort(-best,1)[:,:4]; srt=np.pad(srt,((0,0),(0,4-srt.shape[1]))); pl=(A>=0).sum(1); dv=np.array([len(set(r[r>=0].tolist())) for r in A])
        g=np.column_stack([pl/64,dv/32,np.concatenate(size)/3,np.minimum(np.concatenate(conf),64)/32,W.sum(1)/256,(best>0).sum(1)/8,(best>25).sum(1)/8,srt/128,np.log1p(num.sum(1))/8]).astype(np.float32)
        r,c=np.nonzero(A>=0); key=c.astype(np.int64)*40000+A[r,c]; uq,inv=np.unique(key,return_inverse=True); Fp=np.zeros((len(uq),NF),np.float16)
        for k,z in enumerate(uq.tolist()):
            kk=(z//40000,V[z%40000])
            if kk not in s.fc: s.fc[kk]=np.array(pairf(S.val[kk[0]],kk[1]),np.float16)
            Fp[k]=s.fc[kk]
        return dict(place=(uq//40000).astype(np.uint8),pf=Fp,row=r.astype(np.int32),ent=inv.astype(np.int32),glob=g,own=own,pairs=np.concatenate(prs) if prs else np.zeros((0,2),np.int32),table=A,vals=V)
NG=12
