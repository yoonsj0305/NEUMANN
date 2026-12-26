import contextlib,io,collections,random,json,sys,statistics as st
with contextlib.redirect_stdout(io.StringIO()): import g2
P,E,op,seed,W,close=g2.P,g2.E,g2.op,g2.seed,g2.W,g2.close
sys.path.insert(0,"../repform"); import os; os.chdir("../repform"); import lineage_mod as LM; G=LM.dep("1"); os.chdir(".")
g=close(seed,W["LINK"]); print("recorded deep answers (>=3): least generation in the relation graph",[(a,G[a],g.get(a)) for a in G if G[a]>=3])
for a in [x for x in G if G[x]>=4][:4]: print(a,[(i,l,b,("solved" if i in seed else "open")) for i,l,b in E.get(a,[])][:8])
r=random.Random(5); N=sorted(W["NAT"]); print("random natural sequences: experience size, open problems reached, open neighbours per problem")
for n in (188,375,750,1500):
    A=[];B=[]
    for k in range(1 if n==1500 else 20):
        S=set(r.sample(N,n)); q=close(seed,S); o=len(S&op); A.append(sum(v>0 for v in q.values())/o*100); c=sum(1 for j in S&op for i in {i for i,_,_ in E.get(j,[])} if i in S); B.append(c/n)
    print("  ",n,"%.2f%% reached"%st.mean(A),"children per problem %.3f"%st.mean(B))
