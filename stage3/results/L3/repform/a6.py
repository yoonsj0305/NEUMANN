# Is there a signal? Every short term q the search already visits is a wrong answer; what it leaves over (y-q, q-y, y+q, y/q) is a possible new table.
# No list of frames is given: q = every distinct term of at most 2 operations over x, y(n-1..n-3), plus the problem's own value at a farther point n-4..n-8.
# Tables are ranked by bits per value only (shown terms). Each opened table gets the engine's own language and difference layers, complete up to 3 operations.
import sys, json, os, time, random
sys.path.insert(0,"/home/claude/neumann/stage3")
import ext_audit as X
UN=("inc","dec","dbl","half","sq"); BI=("add","sub","mul","div","mod","max","min"); ev=X.ev; B=10**15
def ap(o,a,b=None):
    r=[]
    for i in range(len(a)):
        v=ev((o,"p") if b is None else (o,"p","q"),{"p":a[i],"q":None if b is None else b[i]})
        if v is None or v>B: return None
        r.append(v)
    return tuple(r)
def terms(cols):
    """distinct value vectors of at most 2 operations: vector -> term"""
    L=[{}]; seen={}
    for n,c in cols:
        if c not in seen: seen[c]=n; L[0][c]=n
    for k in (1,2):
        new={}
        for c,t in L[k-1].items():
            for o in UN:
                v=ap(o,c)
                if v is not None and v not in seen: seen[v]=new[v]=(o,t)
        for i in range(k):
            for c,t in L[i].items():
                for d,u in L[k-1-i].items():
                    for o in BI:
                        v=ap(o,c,d)
                        if v is not None and v not in seen: seen[v]=new[v]=(o,t,u)
        L.append(new)
    return seen
def tables(off,y):
    """[(bits per value, name, q, inverse, start index, table)] , distinct tables, simplest first"""
    n=len(y); s=3; pts=range(s,n); cols=[("x",tuple(off+i for i in pts))]+[(f"r{k}",tuple(y[i-k] for i in pts)) for k in (1,2,3)]; T=terms(cols); Y=tuple(y[s:]); out={}
    def put(w,q,inv,st):
        if min(w)<0 or max(w)>B: return
        k=(st,tuple(w))
        if k not in out: out[k]=(sum(v.bit_length() for v in w)/len(w),q,inv,st)
    for c,q in T.items():
        put([a-b for a,b in zip(Y,c)],q,"y-q",s); put([b-a for a,b in zip(Y,c)],q,"q-y",s); put([a+b for a,b in zip(Y,c)],q,"y+q",s)
        if all(b and a%b==0 for a,b in zip(Y,c)): put([a//b for a,b in zip(Y,c)],q,"y/q",s)
    for k in range(4,9):
        if n-k<8: continue
        put([y[i]-y[i-k] for i in range(k,n)],k,"y-q",k); put([y[i]+y[i-k] for i in range(k,n)],k,"y+q",k); put([y[i-k]-y[i] for i in range(k,n)],k,"q-y",k)
    return [(b,q,inv,st,list(w)) for (st,w),(b,q,inv,_) in out.items()]
def unfold(off,y,q,inv,vals):
    y=list(y)
    for v in vals:
        i=len(y); z=y[i-q] if isinstance(q,int) else ev(q,{"x":off+i,"r1":y[i-1],"r2":y[i-2],"r3":y[i-3]}) if not isinstance(q,str) else {"x":off+i,"r1":y[i-1],"r2":y[i-2],"r3":y[i-3]}[q]
        if z is None: return None
        w={"y-q":z+v,"q-y":z-v,"y+q":v-z,"y/q":z*v}[inv]
        if w<0: return None
        y.append(w)
    return y[-len(vals):]
def smallest(o,w,M,nj,minpts=6):
    """smallest law of a table with its own difference layers: (size, layer, term, prediction)"""
    best=None; tabs=X.layers(o,w)
    for k in range(len(tabs)):
        if len(tabs[k])-3<minpts: continue
        T,tot,done,_=X.horizon(tabs[k],M if best is None else min(M,best[0]-k-1)) if best is None or best[0]-k-1>=0 else ([],0,1,0)
        for u in T:
            z=X.ops(u)+k
            if best is None or z<best[0]:
                e=X.predict(u,tabs[:k+1],o+len(w)-1+nj); best=(z,k,u,None if e is None else [e[n] for n in range(o+len(w),o+len(w)+nj)])
    return best
def problem(off,shown,judged,K=60,M=3,seed=0):
    T=tables(off,shown); b0=sum(v.bit_length() for v in shown[3:])/(len(shown)-3); srt=sorted(T,key=lambda z:(z[0],X.ops(z[1]) if isinstance(z[1],tuple) else 0)); rnd=T[:]; random.Random(seed).shuffle(rnd); R={"tables":len(T),"simpler":sum(1 for z in T if z[0]<b0),"bits":b0}
    base=smallest(off,list(shown),M,len(judged)); R["base"]=None if base is None else (base[0],base[3]==list(judged))
    for name,order in (("simple",srt),("random",rnd)):
        hits=[]
        for i,(b,q,inv,st,w) in enumerate(order[:K]):
            z=smallest(off+st,w,M,len(judged))
            if z is None: continue
            p=None if z[3] is None else unfold(off,shown,q,inv,z[3]); hits.append((i+1,p==list(judged),z[0],z[1],round(b,2),inv,q,z[2]))
        R[name]=hits
    return R
if __name__=="__main__":
    part,parts=int(sys.argv[1]),int(sys.argv[2]); O=f"signal_{part}.jsonl"; done={json.loads(l)[0] for l in open(O)} if os.path.exists(O) else set(); It=X.items("ABS")
    with open(O,"a") as h:
        for i,it in enumerate(It):
            if i%parts!=part or it[0] in done: continue
            t=time.time(); r=problem(it[1],it[2][:16],it[2][16:30],seed=i); h.write(json.dumps([it[0],r,round(time.time()-t,2)])+"\n"); h.flush()
