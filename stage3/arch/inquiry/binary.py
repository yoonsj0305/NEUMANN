"""PLAN.md 4. Ceiling with outsides of <=3 operations, at most one of them binary; and how many such outsides there are."""
from ceiling import *
nb=lambda p:0 if p in("x","Z") else (len(p)==3)+sum(map(nb,p[1:]))
def count(u,b,mx):
    """number of outsides by size: a path from the root to the hole Z, then an inner program below it; exact by dynamic counting. F[n][k]: programs of x with n operations, k binary"""
    F=collections.defaultdict(int); F[0,0]=1
    for n in range(1,mx+1):
        for k in(0,1):
            F[n,k]+=u*F[n-1,k]
            if k==1: F[n,k]+=sum(b*F[i,0]*F[n-1-i,0] for i in range(n))
    P=collections.defaultdict(int); P[0,0]=1       # paths above the hole
    for n in range(1,mx+1):
        for k in(0,1):
            P[n,k]+=u*P[n-1,k]
            if k==1: P[n,k]+=sum(2*b*P[i,0]*F[n-1-i,0] for i in range(n))
    tot=collections.Counter()
    for (n,k),v in P.items():
        for (m,j),w in F.items():
            if n+m<=mx and k+j<=1: tot[k+j]+=v*w
    return tot
if __name__=="__main__":
    t0=time.process_time()
    for want in("LOOP-2 list","LOOP-2 int"):
        L=want=="LOOP-2 list"; ok=tot=0; res=collections.Counter(); N=0; per=collections.Counter(); prob=set(); room=0
        for name,w,C,hid,seed,hs,posed,sb,so in worlds():
            if name!=want: continue
            U=[u for u in G.DOM["universe"] if len(u)<=6] if L else G.DOM["universe"]; Z=set(U[:85]) if L else set(range(64)); X=U[:1365] if L else list(range(2048))
            for h in hs:
                c=callers(C,posed,h); sp={i:split(C[i][2],h) for i in c}; g=[i for i in c if "('I'" not in repr(sp[i]) and nb(sp[i][0])+nb(sp[i][1])<=1]; tot+=len(c); ok+=len(g); o=[i for i in c if i not in sb and i in so]
                if not o: continue
                N+=1; room+=len(o)
                for Q in(32,64,128,256):
                    t={i:full_table(lambda x,i=i:G.safe(C[i][2],x,hid),*sp[i],hid,X[:Q],U,Z) for i in g}
                    hit=any(len(set(t[i])&set(t[j]))>=8 for i,j in itertools.combinations(g,2) if i not in sb or j not in sb); res[Q]+=hit
                    if Q==128 and hit: per[w]+=1; prob|={(w,i) for i in o}
        n=count(len(G.UNARY),len(G.BINARY),3); print(want,"| outsides with <=1 binary operation:",ok,"of",tot,"callers | outsides to try: unary only",n[0],"one binary",n[1],"| needed principles reached, small places first",dict(res),"of",N,"| at 128 by world",dict(per),"| problems those principles would open",len(prob),"of",room)
    print("CPU",round(time.process_time()-t0))
