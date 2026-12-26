# (1) applications of one complete enumeration by size, for the engine's 4 leaves and for the flat language with n-1..n-8;  (2) what the flat language solves on the openable problems
import sys, json, time, ctypes, statistics as st
sys.path.insert(0,"."); import a6; X=a6.X; L=X._L; I64,I32,D=X.I64,X.I32,X.D
def enum(names,cols,ys,M):
    m=len(ys); flat=[float(v) for c in cols for v in c]
    if max(max(flat),max(ys))>1e15 or min(ys)<0: return None
    a,s,ck,cut,sz,nl,out,no=I64(0),I64(0),I64(0),ctypes.c_int(0),(I64*64)(),ctypes.c_int(0),(I32*64)(),(I32*1)()
    r=L.enum_lang(len(cols),len(cols),m,(D*len(flat))(*flat),(D*m)(*map(float,ys)),0,no,0,no,M,0,1e-30,1e30,ctypes.byref(a),out,64,ctypes.byref(s),ctypes.byref(ck),ctypes.byref(cut),sz,ctypes.byref(nl)); T=[]
    for i in range(L.hit_count()):
        L.hit_get(i,out); p=[0]
        def rd():
            o=out[p[0]]; p[0]+=1
            return names[o-100] if o>=100 else (X.OPS[o],rd()) if o<5 else (X.OPS[o],rd(),rd())
        T.append(rd())
    return T,a.value,r,list(sz[:nl.value])
def flat(off,y,W,M):
    n=len(y); names=["x"]+[f"r{k}" for k in range(1,W+1)]; pts=range(W,n); return enum(names,[[off+i for i in pts]]+[[y[i-k] for i in pts] for k in range(1,W+1)],[y[i] for i in pts],M)
def flatpred(t,off,y,W,nj):
    y=list(y)
    for _ in range(nj):
        i=len(y); v=X.ev(t,{"x":off+i,**{f"r{k}":y[i-k] for k in range(1,W+1)}})
        if v is None: return None
        y.append(v)
    return y[-nj:]
if __name__=="__main__":
    R=[json.loads(l) for p in (0,1) for l in open(f"all_{p}.jsonl")]; It={i[0]:i for i in X.items("ABS")}
    op=[r for r in R if r[1] in ("longer","lags") and any(len(t)>5 and t[5] for t in r[4])]; app={(W,M):[] for W in (3,8) for M in (1,2,3,4)}; tm={}
    for r in op:
        it=It[r[0]]
        for W,M in app:
            t=time.time(); z=flat(it[1],it[2][:16],W,M); app[W,M].append(z[1]) if z else None; tm.setdefault((W,M),[]).append(time.time()-t)
    for k in app: print("own values",k[0],"operations <=",k[1],"applications median",f"{st.median(app[k]):.3g}","seconds",round(st.median(tm[k]),4))
    ok={}
    for W in (3,4,5,6,8):
        s=0;w=0
        for r in op:
            it=It[r[0]]; z=flat(it[1],it[2][:16],W,4)
            if z and z[0]:
                u=min(z[0],key=X.ops); g=flatpred(u,it[1],it[2][:16],W,14)==it[2][16:30]; s+=g; w+=not g; ok.setdefault(r[0],{})[W]=(X.ops(u),g)
        print("flat language with",W,"own values, complete to 4 operations: right",s,"wrong",w,"of",len(op))
    json.dump(ok,open("flat.json","w"))
