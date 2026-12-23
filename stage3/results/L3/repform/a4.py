# Evaluator-side scan on the ABS external problems (used data). A representation = a table made from the problem's own table with inverses of existing operations.
# The engine's language and its difference layers are left alone; the law of the new table is searched completely up to 4 operations.
import sys, json, itertools, os, time
sys.path.insert(0,"/home/claude/neumann/stage3")
import ext_audit as X
def lagname(c,s): return ("y-" if s>0 else "y+")+"".join(f"[{k}*{v}]" for k,v in sorted(c.items()))
def frames():
    F={"same":None}
    # q: own earlier values, at most 2 operations out of add/dbl over references n-1..n-3 (coefficients >= 0) ; both inverses of add/sub: y=q+y' and y=y'-q
    base=[(1,0,0),(0,1,0),(0,0,1)]; S0=set(base); add=lambda a,b: tuple(x+y for x,y in zip(a,b))
    S1={add(a,b) for a in S0 for b in S0}; S2={add(a,b) for a in S1 for b in S0}|{tuple(2*x for x in a) for a in S1}
    for c in sorted(S0|S1|S2):
        d={k+1:v for k,v in enumerate(c) if v}
        for s in (1,-1): F[lagname(d,s)]=("lin",d,s)
    # differences of own values as q (sub): y = 2*r1-r2+y' etc.
    for c in ((2,-1,0),(1,1,-1),(1,-1,1),(2,0,-1),(0,2,-1),(3,-1,0),(3,-2,0),(3,-3,1),(0,1,-1),(1,-1,0),(1,0,-1),(2,1,-1),(2,-1,-1),(2,1,-2),(4,-1,0)):
        F[lagname({k+1:v for k,v in enumerate(c) if v},1)]=("lin",{k+1:v for k,v in enumerate(c) if v},1)
    for k in range(4,9):      # the reference point is moved further back
        F[f"y-y(n-{k})"]=("lin",{k:1},1); F[f"y+y(n-{k})"]=("lin",{k:1},-1)
    F["y-y(n/2)"]=("half",1); F["y-2y(n/2)"]=("half",2)
    for k in (1,2): F[f"y/y(n-{k})"]=("div",k)
    F["y/n"]=("divn",); F["sum"]=("sum",)
    return F
def make(f,off,y):
    """table of the new representation as (offset, list) or None"""
    if f is None: return off,list(y)
    k=f[0]
    if k=="lin":
        L=max(f[1]); out=[y[i]-f[2]*sum(c*y[i-j] for j,c in f[1].items()) for i in range(L,len(y))]; o=off+L
    elif k=="half":
        st=next((i for i in range(len(y)) if (off+i)//2>=off and off+i>(off+i)//2),None)
        if st is None: return None
        out=[y[i]-f[1]*y[(off+i)//2-off] for i in range(st,len(y))]; o=off+st
    elif k=="div":
        if any(y[i-f[1]]==0 or y[i]%y[i-f[1]] for i in range(f[1],len(y))): return None
        out=[y[i]//y[i-f[1]] for i in range(f[1],len(y))]; o=off+f[1]
    elif k=="divn":
        if off<1 or any(v%(off+i) for i,v in enumerate(y)): return None
        out=[v//(off+i) for i,v in enumerate(y)]; o=off
    else: out=list(itertools.accumulate(y)); o=off
    return None if min(out)<0 or max(out)>1e15 else (o,out)
def decode(f,off,y,new):
    """values of y that follow, from the predicted values of the new table"""
    if f is None: return list(new)
    y=list(y); n0=len(y); s=sum(y)
    for v in new:
        i=len(y); k=f[0]
        q=(v+f[2]*sum(c*y[i-j] for j,c in f[1].items()) if k=="lin" else v+f[1]*y[(off+i)//2-off] if k=="half" else v*y[i-f[1]] if k=="div" else v*(off+i) if k=="divn" else v-s)
        y.append(q); s+=q
    return y[n0:]
def scan(off,shown,judged,M=4):
    """{frame: (size of the smallest reproducing law of the new table, its layer, right?, evidence points, bits per value)}"""
    R={}
    for name,f in frames().items():
        t=make(f,off,shown)
        if t is None or len(t[1])<8: continue
        o,w=t; best=None; tabs=X.layers(o,w)
        for k in range(len(tabs)):
            if len(tabs[k])<7: continue
            T,tot,done,_=X.horizon(tabs[k],M)
            for u in T:
                z=X.ops(u)+k
                if best is not None and z>=best[0]: continue
                e=X.predict(u,tabs[:k+1],o+len(w)-1+len(judged)); p=None if e is None else decode(f,off,shown,[e[n] for n in range(o+len(w),o+len(w)+len(judged))])
                best=(z,k,p==list(judged),len(tabs[k])-3,u)
        R[name]=(best,sum(v.bit_length() for v in w)/len(w))
    return R
if __name__=="__main__":
    part,parts=int(sys.argv[1]),int(sys.argv[2]); O=f"scan_{part}.jsonl"; done={json.loads(l)[0] for l in open(O)} if os.path.exists(O) else set()
    It=X.items("ABS"); print(len(It),len(frames()),flush=True)
    with open(O,"a") as h:
        for i,it in enumerate(It):
            if i%parts!=part or it[0] in done: continue
            t=time.time(); r=scan(it[1],it[2][:16],it[2][16:30]); h.write(json.dumps([it[0],r,round(time.time()-t,2)])+"\n"); h.flush()
