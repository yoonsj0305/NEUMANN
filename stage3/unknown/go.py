"""One world = one hidden operation. Learn from n problems with q questions each, form an exact operation, and use it on problems never seen in learning.
arms: net | win: the unknown is estimated from all problems at once, then made exact | few: made exact from one to three problems at a time and checked on all | alone: one problem has only itself | told: the surroundings are given (control)"""
import sys,zlib; from cases import *
MSZ=L.machsz(); KS=lambda *k:(ints(k),len(k))
def world(m,other,n,q,easy,seed,heavy=False):
    """other: None = every problem holds the same operation; a list = every problem its own"""
    r=random.Random(seed); ne=round(easy*n); return [case(r,(other[i%len(other)] if other else m),(r.choice((1,2)) if i<ne else 4),q) for i in range(n)]
def exam(m,seed,n=24,q=16):
    """new problems, three known operations around the unknown, and long lists to answer afterwards"""
    r=random.Random(f"exam {seed}"); out=[]
    for _ in range(n):
        c=case(r,m,4,q); lg=[lst(r,10,40) for _ in range(20)]; c["long"]=lg; c["key"]=[run(c["p"],x,m) for x in lg]; out.append(c)
    return out
def use(b,E):
    """-> how many of the new problems are answered exactly on every long list, and how many are answered at all"""
    ok=said=0
    for c in E:
        out=(ct.c_int*60000)(); t=ct.create_string_buffer(400); k=L.use_(b,len(c["x"]),len(c["long"]),flat(c["x"],c["y"],c["long"]),out,t)
        if k<0: continue
        said+=1; u=0; good=True
        for z in c["key"]:
            l=out[u]; u+=1
            if l<0: good=False; continue
            good&=tuple(out[u:u+l])==z; u+=l
        ok+=good
    return ok,said
def same(b,m,seed=0):
    """is the formed operation the hidden one, up to at most two known operations around it? 24 lists to find how, 200 longer ones to check"""
    r=random.Random(f"same {seed}"); X=[lst(r,2,9) for _ in range(24)]; Z=[lst(r,3,40) for _ in range(200)]; out=(ct.c_int*60000)(); t=ct.create_string_buffer(400); k=L.use_(b,24,200,flat(X,[m(x) for x in X],Z),out,t)
    if not 0<=k<=2: return False
    u=0
    for x in Z:
        l=out[u]; u+=1; a=None if l<0 else tuple(out[u:u+l]); u+=max(l,0)
        if a!=m(x): return False
    return True
def settle(sec,ks,seed,n): b=ct.create_string_buffer(MSZ); ex=(ct.c_int*n)(); i=(ct.c_double*2)(); e=L.settle_(sec,*KS(*ks),seed,b,ex,i); settle.at=round(i[1],2); return e,b,list(ex)
def learn(cs,arm,sec,seed,split=.6):
    t=cpu(); n=load(cs); N=len(cs); usable=sum(z>0 for z in n); info=dict(usable=usable)
    if arm in("net","win"):
        w=int(arm=="win"); L.drop_(); info["fit"]=round(L.joint_(w,sec*.45,seed,0,0.,.7),1); e,b,ex=settle(sec*.2,(1,2,3,4),seed,N); info["first"]=e
        if e<.65*info["usable"]:                                                                   # not enough explained: the exact side tells the estimate what it could do and could not, and both go on
            [L.hint_(i,j) for i,j in enumerate(ex) if e>=3]; info["fit2"]=round(L.joint_(w,sec*.2,seed+1,1,.7,1.),1); e2,b2,ex2=settle(sec-(cpu()-t),(1,2,3,4),seed+1,N)
            if e2>e: e,b,ex=e2,b2,ex2
    elif arm=="few": L.flat_(); e,b,ex=settle(sec-(cpu()-t),(1,2,3),seed,N)
    elif arm=="told":
        tr=[truth(i,c) for i,c in enumerate(cs)]; info["undone"]=sum(j>=0 for j in tr); keep=[c for c,j in zip(cs,tr) if j>=0]; load(keep); [L.truth_(i,truth(i,c)) for i,c in enumerate(keep)]; L.flat_(); e,b,ex=settle(sec-(cpu()-t),(len(keep),),seed,len(keep)) if keep else (0,None,[])
    info.update(explained=e,at=settle.at,cpu=round(cpu()-t,1)); return b,info
def alone(cs,sec,seed,E,m):
    """each problem by itself; afterwards the best of what they formed is chosen with the key (a ceiling for this arm)"""
    t=cpu(); B=[]
    for i,c in enumerate(cs):
        if cpu()-t>sec: break
        if load([c])[0]<=0: continue
        L.flat_(); e,b,ex=settle(max(.2,sec/len(cs)-.05),(1,),seed+i,1)
        if e: B.append(b)
    c=cpu()-t; r=[(use(b,E)[0],same(b,m),b) for b in B[:16]]; r.sort(key=lambda z:-z[0]); return r,dict(formed=len(B),cpu=round(c,1))
def one_run(name,m,cond,arm,sec,seed,E,others):
    n,q,easy,shared=cond; cs=world(m,None if shared else others,n,q,easy,f"{name} {cond}")
    if arm=="alone": r,i=alone(cs,sec,seed,E,m); return dict(right=r[0][0] if r else 0,said=0,same=any(z[1] for z in r),**i)
    b,i=learn(cs,arm,sec,seed)
    if not i["explained"]: return dict(right=0,said=0,same=False,**i)
    o,s=use(b,E); return dict(right=o,said=s,same=same(b,m),machine=[int.from_bytes(b.raw[0:4],"little"),int.from_bytes(b.raw[4:8],"little"),int.from_bytes(b.raw[8:12],"little")],**i)
