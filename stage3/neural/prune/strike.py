"""E: relations and orders formed from the evidence by striking out, without a list of facts, without a list of orders, without gradient.
Given: what an element can say of itself (its symbol, two parities, whether anyone / the same symbol stands before / after it) and the form `is there anyone on that side with whom ... holds`.
Formed: which pairs of kinds hold (a new relation), who is written first (a new order), and how these decide who stays, once or twice."""
import functools,itertools; from rule import *
K=ct.CDLL(os.path.dirname(os.path.abspath(__file__))+"/form.so"); K.orders.restype=ct.c_int
PROP=[0x0C,0x02,0x01,0x10,0x20,0x40,0x80]                                                         # symbol | even from the front | even from the back | someone before | someone after | the same before | the same after
def subsets(n,most): return [z for k in range(most+1) for z in itertools.combinations(range(n),k)]
ALL=PROP+[p<<8 for p in PROP]+[1<<16]; NAMES=["symbol","front","back","before","after","same before","same after"]; NAMES=["my "+n for n in NAMES]+["its "+n for n in NAMES]+["same symbol"]
PR=[1,2,2,1,1,1,1]*2+[1]                                                                            # places on even and odd are the less likely reason
MASK=[];SIDE_=[];COSTM=[]
for z in subsets(15,3):
    m=sum(ALL[k] for k in z)
    for sd in(0,1): MASK.append(m); SIDE_.append(sd); COSTM.append(1+sum(PR[k] for k in z))
    if z and max(z)<7: MASK.append(m); SIDE_.append(2); COSTM.append(sum(PR[k] for k in z))                       # about me alone
MASK,SIDE_,COSTM=I32(MASK),np.array(SIDE_,np.uint8),np.array(COSTM)
OM=sorted({sum(ALL[k] for k in z):sum(PR[k] for k in z) for z in subsets(14,3)}.items(),key=lambda a:a[1])+[(0x0C0C|a,3) for a in ALL[:14] if a not in(0x0C,0x0C00)]; OM.sort(key=lambda a:(a[1]>0,a[0]!=0x0C0C,a[1])); OMASK=I32([a for a,_ in OM]); OCOST=[b for _,b in OM]
REL1=np.zeros((4,256),np.uint8); i_,j_=np.divmod(np.arange(256),16); REL1[0]=REL1[1]=1; REL1[2]=REL1[3]=(i_>>2)==(j_>>2)
@functools.lru_cache(200000)
def kinds(x):
    n=len(x); return tuple(x[i]<<2|(i&1)<<1|((n-1-i)&1)|(i>0)<<4|(i<n-1)<<5|(x[i] in x[:i])<<6|(x[i] in x[i+1:])<<7 for i in range(n))
@functools.lru_cache(200000)
def around(x):
    """everyone each element sees: (key, element, side)"""
    q=kinds(x); n=len(x); return [(q[i]|q[j]<<8|(x[i]==x[j])<<16,i,int(j>i)) for i in range(n) for j in range(n) if i!=j]+[(q[i],i,2) for i in range(n)]
def parse(w,y,most,late=False,cap=2):
    """how many copies of each were written, when they are written in this order. -> up to `cap` readings, the one that takes early (late) first"""
    if late: return [z[::-1] for z in parse(w[::-1],y[::-1],most,False,cap)]
    n=len(w); m=len(y); out=[]; dead=set()
    def go(k,p,c):
        if len(out)>=cap: return True
        if p==m: out.append(c+(0,)*(n-k)); return True
        if k==n or (k,p) in dead or m-p>most*(n-k): return False
        hit=False
        if w[k]==y[p]:
            if most==2 and p+1<m and y[p+1]==y[p]: hit|=go(k+1,p+2,c+(2,))
            hit|=go(k+1,p+1,c+(1,))
        hit|=go(k+1,p,c+(0,))
        if not hit: dead.add((k,p))
        return hit
    go(0,0,()); return out
@functools.lru_cache(400000)
def pairs(x,y,M,most):
    """who is written before whom, when this value can be read in one way only"""
    w=[M[a] for a in x]
    if len(set(w))<len(w) and any(w.count(c)>1 for c in set(y)): return ()
    at={}; [at.setdefault(c,p) for p,c in enumerate(y)]; q=kinds(x); k=[i for i in range(len(x)) if w[i] in at]; return tuple((q[a]|q[b]<<8,int(at[w[a]]<at[w[b]])) for i,a in enumerate(k) for b in k[i+1:])
class Former:
    """candidates(T): rules that say the whole table, the smallest first"""
    def __init__(s,norders=12): s.no=norders; s.stat={}
    def cover(s,D,want,no,room):
        if not want.any(): return []
        key,el,sd,ne=D; F=np.empty((len(MASK),ne),np.uint8); K.strike(len(key),P(key),P(el),P(sd),ne,P(no),len(MASK),P(MASK),P(SIDE_),P(F)); F=F[:,want].astype(bool)
        if not F.any(0).all(): return None
        left=np.ones(F.shape[1],bool); out=[]; rel=0
        while left.any():
            g=F[:,left].sum(1)/(COSTM+.5)
            if rel>=room: g=np.where(SIDE_==2,g,0)
            k=int(g.argmax())
            if g[k]<=0: return None
            rel+=SIDE_[k]<2; out.append(k); left&=~F[k]
        return out
    def candidates(s,T,M,want=1):
        T=[(tuple(x),tuple(y)) for x,y in T]; D=Data(*zip(*T)); Z=[z for z in T if z[0]]; mp=tuple(M.get(a,a) for a in range(4)); most=1+any(len(y)>len(x) or any(y.count(c)>sum(mp[a]==c for a in x) for c in set(y)) for x,y in Z)
        pr=[q for x,y in Z for q in pairs(x,y,mp,most)]; pk=I32([a for a,_ in pr]); pf=np.array([b for _,b in pr],np.uint8); ok=np.empty(len(OMASK),np.uint8); K.orders(len(pr),P(pk),P(pf),len(OMASK),P(OMASK),P(ok)); out=[]; tried=set(); off=np.cumsum([0]+[len(x) for x,_ in Z])
        A=[around(x) for x,_ in Z]; key=I32([a for q in A for a,_,_ in q]); el=I32([off[k]+i for k,q in enumerate(A) for _,i,_ in q]); sd=np.array([c for q in A for _,_,c in q],np.uint8); D3=(key,el,sd,int(off[-1])); KX=[kinds(x) for x,_ in Z]; got=0
        two_=[(off[k]+i,off[k]+j,q[i],q[j]) for k,q in enumerate(KX) for i in range(len(q)) for j in range(i+1,len(q))]; I,J,QI,QJ=np.array(two_).T if two_ else np.zeros((4,0),int); N=int(off[-1]); lid=np.repeat(np.arange(len(Z)),np.diff(off)); full=np.arange(N)-off[lid]
        for m in np.nonzero(ok)[0]:
            for dflt in(1,0):
                od=np.empty(65536,np.uint8); K.ordtable(len(pr),P(pk),P(pf),int(OMASK[m]),dflt,P(od)); f=od.reshape(256,256)[QI,QJ]>0; b=np.bincount(np.where(f,J,I),minlength=N); h=b.tobytes()
                if h in tried: continue
                tried.add(h); so=np.argsort(lid*64+b,kind="stable")
                if (b[so]!=full).any(): continue                                                      # not an order at all
                so=(so-off[lid]).tolist(); seqs=[so[off[k]:off[k+1]] for k in range(len(Z))]
                E1=[]
                for (x,y),o in zip(Z,seqs):
                    r=parse(tuple(mp[x[i]] for i in o),y,most)
                    if not r: break
                    E1.append(r)
                if len(E1)<len(Z): continue
                got+=1
                for way in("sure","first","last"):
                    c=np.full(off[-1],-1)
                    for k,o in enumerate(seqs):
                        r=E1[k]
                        if way=="sure" and len(r)>1: continue
                        if way=="last" and len(r)>1: r=parse(tuple(mp[Z[k][0][i]] for i in o),Z[k][1],most,True)
                        for a,i in enumerate(o): c[off[k]+i]=r[0][a]
                    if way!="sure" and all(len(r)==1 for r in E1): break
                    for pol in(0,1):
                        no=(c>0) if pol==0 else (c==0); wt=(c==0) if pol==0 else (c>0); a=s.cover(D3,wt,no.astype(np.uint8),4)
                        if a is None: continue
                        ra=sum(SIDE_[k]<2 for k in a); two=[None]
                        if (c==2).any(): two=[(p2,z,((c==1) if p2 else (c==2)).astype(np.uint8)) for p2 in(0,1) for z in [s.cover(D3,(c==2) if p2 else (c==1),((c==1) if p2 else (c==2)).astype(np.uint8),4-ra)] if z is not None]
                        for t in two:
                            r=s.rule(D3,mp,od,a,pol,no.astype(np.uint8),t)
                            if D.all(r): r=shrink(r,D); out.append(r)
                if len(out)>=4*want: return sorted(out,key=lambda r:r.size())[:want]
            if got>=s.no: break
        return sorted(out,key=lambda r:r.size())[:want]
    def rule(s,D3,mp,od,a,pol,no,t):
        key,el,sd,_=D3; rel2=[]; side=[]
        def hits(L_,no):
            h=np.zeros(4096,bool)
            for k in L_:
                R=np.empty(65536,np.uint8); m,sk=int(MASK[k]),int(SIDE_[k]); K.table(len(key),P(key),P(el),P(sd),P(no),m,sk,P(R))
                if sk==2: h|=R.reshape(256,256)[ST&255,0].astype(bool)
                else: h|=(ST>>(8+len(rel2))&1).astype(bool); rel2.append(R); side.append(sk)
            return h
        h=hits(a,no); cnt=np.where(h==(pol==1),1,0)
        if t is not None: h2=hits(t[1],t[2]); cnt=np.where(cnt==1,np.where(h2==(t[0]==1),2,1),0)
        return Rule(4,len(rel2),[0,1,0,1]+side,REL1,np.array(rel2) if rel2 else 0,cnt,ST&255,od,mp)
