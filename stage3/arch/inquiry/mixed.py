"""PLAN.md 5"""
from binary import *
if __name__=="__main__":
    for nm,u,b in(("list",13,2),("int",9,4)): n=count(u,b,3); print(nm,"outsides to try: unary only",n[0],"one binary",n[1],"together",n[0]+n[1])
    rnd=random.Random(3)
    for want in("LOOP-2 list","LOOP-2 int"):
        L=want=="LOOP-2 list"; D=[]
        for name,w,C,hid,seed,hs,posed,sb,so in worlds():
            if name!=want: continue
            U=[u for u in G.DOM["universe"] if len(u)<=6] if L else G.DOM["universe"]; Z=set(U[:85]) if L else set(range(64)); X=U[:1365] if L else list(range(2048)); E=[]
            for h in hs:
                c=callers(C,posed,h); sp={i:split(C[i][2],h) for i in c}; g=[i for i in c if "('I'" not in repr(sp[i]) and nb(sp[i][0])+nb(sp[i][1])<=1]; o=[i for i in c if i not in sb and i in so]
                if o: t={i:full_table(lambda x,i=i:G.safe(C[i][2],x,hid),*sp[i],hid,X[:128],U,Z) for i in g}; E.append((o,[(i,j) for i,j in itertools.combinations(g,2) if (i not in sb or j not in sb) and len(set(t[i])&set(t[j]))>=8]))
            D.append((posed,E))
        for k in(0,4):
            r=[]
            for _ in range(200):
                a=[0,0,0]
                for posed,E in D:
                    off=set(rnd.sample(posed,k))
                    for o,P in E:
                        if any(i not in off and j not in off for i,j in P): a[0]+=1; a[1]+=len(o); a[2]+=len(set(o)&off)
                r.append(a)
            print(want,"| problems that cannot be asked, per world:",k,"| needed principles reached %.1f, problems they open %.1f, of these not askable %.1f"%tuple(sum(z)/200 for z in zip(*r)),"(five worlds together)")
