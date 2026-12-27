"""PLAN 4. If the learner could choose where to observe: ceiling with the true outside given, and accidents at the same places. No principle is searched for."""
from meet import *
def full_table(f,inner,outer,hid,X,U,Z):
    """middle places in Z that some input reaches -> the single middle value that explains the answer there, if single"""
    where={}
    for x in X:
        try: u=G.run(inner,x,hid)
        except Exception: continue
        if u in Z and u not in where: where[u]=x
    t={}
    for u,x in where.items():
        y=f(x)
        if y is None: continue
        s=[]
        for v in U:
            try:
                if ev(outer,x,v,hid)==y: s.append(v)
            except Exception: pass
            if len(s)>1: break
        if len(s)==1: t[u]=s[0]
    return t
if __name__=="__main__":
    t0=time.process_time(); rnd=random.Random(77)
    for want in("LOOP-2 list","LOOP-2 int","G0 int"):
        one=[]; two=[]; uns=[]; acc=collections.Counter(); prin=[]
        for name,w,C,hid,seed,hs,posed,sb,so in worlds():
            if name!=want: continue
            L=want=="LOOP-2 list"; U=[u for u in G.DOM["universe"] if len(u)<=(6 if L else 0)] if L else G.DOM["universe"]; Z=set(U[:85]) if L else set(range(64)); X=U[:1365] if L else range(2048); F={i:(lambda p:(lambda x:G.safe(p,x,hid)))(C[i][2]) for i in posed}
            for h in hs:
                c=callers(C,posed,h)[:6]; t={i:full_table(F[i],*split(C[i][2],h),hid,X,U,Z) for i in c}; one+=[len(v) for v in t.values()]
                p=[len(set(t[i])&set(t[j])) for i,j in itertools.combinations(c,2)]; two+=p; prin.append(max(p) if p else 0); un=[i for i in c if i not in sb]; uns+=[len(set(t[i])&set(t[j])) for i,j in itertools.combinations(un,2)]
                assert all(t[i][u]==t[j][u] for i,j in itertools.combinations(c,2) for u in set(t[i])&set(t[j]))
            ops=list(G.UNARY); chain=lambda o,z:z if not o else (o[0],chain(o[1:],z)); ps=[i for i in posed if C[i][0]>1]; pairs=[p for p in itertools.combinations(ps,2) if not(M.calls(C[p[0]][2])&M.calls(C[p[1]][2]))]; rnd.shuffle(pairs)
            for i,j in pairs[:2]:
                T=[]
                for q in(i,j):
                    l=[]
                    for _ in range(30): o=[rnd.choice(ops) for _ in range(rnd.choice((1,2,3)))]; k=rnd.randint(0,len(o)); l.append(full_table(F[q],chain(o[k:],"x"),chain(o[:k],"Z"),hid,X if not L else X[:341],U if not L else U[:1365],Z))
                    T.append(l)
                for a in T[0]:
                    for b in T[1]:
                        cm=set(a)&set(b); acc["pairs"]+=1; g=all(a[u]==b[u] for u in cm)
                        for m in(4,8,12): acc["shared>=%d"%m]+=len(cm)>=m; acc["shared>=%d and all agree"%m]+=len(cm)>=m and g and len({a[u] for u in cm})>=3
        q=lambda v:"median %s, at least 8 in %.0f%% (n %d)"%(st.median(v),100*sum(x>=8 for x in v)/len(v),len(v)) if v else "-"
        print(want,"| places fixed by one problem:",q(one),"| shared by two:",q(two),"| shared, both unsolved:",q(uns),"| principles with a pair sharing >=8: %d of %d"%(sum(x>=8 for x in prin),len(prin)),"| accidents",dict(acc),flush=True)
    print("CPU",round(time.process_time()-t0),"s")
