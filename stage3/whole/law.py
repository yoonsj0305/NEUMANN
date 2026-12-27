"""The common ground. A cause leaves a history: how long it waited, each time. Written in four signs a history is a list, and a list is what the old engine has a language for.
A law = a program of that language, taken as the state of the cause (what of the past matters), and for every state how long the next wait is. The program is chosen by bits among all short programs; nobody says which past matters.
Who gave what: people gave the four signs, the readings below and (arm `people`) 13 operations. Arm `own`: only operations that the engine formed by itself in list worlds."""
import sys,os,json,ctypes as ct,numpy as np,time
HW=os.path.dirname(os.path.abspath(__file__)); PR=HW+"/../neural/prune"; sys.path.append(PR)
LS=ct.CDLL(HW+"/score.so"); _p=lambda a:a.ctypes.data_as(ct.c_void_p)
class Tongue:
    """the old engine's language, asked for all its short programs on the contexts that the observations contain"""
    def __init__(s,ops="own",M=40000,cost=8,life="life/P-e_we6.json"):
        import engine as E,space as Sp,cell as Ce; s.E,s.Sp=E,Sp; s.L=Sp.L; s.M,s.cost=M,cost; s.ops=ops
        if ops=="people": E.give(Sp.UN)
        else:
            E.give([]); d=json.load(open(f"{PR}/{life}")); [E.made(Ce.undump(d["rules"][n])) for n in d["rules"] if n[0]=="R" and n not in d.get("dead",[])]
        s.key=None
    def look(s,longer):
        """longer: contexts of more than three signs worth a place (at most 43)"""
        k=tuple(longer)
        if k==s.key: return
        fill=[t for t in dict.fromkeys(tuple(np.random.default_rng(q).integers(0,4,4+q%2).tolist()) for q in range(400)) if t not in k]; pl=list(k)+fill[:43-len(k)]; s.Sp.places(pl); s.L.clearrules(); 
        import rule; rule.install(); s.L.clearlaws(); s.n=s.L.shelf(s.M,s.cost); s.rows=np.empty((s.n,128),np.int32); buf=np.empty(128,np.int32)
        for g in range(s.n): s.L.shelfrow(g,_p(buf)); s.rows[g]=buf
        s.costs=np.array([s.L.shelfcost(g) for g in range(s.n)]); s.ctx={tuple(s.Sp.val(i)):i for i in range(85)}; s.ctx.update({t:85+i for i,t in enumerate(pl)}); s.key=k
    def where(s,h):
        for n in range(min(len(h),5),-1,-1):
            c=tuple(h[len(h)-n:])
            if c in s.ctx: return s.ctx[c]
    def prog(s,g): return s.Sp.shelf_prog(int(g))
    def bits(s,N): N=np.ascontiguousarray(N,np.int32); o=np.empty(s.n,np.float32); k=np.empty(s.n,np.int32); LS.scoreall(_p(s.rows),s.n,128,_p(N),len(N),_p(o),_p(k)); return o,k
def common(H,n=43):
    from collections import Counter
    C=Counter(tuple(h[i-m:i]) for h in H for m in(4,5) for i in range(m,len(h)+1)); return [c for c,k in C.most_common(n) if k>=2]
sys.path.append(HW+"/../joint")
from principle import bits as dens,bits_none
def cuts(x,how):
    """where short ends and long begins: quarters, or the widest gaps"""
    if how=="quarters": return np.quantile(x,[.25,.5,.75])
    q=np.sort(x); q=q[int(.02*len(q)):max(int(.98*len(q)),2)]; d=np.diff(q); m=np.minimum(np.arange(1,len(q)),np.arange(len(q)-1,0,-1)); d=np.where(m>=max(3,.04*len(q)),d,0); k=np.sort(np.argsort(-d)[:3]); return (q[k]+q[k+1])/2
class Life:
    """what one cause did: moments and kinds; and what the others in the same scene did"""
    def __init__(s,t,kind,S,others=(),seg=None):
        i=np.flatnonzero(kind>=0); s.i=i; s.t=t[i]; s.k=kind[i].astype(int); s.S=S; s.w=np.log(np.maximum(np.diff(s.t),1e-3)) if len(i)>1 else np.zeros(0); s.ok=(s.k[1:]==(s.k[:-1]+1)%S) if len(i)>1 else np.zeros(0,bool)
        if seg is not None and len(i)>1: s.ok&=seg[i[1:]]==seg[i[:-1]]
        E=[(a,0 if b==0 else 1,j) for j,(a,b) in enumerate(zip(s.t,s.k))]; o=sorted(others,key=len,reverse=True)[:3-(S-1)]
        for n,q in enumerate(o): E+=[(a,S+n,-1) for a in q]
        E.sort(key=lambda z:(z[0],z[2]<0)); s.all=[z[1] for z in E]; s.pos={z[2]:n for n,z in enumerate(E) if z[2]>=0}
READ=("own","both","others")
def signs(L,read,cut,j,q):
    """the history as it stands when event j has just happened (its wait is not known yet), in four signs. cut: per kind"""
    if read=="others": n=L.pos[j]; return L.all[max(0,n-4):n+1]
    a=range(max(0,j-(5 if read=="both" and L.S==2 else 5*L.S)),j)
    if read=="both" and L.S==2: return [2*int(L.k[b])+int(L.w[b]>cut[L.k[b]][1]) for b in a]
    return [int(np.searchsorted(cut[q],L.w[b])) for b in a if L.k[b]==q][-5:]
class Law:
    """a program and its numbers. `mix`: rivals that are nearly as short are kept, and speak together"""
    def __init__(s,T,parts): s.T,s.parts=T,parts
    def say(s,L,j):
        """-> middle and spread of the log wait after event j"""
        m=[]; 
        for w,(g,read,cut,q,num,_) in s.parts: u=s.T.where(signs(L,read,cut,j,q)); v=int(s.T.rows[g,u]) if u is not None else None; a,b=num.get(v,num[None]); m.append((w,a,b))
        W=sum(z[0] for z in m); a=sum(z[0]*z[1] for z in m)/W; return a,np.sqrt(sum(z[0]*(z[2]**2+(z[1]-a)**2) for z in m)/W)
    def show(s): return [(round(w,2),str(s.T.prog(z[0])),z[1],z[5],{("else" if v is None else "".join(map(str,s.T.Sp.val(v)))):(round(float(np.exp(a)),3),round(float(b),3)) for v,(a,b) in list(z[4].items())[:7]}) for w,z in s.parts]
def numbers(v,y,floor=.015):
    a=np.median(y); b=max(1.48*np.median(np.abs(y-a)),floor); o={None:(a,b)}; c={u:np.median(y[v==u]) for u in np.unique(v) if (v==u).sum()>=3}; e=np.array([p-c[u] for p,u in zip(y,v) if u in c]); b=min(b,max(1.48*np.median(np.abs(e)),floor)) if len(e)>5 else b      # how wide a state is, all states asked together
    for u in np.unique(v):
        z=y[v==u]
        if len(z)>=3: m=np.median(z); sd=1.48*np.median(np.abs(z-m)); o[int(u)]=((len(z)*m+2*a)/(len(z)+2),max(np.sqrt((len(z)*sd**2+3*b**2)/(len(z)+3)),floor))
    return o
def told(v,y,num): m=np.array([num.get(int(u),num[None]) for u in v]); return dens(y,m[:,0],m[:,1])
def form(T,Ls,q,price=5.,only=None,top=25,hows=("quarters","gaps"),reads=READ,keep=3):
    """Ls: the lives in which one law is sought (one scene: a law; many scenes: a principle; the program is common, the numbers belong to each life). -> [(bits a wait in the later part, program, reading, cut)] shortest first"""
    J=[[j for j in range(5*L.S,len(L.w)) if L.ok[j] and L.k[j]==q] for L in Ls]; use=[n for n,j in enumerate(J) if len(j)>=12]
    if not use: return []
    C={}; pro=[]
    for how in hows:
        for read in reads:
            if read=="both" and Ls[use[0]].S==1 or read=="others" and (how!="quarters"): continue
            H=[];Y=[];cu=[]
            for n in use:
                L=Ls[n]; cut=[cuts(L.w[(L.k[:-1]==z)&L.ok],how) if ((L.k[:-1]==z)&L.ok).sum()>=8 else np.zeros(3) for z in range(L.S)]; cu.append(cut); H.append([signs(L,read,cut,j,q) for j in J[n]]); Y.append(L.w[J[n]])
            C[how,read]=(H,Y,cu)
    A=[tuple(h[-4:]) for H,_,_ in C.values() for z in H for h in z if len(h)>3]
    if T.key is None or np.mean([a in T.ctx for a in A] or [1])<.5: T.look(common([h for H,_,_ in C.values() for z in H for h in z]))
    for (how,read),(H,Y,cu) in C.items():
        N=np.zeros((len(use),128,4),int); U=[]
        for n in range(len(use)):
            u=np.array([T.where(h) for h in H[n]]); U.append(u); c=np.searchsorted(np.quantile(Y[n],[.25,.5,.75]),Y[n]); np.add.at(N[n],(u,c),1)
        b,k=T.bits(N); z=b-price*T.costs; pick=np.argsort(-z)[:top] if only is None else only
        seen=set()
        for g in pick:
            tot=0.;m=0; sig=tuple(T.rows[g][np.unique(np.concatenate(U))].tolist())
            if sig in seen: continue
            seen.add(sig)
            for n in range(len(use)): v=T.rows[g][U[n]]; y=Y[n]; h=int(.6*len(y)); num=numbers(v[:h],y[:h]); base=numbers(np.zeros(h),y[:h]); tot+=(told(v[h:],y[h:],num)-told(np.zeros(len(y)-h),y[h:],{None:base[None]})).sum(); m+=len(y)-h
            pro.append((tot-price*T.costs[g]*(len(y)-h>0)*.4,tot/max(m,1),int(g),read,how,cu))
    pro.sort(key=lambda z:-z[0]); return [(z,use) for z in pro]
def law(T,L,q,F,n=0,keep=3):
    """the numbers of life n put into the best programs of `form`; if none pays, the plain law (one state)"""
    P_=[]
    for (net,per,g,read,how,cu),use in F[:12]:
        if net<=0 or n not in use or len(P_)>=keep or P_ and F[0][0][0]-net>12: break
        cut=cu[use.index(n)]; J=[j for j in range(5*L.S,len(L.w)) if L.ok[j] and L.k[j]==q]; v=np.array([T.rows[g,T.where(signs(L,read,cut,j,q))] for j in J]); P_.append((net,(g,read,cut,q,numbers(v,L.w[J]),how)))
    if not P_: return None
    b=max(p[0] for p in P_); return Law(T,[(2.**max(p[0]-b,-30),p[1]) for p in P_])
