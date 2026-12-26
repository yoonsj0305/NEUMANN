"""Forming rules by search, without learning. Its materials are a list of yes/no facts and a list of orders. The first 58 facts and 52 orders are given by people; `take` adds facts and orders found in rules that something else (the network) formed and that were confirmed. For every order (52 of them) and every rewriting the single-symbol lists allow, it works out who must stay, and finds the shortest list of yes/no facts that says so: first cross out every fact that a counterexample denies, then cover with as few as possible. The facts are those L is given, and "someone equal before/after me"."""
import itertools,functools; from rule import *
import space as Sp
PL_now=lambda:Sp.PL_
ORD=[("same",None,0),("reversed",None,1),("first last",None,2),("last first",None,3)]+[("by",p,t) for p in itertools.permutations(range(4)) for t in(0,1)]
def order(x,o):
    k,p,t=o; n=len(x); i=list(range(n))
    if k=="same": return i
    if k=="reversed": return i[::-1]
    if k=="first last": return i[1:]+i[:1]
    if k=="last first": return i[-1:]+i[:-1]
    return sorted(i,key=lambda a:(p.index(x[a]),-a if t else a))
@functools.lru_cache(None)
def facts(x):
    n=len(x); F=np.zeros((n,86),bool)
    for i,a in enumerate(x):
        b,c=x[:i],x[i+1:]; F[i,a]=1; F[i,4]=i%2==0; F[i,5]=(n-1-i)%2==0; F[i,6]=not b; F[i,7]=not c; F[i,8]=a in b; F[i,9]=a in c
        for s in range(4): F[i,10+a*4+s]=s in b; F[i,26+a*4+s]=s in c
        F[i,42+a]=not b; F[i,46+a]=not c; F[i,50+a]=i%2==0; F[i,54+a]=(n-1-i)%2==0; F[i,58]=1
    for t in(4,5,6,7,8,9): F[:,60+t]=~F[:,t]
    return F
COST=np.array([1]*4+[1]*6+[2]*48+[0]+[9]*28)[:86]; COST[64:70]=1; COST[58]=0; COST[70:]=99; COST[59:64]=99
def cover(F,want,no,COST=COST):
    """fewest facts, true for every `want`, for no `no`"""
    ok=(COST<50)&~F[no].any(0); left=np.array(want); out=[]
    if not F[left][:,ok].any(1).all(): return None
    while len(left): g=(F[left]&ok).sum(0)/(COST+.5); k=int(g.argmax()); out.append(k); left=left[~F[left,k]]
    return out
class Former:
    batch=1
    def __init__(s): s.f={}; s.o={}; s.madef=[]; s.madeo=[]; s.stat=dict(one=0,half=0)
    # ---- materials
    def facts(s,x):
        if x not in s.f:
            F=facts(tuple(x)); M=np.zeros((len(x),2*len(s.madef)),bool); c=(ct.c_int*256)()
            for m,(q,t) in enumerate(s.madef): L.rulestate(ct.byref(q.c()),bytes(x),len(x),c); b=(np.array(c[:len(x)],int)>>(4+t)&1).astype(bool); M[:,2*m]=b; M[:,2*m+1]=~b
            s.f[x]=np.concatenate([F,M],1)
        return s.f[x]
    def orders(s,x):
        if x not in s.o:
            z=[order(x,o) for o in ORD]; c=(ct.c_int*256)()
            for q in s.madeo: L.ruleorder(ct.byref(q.c()),bytes(x),len(x),c); z.append(list(c[:len(x)]))
            s.o[x]=z
        return s.o[x]
    def cost(s): return np.concatenate([COST,np.ones(2*len(s.madef))])
    def shelf(s):
        s.sm={}
        """all rules of one fact, written out on the places of this world"""
        s.X=[val(int(k)) for k in PL_now()]; F=np.concatenate([s.facts(x) for x in s.X if x]+[np.zeros((0,86+2*len(s.madef)),bool)]).astype(np.uint8); off=I32(np.cumsum([0]+[len(x) for x in s.X])); n=52+len(s.madeo); perm=np.concatenate([np.concatenate([np.array(s.orders(x)[o],np.uint8) for x in s.X]) for o in range(n)]); use=np.zeros(F.shape[1],np.uint8); use[:58]=1; use[86::2]=1; F=np.ascontiguousarray(F); s.nr=L.rulerows(P(F),P(off),F.shape[1],P(np.ascontiguousarray(perm)),n,P(use)); return s.nr
    def pure(s): return [q for o in range(1,52+len(s.madeo)) for q in [s.build(o,(0,1,2,3),[],0,1)] if q is not None]
    def small(s,i,mp=(0,1,2,3)):
        k=(int(i),tuple(mp))
        if k not in s.sm: s.sm[k]=s.small_(i,mp)
        return s.sm[k]
    def small_(s,i,mp=(0,1,2,3)): z=(ct.c_int*4)(); L.rulespec(int(i),z); o,f,pol,n=z; return s.build(o,mp,[f] if f>=0 else [],pol,n)
    # ---- one table
    def split(s,r,probe):
        """a confirmed rule as two small ones, one after the other (first, second), if the two together are not larger than the rule itself. Checked on longer lists"""
        z=r.size()
        if z<3: return None
        row=np.array([vid(v) if (v:=r(x)) is not None and len(v)<=10 else -1 for x in s.X],np.int32); o=np.empty(2*4000,np.int32); n=L.split(P(row),P(PL_now()),P(o),4000); c=functools.lru_cache(None)(lambda i:(q:=s.small(i)) and (q.size(),q)); C=[]
        for f,g in o[:2*n].reshape(-1,2).tolist():
            a,b=c(f),c(g)
            if a and b and (a[0]+b[0]<=z+1 and max(a[0],b[0])<z or f==g and a[0]<=z): C.append((a[0]+b[0]*(f!=g),f,g))
        for _,f,g in sorted(C)[:60]:
            a,b=c(f)[1],c(g)[1]
            if all((m:=a(x)) is not None and b(m)==r(x) for x in probe): return a,b
        return None
    def feasible(s,T):
        """the orders in which every value of the table can be written at all"""
        M=s.rewriting(T); M=[(M or {}).get(a,a) for a in range(4)]; two=lambda y:len(y)%2==0 and y[::2]==y[1::2]; out=[]
        for o in range(52+len(s.madeo)):
            for x,y in sorted(T,key=lambda z:-len(z[0])):
                it=iter([M[x[i]] for i in s.orders(x)[o]]); run=[c for c,g in itertools.groupby(y) for _ in range(1)]
                if not all(c in it for c in run): break
            else: out.append(o)
        return out
    def borrow(s,T,q):
        """say the table with the words of an unfinished rule: its relations and its order are tried as materials, the search composes them exactly"""
        z=Former(); z.stat=s.stat; z.madef=s.madef+[(q,t) for t in range(q.nb1+q.nb2)]; z.madeo=list(s.madeo); c=(ct.c_int*256)()
        if q.parts()["order"]=="by" and all(L.ruleorder(ct.byref(q.c()),bytes(x),len(x),c)>=0 for x,_ in T if x): z.madeo.append(q)
        return z.one(T)
    def rewriting(s,T):
        M={}
        for x,y in T:
            if len(set(x))==1 and y:
                if len(set(y))>1 or M.setdefault(x[0],y[0])!=y[0]: return None
        return M
    def quick(s,row,T):
        """a one-fact rule, whatever it writes instead"""
        M=s.rewriting(T)
        if M is None: return None
        if len(M)<4 or len(set(M.values()))<4: i=L.rulehit(P(row)); return s.small(i) if i>=0 else None
        if all(M[a]==a for a in M): i=L.rulehit(P(row)); return s.small(i) if i>=0 else None
        inv={b:a for a,b in M.items()}; r=np.array([-1 if k<0 else vid(tuple(inv[c] for c in val(int(k)))) for k in row],np.int32); i=L.rulehit(P(r)); return s.small(i,[M[a] for a in range(4)]) if i>=0 else None
    def one(s,T):
        s.stat["one"]+=1; M=s.rewriting(T)
        if M is None: return None
        D=Data(*zip(*T)); T=[(x,y) for x,y in T if x]; two=all(len(y)%2==0 and y[::2]==y[1::2] for _,y in T); n=2 if two else 1; Y=[y[::2] if two else y for _,y in T]
        if any(len(y)>len(x) for (x,_),y in zip(T,Y)): return None
        best=None; free=[a for a in range(4) if a not in M]; hard=sorted(range(len(T)),key=lambda k:-len(T[k][0])); F=None; cst=s.cost()
        for fill in itertools.product(range(4),repeat=len(free)) if len(free)<3 else [tuple(free)]:
            m=dict(M); m.update(zip(free,fill)); mp=[m[a] for a in range(4)]
            for o in range(52+len(s.madeo)):
                bad=False; ws=[None]*len(T)
                for k in hard:                                                                        # can it be written at all in this order?
                    x=T[k][0]; w=[mp[x[i]] for i in s.orders(x)[o]]; ws[k]=w; it=iter(w)
                    if not all(c in it for c in Y[k]): bad=True; break
                if bad: continue
                if F is None: F=np.concatenate([s.facts(x) for x,_ in T]); off=np.cumsum([0]+[len(x) for x,_ in T])
                for way in("sure","first","last"):                                                    # which copies stayed, when it cannot be seen: read only the sure lists, or the first ones, or the last ones
                    st=[];dr=[]
                    for k,(w,y) in enumerate(zip(ws,Y)):
                        if way=="sure" and len(set(w))<len(w): continue
                        ix=s.orders(T[k][0])[o]; z=set(); p=0; seq=range(len(w)) if way!="last" else range(len(w)-1,-1,-1); t=y if way!="last" else y[::-1]
                        for a in seq:
                            if p<len(t) and w[a]==t[p]: z.add(a); p+=1
                        for a,i in enumerate(ix): (st if a in z else dr).append(off[k]+i)
                    for pol in(0,1):
                        c=([] if not dr else cover(F,dr,st,cst)) if pol==0 else cover(F,st,dr,cst) if st else None
                        if c is None or len(c)>8: continue
                        r=s.build(o,mp,c,pol,n)
                        if r and D.all(r):
                            r=shrink(r,D)
                            if best is None or r.size()<best.size(): best=r
        return best
    # ---- facts and an order -> a rule
    def build(s,o,mp,c,pol,n):
        i,j=np.divmod(np.arange(256),16); xi,xj=i>>2,j>>2; need=[]                                    # relations asked for: ("any"|"eq"|symbol, side) or ("made", rule, bit)
        def want(key):
            if key not in need: need.append(key)
        def deps(q,rows): return [u for u in range(q.nb1) if (rows!=rows[...,[z&~(16<<u) for z in range(rows.shape[-1])]]).any()]
        def l2(q,t): z=q.rel2[t-q.nb1].reshape(256,256); return sorted(set(deps(q,z))|set(deps(q,z.T)))
        plan=[]
        for f in c:
            neg=False; g=f
            if f>=86: m,neg=divmod(f-86,2); q,t=s.madef[m]; key=("made",id(q),t,m); [want(("made",id(q),u,m)) for u in (l2(q,t) if t>=q.nb1 else [])]; want(key); plan.append((bool(neg),lambda B,x,key=key:B(key))); continue
            if f>=60: neg=True; g=f-60
            if g<4: plan.append((neg,lambda B,x,g=g:x==g))
            elif g in(4,5): plan.append((neg,lambda B,x,g=g:(ST>>(5-g)&1)==0))
            elif g in(6,7): want(("any",g-6)); plan.append((neg,lambda B,x,g=g:~B(("any",g-6))))
            elif g in(8,9): want(("eq",g-8)); plan.append((neg,lambda B,x,g=g:B(("eq",g-8))))
            elif g<42: a,b=divmod((g-10)%16,4); sd=(g-10)//16; want((b,sd)); plan.append((neg,lambda B,x,a=a,b=b,sd=sd:(x==a)&B((b,sd))))
            elif g<50: a,b=(g-42)%4,(g-42)//4; want(("any",b)); plan.append((neg,lambda B,x,a=a,b=b:(x==a)&~B(("any",b))))
            elif g<58: a,b=(g-50)%4,(g-50)//4; plan.append((neg,lambda B,x,a=a,b=b:(x==a)&((ST>>(1-b)&1)==0)))
            else: plan.append((neg,lambda B,x:np.ones(4096,bool)))
        k,p,t=ORD[o] if o<52 else ("made",s.madeo[o-52],None)
        if k=="first last": want(("any",0))
        if k=="last first": want(("any",1))
        if k=="made":
            od_=deps(p,p.cls[None,:]) if True else []
            od_=[u for u in od_ if True]; [want(("made",id(p),u,None)) for u in od_]
        lvl=lambda z:2 if z[0]=="made" and z[2]>=s.rule_of(z).nb1 else 1
        A=[z for z in need if lvl(z)==1]; B2=[z for z in need if lvl(z)==2]
        # the same relation of the same made rule may be asked for by a fact and by an order
        A=list({(z[:3] if z[0]=="made" else z):z for z in A}.values()); B2=list({z[:3]:z for z in B2}.values()); nb1,nb2=len(A),len(B2)
        if nb1+nb2>8 or (nb2 and (nb1>4 or nb2>4)): return None
        pos={(z[:3] if z[0]=="made" else z):q for q,z in enumerate(A+B2)}; bit=lambda key,S_=ST:(S_>>(4+pos[key[:3] if key[0]=="made" else key])&1)==1
        rel1=[];side=[];rel2=[]
        def old(q,S_):
            """the state as the made rule knew it"""
            z=S_&15
            for u in range(q.nb1+q.nb2):
                if ("made",id(q),u) in pos: z=z|((S_>>(4+pos["made",id(q),u])&1)<<(4+u))
            return z
        for z in A:
            if z[0]=="made": q=s.rule_of(z); rel1.append(q.rel1[z[2]]); side.append(q.side[z[2]])
            else: rel1.append(np.ones(256,bool) if z[0]=="any" else xi==xj if z[0]=="eq" else xj==z[0]); side.append(z[1])
        for z in B2: q=s.rule_of(z); I_,J_=np.divmod(PAIR,256); rel2.append(q.rel2[z[2]-q.nb1][(old(q,I_)&255)*256+(old(q,J_)&255)]); side.append(q.side[z[2]])
        x=ST>>2&3; hit=np.zeros(4096,bool)
        for neg,f in plan: v=f(bit,x); hit|=~v if neg else v
        cnt=np.where(hit==(pol==1),n,0); cls=ST&15; I,J=np.divmod(PAIR,256)
        if k=="same": od=np.ones(65536)
        elif k=="reversed": od=np.zeros(65536)
        elif k=="by": pr=np.array([p.index(a) for a in range(4)]); a,b=pr[I>>2&3],pr[J>>2&3]; od=(a<b)|((a==b)&(t==0))
        elif k=="first last": cls=(ST&15)|(~bit(("any",0)))*16; od=~(I>>4&1).astype(bool)
        elif k=="last first": cls=(ST&15)|(~bit(("any",1)))*16; od=~(J>>4&1).astype(bool)
        else: cls=p.cls[old(p,ST)]; od=p.ord
        return Rule(nb1,nb2,side,np.array(rel1).reshape(-1,256) if rel1 else 0,np.array(rel2) if rel2 else 0,cnt,cls,od,mp)
    def rule_of(s,z): return next(q for q in [a for a,_ in s.madef]+s.madeo if id(q)==z[1])
    # ---- the materials grow
    def take(s,r):
        """facts and an order of a confirmed rule that are not on the lists yet. Returns what was new"""
        X=[x for x in s.X if x]; F=np.concatenate([s.facts(x) for x in X]); p=r.parts(); c=(ct.c_int*256)(); out=[]; st=[]
        for x in X: L.rulestate(ct.byref(r.c()),bytes(x),len(x),c); st.append(np.array(c[:len(x)],int))
        st=np.concatenate(st)
        for t in p["relations"]:
            b=(st>>(4+t)&1).astype(bool)
            if b.all() or not b.any() or any((F[:,k]==b).all() or (F[:,k]==~b).all() for k in range(F.shape[1])): continue
            s.madef.append((r,t)); out.append(("relation",t,1 if t<r.nb1 else 2)); F=np.concatenate([F,b[:,None],~b[:,None]],1)
        if p["order"]=="by":
            z=[]; ok=True
            for x in X: ok&=L.ruleorder(ct.byref(r.c()),bytes(x),len(x),c)>=0; z.append(list(c[:len(x)]))
            if ok and not any(all(s.orders(x)[o]==y for x,y in zip(X,z)) for o in range(52+len(s.madeo))): s.madeo.append(r); out.append(("order",None,None))
        if out: s.f={}; s.o={}
        return out
