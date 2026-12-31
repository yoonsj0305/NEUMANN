"""where in the queue stands each true term of unseen systems: by counted pieces, and by the net that sees the rest of the system?"""
from price import *; import itertools
P,b,L=pickle.load(open("net157.pkl","rb")); N=Net(P,b,L); T0=b.u.T
def universe(d,most=6000):
    U=[(T0.cost(p),p) for p in b.P if len(who(p))==1]; U.sort(key=lambda z:z[0]); B2=sorted([(T0.cost(p),p) for p in b.P if len(who(p))==2],key=lambda z:z[0])
    A=[(c,((p,(f"x{i}",)),)) for c,p in U for i in range(d)]+[(c,((p,(f"x{i}",f"x{j}")),)) for c,p in B2 for i,j in itertools.permutations(range(d),2)]
    A.sort(key=lambda z:z[0]); A2=A[:260]; O=[()]+[t for _,t in A]
    q=lambda T:{v for _,Q in T for v in Q}
    O+=[tuple(sorted(s+t,key=repr)) for (_,s),(_,t) in itertools.combinations(A2,2) if not q(s)&q(t)]
    if d>2: O+=[tuple(sorted(s+t+u,key=repr)) for (_,s),(_,t),(_,u) in itertools.combinations(A2[:40],3) if not q(s)&q(t) and not q(s)&q(u) and not q(t)&q(u)]
    O=list(dict.fromkeys(O)); c=np.array([-N.logbase(t,d) for t in O]); i=np.argsort(c)[:most]; return [O[k] for k in i],c[i]
V={d:universe(d) for d in range(1,5)}; print({d:len(v[0]) for d,v in V.items()})
R=[]; unk=0; n=0
for p,L_ in zip(others.load("dev"),laws("dev")):
    d=p["d"]; F=flat(L_); O,c=V[d]; ix={t:k for k,t in enumerate(O)}; 
    for k,(i,T,sg) in enumerate(F):
        n+=1
        if T not in ix: unk+=1; continue
        ctx=F[:k]+F[k+1:]; s0=c; lone=[]
        for cx in ([],ctx): v=np.logaddexp(N.sc([(i,t,1) for t in O],cx),N.sc([(i,t,-1) for t in O],cx)); lone.append(int((v-c>(v-c)[ix[T]]).sum()))
        R.append((d,ix[T],*lone))
R=np.array(R); print("terms",n,"outside the universe",unk)
for d in range(1,5):
    r=R[R[:,0]==d]; print(d,len(r),"median rank: counted, net alone, net with the rest:",np.median(r[:,1:],0),"within 30:",(r[:,1:]<30).mean(0).round(2),"within 100:",(r[:,1:]<100).mean(0).round(2),"within 1000:",(r[:,1:]<1000).mean(0).round(2))
from sayings import grown
print("--- outside"); 
for d in (2,): pass
G={p for c,p in grown(T0,3,most=80)}; new=0
for p,L_ in zip(others.load("dev"),laws("dev")):
    for i,T,sg in flat(L_):
        if T in {t for t in V[p["d"]][0]}: continue
        u=[q for q,_ in T if q not in T0.n and q not in PLAIN]; print(p["id"][-6:],["known" if q in T0.n else "GROWN" if q in G else repr(q).replace("(('x0', 1),)","x").replace("(('x1', 1),)","y").replace(" ","")[:110] for q,_ in T])
