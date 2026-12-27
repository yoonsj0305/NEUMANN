"""INQUIRY_CONTRACT section 3, steps 1-3 and the choice of what to pose. Gets: ask(problem, input) for each problem, which problems the base solved, the laws it kept. Never the world's definition.
arms: D joint; S1 alone, not matched; S2 alone, matched against programs the system can write itself (same matcher, same number of comparisons as D)"""
import sys,os,ctypes,itertools,math,time,heapq,collections,subprocess
import numpy as np
H=os.path.dirname(os.path.abspath(__file__))
def lib():
    so="/tmp/inq_match.so"; subprocess.run(["gcc","-O3","-march=native","-shared","-fPIC",H+"/match.c","-o",so],check=True); L=ctypes.CDLL(so); L.match.restype=ctypes.c_long; return L
FIRST,TOTAL,MINP,KEEP,TOP,CAP=64,128,4,8,10,400000
class Learner:
    def __init__(s,U,B,run_law,laws,n_prob,solved,ask):
        """U,B: operations by name. laws: number of kept laws, run_law(k,value)"""
        s.U,s.B,s.ask_,s.solved,s.np=U,B,ask,set(solved),n_prob; s.ids={}; s.val=[]; s.dom=[()]; f=[()]
        for _ in range(7): f=[t+(c,) for t in f for c in range(4)]; s.dom+=f
        for t in s.dom: s.id(t)
        s.nz=85; s.X=[t for t in s.dom if len(t)<=5]; s.nx=len(s.X); s.un=list(U); s.bi=list(B); s.fw={}; s.pre={}; s.cnt=collections.Counter(); s.data=[{} for _ in range(n_prob)]; s.run_law,s.laws=run_law,laws; s.binv={}
        for o in s.un:
            d={}
            for v in s.dom:
                y=s.ap(o,v)
                if y is not None: d.setdefault(y,[]).append(v)
            s.pre[o]={y:(tuple(l) if len(l)<=16 else None) for y,l in d.items()}
        s.inner()
    def id(s,t):
        if t not in s.ids: s.ids[t]=len(s.val); s.val.append(t)
        return s.ids[t]
    def ap(s,o,*a):
        try: r=(s.U[o] if len(a)==1 else s.B[o])(*a)
        except Exception: return None
        return None if len(r)>48 else r
    def inner(s):
        """all programs of the input with <=3 operations, at most one of them binary: values on X. Same function (on X) kept once, shortest first"""
        s.G=[("x",0,0,[t for t in s.X])]; seen={tuple(s.X)}; by={(0,0):[0]}
        for n in(1,2,3):
            new=[]
            for k in(0,1):
                for g in by.get((n-1,k),()):
                    for o in s.un: new.append(((o,s.G[g][0]),n,k,[None if t is None else s.ap(o,t) for t in s.G[g][3]]))
                if k: 
                    for i in range(n):
                        for g in by.get((i,0),()):
                            for h in by.get((n-1-i,0),()):
                                for o in s.bi: new.append(((o,s.G[g][0],s.G[h][0]),n,1,[None if a is None or b is None else s.ap(o,a,b) for a,b in zip(s.G[g][3],s.G[h][3])]))
            for p in new:
                key=tuple(p[3])
                if key in seen: continue
                seen.add(key); s.G.append(p); by.setdefault((p[1],p[2]),[]).append(len(s.G)-1)
        s.by=by; s.uz=np.array([[-1 if t is None or len(t)>3 else s.ids[t] for t in g[3]] for g in s.G],np.int32)
    def ask(s,i,x):
        if x in s.data[i]: return s.data[i][x]
        if len(s.data[i])>=TOTAL: return None
        s.cnt["asked"]+=1; s.data[i][x]=y=s.ask_(i,s.X[x]); return y
    def back(s,S,o):
        """values w with o(w) in S. (set, state): state 'no' = impossible, 'many' = says nothing"""
        out=set()
        for y in S:
            p=s.pre[o].get(y,())
            if p is None: return None,"many"
            out.update(p)
        if len(out)>64: return None,"many"
        return (out,"ok") if out else (None,"no" if max(map(len,S))<=3 else "many")
    def backb(s,S,o,side,g):
        """same for a binary operation whose other input is the known value g; tabulated from the operation itself, no inverse is given by us"""
        k=(o,side,g)
        if k not in s.binv:
            d={}
            for v in s.dom[:5461]:
                y=s.ap(o,v,g) if side==0 else s.ap(o,g,v)
                if y is not None: d.setdefault(y,[]).append(v)
            s.binv[k]={y:tuple(l) for y,l in d.items()}; s.cnt["binary tables"]+=1
        out=set()
        for y in S: out.update(s.binv[k].get(y,()))
        if len(out)>64: return None,"many"
        return (out,"ok") if out else (None,"no" if max(map(len,S))<=3 else "many")
    def step(s,S,o,x):
        if isinstance(o,str): return s.back(S,o)
        g=s.G[o[2]][3][x]
        return (None,"many") if g is None else s.backb(S,o[0],o[1],g)
    def middle(s,i,path,x):
        """the middle value that problem i shows at input x through the outside `path` (outermost first), if it is single. -1 says nothing, -2 impossible"""
        y=s.data[i].get(x)
        if y is None: return -1
        S={y}
        for o in path:
            S,st=s.step(S,o,x)
            if st!="ok": return -2 if st=="no" else -1
        return s.id(next(iter(S))) if len(S)==1 else -1
    def outers(s,i,xs):
        """every outside path of <=3 operations (<=1 binary) that no observation makes impossible: values at xs"""
        res=[]
        def go(path,n,k,Ss):
            res.append((path,n,k,[(-1 if S is None or len(S)!=1 else s.id(next(iter(S)))) for S in Ss]))
            if n==3: return
            nxt=[(o,n+1,k) for o in s.un]
            if k==0: nxt+=[((o,sd,g),n+1+m,1) for m in range(3-n) for g in s.by.get((m,0),()) for o in s.bi for sd in(0,1)]
            for o,n2,k2 in nxt:
                T=[]; ok=False
                for S,x in zip(Ss,xs):
                    s.cnt["peel steps"]+=1
                    if S is None: T.append(None); continue
                    Q,st=s.step(S,o,x)
                    if st=="no": break
                    T.append(Q); ok|=Q is not None
                else:
                    if ok: go(path+(o,),n2,k2,T)
        go((),0,0,[None if s.data[i][x] is None else {s.data[i][x]} for x in xs]); return res
    def tables(s,i,xs):
        """middle place -> middle value for every outside (path above, program below); dropped if the middle is not a function, fewer than MINP places, fewer than 3 different values"""
        O=s.outers(i,xs); xs=np.array(xs); T=[]; C=[]; seen={}
        for path,n,k,vs in O:
            vs=np.array(vs); ok=vs>=0
            if ok.sum()<MINP: continue
            for (m,j),gs in s.by.items():
                if n+m>3 or k+j>1: continue
                for g in gs:
                    u=s.uz[g][xs]; q=ok&(u>=0); s.cnt["outsides tried"]+=1
                    if q.sum()<MINP: continue
                    a,b=u[q],vs[q]; t=np.full(s.nz,-1,np.int32); t[a]=b
                    if (t[a]!=b).any() or (t>=0).sum()<MINP or len(set(b.tolist()))<3: continue
                    h=t.tobytes()
                    if h in seen: continue
                    seen[h]=1; T.append(t); C.append((path,g,n+m,int(q.sum()-(t>=0).sum())))
        return (np.array(T,np.int32).reshape(-1,s.nz)),C
    def known(s):
        """tables on the 85 places of everything already at hand: the input itself, operations, kept laws, and two steps of them"""
        Z=s.dom[:85]; one=[lambda v,o=o:s.ap(o,v) for o in s.un]+[lambda v,k=k:s.run_law(k,v) for k in range(s.laws)]; F=[list(Z)]; lev=[list(Z)]
        for _ in(1,2):
            lev=[[None if t is None else f(t) for t in r] for r in lev for f in one]; F+=lev
        F+=[[None if a is None or b is None else s.ap(o,a,b) for a,b in zip(p,q)] for o in s.bi for p in F[:1+len(one)] for q in F[:1+len(one)]]
        return np.unique(np.array([[-1 if t is None else s.id(t) for t in r] for r in F],np.int32),axis=0)
    def pool(s,n):
        """programs the system can write itself, short first, distinct on the 85 places"""
        Z=s.dom[:85]; one=[lambda v,o=o:s.ap(o,v) for o in s.un]+[lambda v,k=k:s.run_law(k,v) for k in range(s.laws)]; lev={0:[list(Z)]}; seen={tuple(Z)}; out=[]; c=0
        while len(out)<n and c<8:
            c+=1; new=[]
            def gen():
                for r in lev[c-1]:
                    for f in one: yield [None if t is None else f(t) for t in r]
                for i in range(c):
                    for p in lev[i]:
                        for q in lev[c-1-i]:
                            for o in s.bi: yield [None if a is None or b is None else s.ap(o,a,b) for a,b in zip(p,q)]
            for r in gen():
                s.cnt["programs written"]+=1; k=tuple(r)
                if k in seen: continue
                seen.add(k); new.append(r); out.append((c,r))
                if len(out)>=n: break
            lev[c]=new
        return np.array([[-1 if t is None else s.id(t) for t in r] for _,r in out],np.int32),[c for c,_ in out]
    def full(s,i,c):
        """middle table from everything asked so far, any place; None when it is not a function"""
        t={}
        for x in s.data[i]:
            u=s.G[c[1]][3][x]
            if u is None: continue
            v=s.middle(i,c[0],x)
            if v==-2: return None
            if v<0: continue
            u=s.id(u)
            if t.setdefault(u,v)!=v: return None
        return t
def match(L,s,A,B,bits,need):
    out=np.empty((CAP,2),np.int64); sc=np.empty(CAP,np.float32); c=ctypes.c_int64(); P=lambda a,t:a.ctypes.data_as(ctypes.POINTER(t)); A=np.ascontiguousarray(A); B=np.ascontiguousarray(B); bits=np.ascontiguousarray(bits,np.float32)
    n=L.match(P(A,ctypes.c_int32),ctypes.c_long(len(A)),P(B,ctypes.c_int32),ctypes.c_long(len(B)),s.nz,MINP,P(bits,ctypes.c_float),ctypes.c_float(need),P(out,ctypes.c_int64),P(sc,ctypes.c_float),ctypes.c_long(CAP),ctypes.byref(c)); s.cnt["comparisons"]+=len(A)*len(B); s.cnt["agreeing pairs"]+=c.value; return out[:n],sc[:n]
