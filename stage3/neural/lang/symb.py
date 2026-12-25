"""Forming the same kind of rule by search, without learning. For every order (52 of them) and every rewriting the single-symbol lists allow, it works out who must stay, and finds the shortest list of yes/no facts that says so: first cross out every fact that a counterexample denies, then cover with as few as possible. The facts are those L is given, and "someone equal before/after me"."""
import itertools; from rule import *
ORD=[("same",None,0),("reversed",None,1),("first last",None,2),("last first",None,3)]+[("by",p,t) for p in itertools.permutations(range(4)) for t in(0,1)]
def order(x,o):
    k,p,t=o; n=len(x); i=list(range(n))
    if k=="same": return i
    if k=="reversed": return i[::-1]
    if k=="first last": return i[1:]+i[:1]
    if k=="last first": return i[-1:]+i[:-1]
    return sorted(i,key=lambda a:(p.index(x[a]),-a if t else a))
def facts(x):
    n=len(x); F=np.zeros((n,86),bool)
    for i,a in enumerate(x):
        b,c=x[:i],x[i+1:]; F[i,a]=1; F[i,4]=i%2==0; F[i,5]=(n-1-i)%2==0; F[i,6]=not b; F[i,7]=not c; F[i,8]=a in b; F[i,9]=a in c
        for s in range(4): F[i,10+a*4+s]=s in b; F[i,26+a*4+s]=s in c
        F[i,42+a]=not b; F[i,46+a]=not c; F[i,50+a]=i%2==0; F[i,54+a]=(n-1-i)%2==0; F[i,58]=1
    for t in(4,5,6,7,8,9): F[:,60+t]=~F[:,t]
    return F
COST=np.array([1]*4+[1]*6+[2]*48+[0]+[9]*28)[:86]; COST[64:70]=1; COST[58]=0; COST[70:]=99; COST[59:64]=99
def cover(F,want,no):
    """fewest facts, true for every `want`, for no `no`"""
    ok=(COST<50)&~F[no].any(0); left=np.array(want); out=[]
    if not F[left][:,ok].any(1).all(): return None
    while len(left): g=(F[left]&ok).sum(0)/(COST+.5); k=int(g.argmax()); out.append(k); left=left[~F[left,k]]
    return out
class Former:
    def __init__(s,*a): s.f={}; s.batch=8
    def good(s,t): pass
    def facts(s,x):
        if x not in s.f: s.f[x]=facts(x)
        return s.f[x]
    def one(s,T):
        D=Data(*zip(*T)); M={}
        for x,y in T:
            if len(set(x))==1 and y:
                if len(set(y))>1 or M.setdefault(x[0],y[0])!=y[0]: return None,0.
        T=[(x,y) for x,y in T if x]; F=np.concatenate([s.facts(x) for x,_ in T]); off=np.cumsum([0]+[len(x) for x,_ in T]); best=None; free=[a for a in range(4) if a not in M]
        for fill in itertools.product(range(4),repeat=len(free)) if len(free)<3 else [tuple(free)]:
            m=dict(M); m.update(zip(free,fill)); mp=[m[a] for a in range(4)]
            two=all(len(y)%2==0 and y[::2]==y[1::2] for _,y in T); n=2 if two else 1; Y=[y[::2] if two else y for _,y in T]
            for o in ORD:
                W_=[order(x,o) for x,_ in T]; ws=[[mp[x[i]] for i in w] for w,(x,_) in zip(W_,T)]; bad=False
                for w,y in zip(ws,Y):                                                                 # can it be written at all in this order?
                    it=iter(w)
                    if not all(c in it for c in y): bad=True; break
                if bad: continue
                for way in("sure","first","last"):                                                    # which copies stayed, when it cannot be seen: read only the sure lists, or the first ones, or the last ones
                    st=[];dr=[]
                    for k,(w,y,ix) in enumerate(zip(ws,Y,W_)):
                        if way=="sure" and len(set(w))<len(w): continue
                        z=set(); p=0; seq=range(len(w)) if way!="last" else range(len(w)-1,-1,-1); t=y if way!="last" else y[::-1]
                        for a in seq:
                            if p<len(t) and w[a]==t[p]: z.add(a); p+=1
                        for a,i in enumerate(ix): (st if a in z else dr).append(off[k]+i)
                    for pol in(0,1):
                        c=([] if not dr else cover(F,dr,st)) if pol==0 else cover(F,st,dr) if st else None
                        if c is None or len(c)>8: continue
                        r=s.build(o,mp,c,pol,n)
                        if r and D.all(r):
                            r=shrink(r,D)
                            if best is None or r.size()<best.size(): best=r
        return best,1. if best else 0.
    def build(s,o,mp,c,pol,n):
        """facts -> tables. relations: a symbol or an equal one before/after"""
        i,j=np.divmod(np.arange(256),16); xi,xj=i>>2,j>>2; rel=[];side=[]; ix={}
        def bit(key):
            if key not in ix: ix[key]=len(rel); k,sd=key; side.append(sd); rel.append(np.ones(256,bool) if k=="any" else xi==xj if k=="eq" else xj==k)
            return ix[key]
        x=ST>>2&3; hit=np.zeros(4096,bool)
        for f in c:
            neg=f>=60; g=f-60 if neg else f
            if g<4: v=x==g
            elif g in(4,5): v=(ST>>(5-g)&1)==0
            elif g in(6,7): v=(ST>>(4+bit(("any",g-6)))&1)==0
            elif g in(8,9): v=(ST>>(4+bit(("eq",g-8)))&1)==1
            elif g<26: a,b=divmod(g-10,4); v=(x==a)&((ST>>(4+bit((b,0)))&1)==1)
            elif g<42: a,b=divmod(g-26,4); v=(x==a)&((ST>>(4+bit((b,1)))&1)==1)
            elif g<50: a,b=(g-42)%4,(g-42)//4; v=(x==a)&((ST>>(4+bit(("any",b)))&1)==0)
            elif g<58: a,b=(g-50)%4,(g-50)//4; v=(x==a)&((ST>>(1-b)&1)==0)
            else: v=np.ones(4096,bool)
            hit|=~v if neg else v
        cnt=np.where(hit==(pol==1),n,0); k,p,t=o; cls=ST&15; I,J=np.divmod(PAIR,256)
        if k=="same": od=np.ones(65536)
        elif k=="reversed": od=np.zeros(65536)
        elif k=="by": pr=np.array([p.index(a) for a in range(4)]); a,b=pr[I>>2&3],pr[J>>2&3]; od=(a<b)|((a==b)&(t==0))
        elif k=="first last": q=bit(("any",0)); cls=(ST&15)|((ST>>(4+q)&1)==0)*16; od=~(I>>4&1).astype(bool)
        else: q=bit(("any",1)); cls=(ST&15)|((ST>>(4+q)&1)==0)*16; od=~(J>>4&1).astype(bool)
        if len(rel)>8: return None
        return Rule(len(rel),0,side,np.array(rel).reshape(-1,256) if rel else 0,0,cnt,cls,od,mp)
    def __call__(s,tables): return [s.one(t) for t in tables]
