"""Concepts nobody named: from one unsolved problem, a table that is left when a few known steps are taken off both sides, and a guess of what it would answer elsewhere. It stands if another unsolved problem bears it out where it had seen nothing."""
from relate import *; from kern import *; RL=ct.CDLL(B_+"/rel.so"); O_=np.dtype([("score","f4"),("s","i4"),("b","i4"),("z","i4"),("hit","i4"),("new","i4"),("same","i4")]); KA,KBB,NSA,NSB=30,150,25,25; P5=5**np.arange(12)
def tok(v): return -1 if v is None else int(sum((v[i] if i<len(v) else 4)*P5[i] for i in range(12))) if len(v)<=12 else -1
def tail(B,row,most,mind=10):
    """states of one problem, cheapest first: (price, steps, row of answers) with enough known and enough different"""
    out=[]
    for c,st in states(B,row,2,300):
        r=np.empty(WW,np.int32); L.single(st,P(r)); L.slim(st)
        if (r>=0).sum()>=60 and len(set(r[r>=0].tolist()))>=mind: out.append((c,B.path[st],r))
        if len(out)>=most: break
    return out
class Images:
    """the shortest programs as what they make of the places of this world"""
    def __init__(s,k): 
        s.q={}; s.M=np.full((k,WW),-1,np.int32); R0=np.empty(WW,np.int32); s.U=[]; s.ok=[]; seen=set()
        for b in range(k):
            L.shelfrow(b,P(R0))
            for x in range(WW):
                if R0[x]>=0 and len(v:=val(int(R0[x])))<=11:
                    if v not in s.q: s.q[v]=len(s.U); s.U.append(v)
                    s.M[b,x]=s.q[v]
        s.F=seeall(s.U)
def prepare(B,rows):
    L.reset(); B.kc={}; B.hc={}; B.path={}; return {n:tail(B,row,max(NSA,NSB)) for n,row in rows.items()}
def concepts(St,Im,others,kind="deep",need=60.,cap=400,ridge=.003):
    """St: problem -> states of the ones concepts are made from; others: (key, states) they are tried on. -> best relations"""
    keys=[(n,z) for n,q in others.items() for z in range(len(q))]; S=np.array([[tok(val(int(v))) if v>=0 else -1 for v in others[n][z][2]] for n,z in keys],np.int32); w=np.zeros(S.shape,np.float32)
    for i,r in enumerate(S): u,c=np.unique(r[r>=0],return_counts=True); f=dict(zip(u.tolist(),(-np.log2(c/c.sum())).tolist())); w[i]=[f.get(int(v),0) for v in r]
    order=I32(np.random.default_rng(0).permutation(WW)); out=[]
    for n,q in St.items():
        q=q[:NSA]; T0=np.array([[tok(val(int(v))) if v>=0 else -1 for v in r] for _,_,r in q],np.int32); V=[[val(int(v)) if v>=0 else None for v in r] for _,_,r in q]; zi=I32([i for i,(m,_) in enumerate(keys) if m!=n]); done=set()
        for a in range(KA):
            img=Im.M[a]; k=img.tobytes()
            if k in done or (img>=0).sum()<60: continue
            done.add(k); uq=np.unique(img[img>=0]); pos={int(u):i for i,u in enumerate(uq)}
            if len(uq)<30: continue
            good=[]; Y=[]; seen=[]
            for s in range(len(q)):
                t={}; okk=True
                for x in range(WW):
                    if img[x]<0 or T0[s,x]<0: continue
                    if t.setdefault(int(img[x]),x)!=x and T0[s,t[int(img[x])]]!=T0[s,x]: okk=False; break
                if not okk or len(t)<30 or len({T0[s,x] for x in t.values()})<8: continue
                y=np.zeros((len(uq),NO*5),np.float32); z=np.full(len(Im.U),-1,np.int32)
                for u,x in t.items(): y[pos[u]]=out_([V[s][x]])[0]; z[u]=T0[s,x]
                good.append(s); Y.append(y); seen.append(z)
            if not good: continue
            FA=Im.F[uq]; I=solve_(FA,kind,ridge).astype(np.float32); Kq=kernel(Im.F,FA,kind,2 if False else 3).astype(np.float32); C=(Kq@(I@np.concatenate(Y,1))).reshape(len(Im.U),len(good),NO,5).argmax(3); stop=np.cumsum(C==4,2)>0; C=np.where(stop,4,C); Pq=I32((C*P5[None,None,:]).sum(2).T); Tq=I32(np.array(seen)); o=np.empty(cap,O_); Sz=np.ascontiguousarray(S[zi]); wz=np.ascontiguousarray(w[zi])
            m=RL.foretell(P(Pq),P(Tq),len(good),len(Im.U),P(Im.M),len(Im.M),P(Sz),P(wz),len(zi),WW,P(order),ct.c_float(need),o.ctypes.data_as(ct.c_void_p),cap)
            for e in o[:m]: out.append(dict(score=float(e["score"]),hit=int(e["hit"]),new=int(e["new"]),same=int(e["same"]),a=n,sa=good[e["s"]],Ba=a,b=keys[zi[e["z"]]][0],sb=keys[zi[e["z"]]][1],Bb=int(e["b"]),price=q[good[e["s"]]][0]+math.log2(a+1)+math.log2(int(e["b"])+1)+others[keys[zi[e["z"]]][0]][keys[zi[e["z"]]][1]][0]))
    out.sort(key=lambda r:-(r["score"]-r["price"])); return out
