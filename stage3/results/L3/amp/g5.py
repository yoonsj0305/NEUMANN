# who limits the chain: the world (relations) or the engine (use)? recorded chains against the corrected relation graph
import collections,json,sys,os,re,random,statistics as st
sys.path.insert(0,"."); sys.path.insert(0,"../repform"); import contextlib,io
P={}
for l in open("./main/problems.txt").read().split("\n")[1:]:
    if l: q=l.split(); P[q[0]]=(q[1],int(q[2]),list(map(int,q[3:])))
op=set(open("./main/open.txt").read().split()); import g1
E=collections.defaultdict(dict)
for p in (0,1):
    for l in open(f"./main/edges_{p}.txt"):
        i,j,a,b=l.split(); 
        if g1.left(P[j][2])>=45: E[j][i]=min(int(b),E[j].get(i,99))
many=[j for j in E if len(E[j])>100]; 
for j in many: del E[j]
print("open",len(op),"with a parent",len(E),"dropped as self-explained",len(many))
os.chdir("../repform"); import lineage_mod as LM; mid=json.load(open("mid.json")); cab={a:r for a,r in json.load(open("cmp_ABS.json"))}; os.chdir(".")
tab={a for a in op if (a in mid and mid[a]["formed"][1]) or (a in cab and any(x[1] for x in cab[a]["signal"]))}
B="/home/claude/neumann/stage3/results/L3/"; f=json.load(open(B+"sep/sep_fit.json")); order={a:(s,k) for s in f for k,a in enumerate(o["id"] for o in f[s])}
def closure(N,seeds,earlier):
    g={a:0 for a in N if a in seeds}; ch=collections.defaultdict(list)
    for j in E:
        if j in N:
            for i in E[j]:
                if i in N and (not earlier or order[i][1]<order[j][1]): ch[i].append(j)
    fr=set(g); k=0
    while fr:
        k+=1; nx={j for i in fr for j in ch[i] if j not in g}
        for j in nx: g[j]=k
        fr=nx
    return g,ch
seed=set(P)-op; G20=LM.dep("1"); tot=collections.Counter()
for kind in ("LINK","NAT"):
    A=collections.Counter(); ex=[0,0]; T=[0,0,0,0]
    for s in [s for s in f if s.startswith(kind)]:
        N={o["id"] for o in f[s]}; g,ch=closure(N,seed,True); A["open"]+=len(N&op); A["reachable, in order"]+=sum(v>0 for v in g.values()); A["of these gen>=2"]+=sum(v>1 for v in g.values())
        A["recorded dependent"]+=sum(a in G20 for a in N); A["recorded and in the graph"]+=sum(1 for a in N if a in G20 and g.get(a,0)>0)
        g2,ch2=closure(N,seed,False); A["reachable, any order"]+=sum(v>0 for v in g2.values()); d=[len({j for j in ch2[i] if j in op}) for i in N&op]; ex[0]+=sum(x*(x-1) for x in d); ex[1]+=sum(d)
        g3,_=closure(N,seed|tab,False); T[0]+=len(tab&N); T[1]+=sum(a in g2 for a in tab&N); T[2]+=sum(1 for a in g3 if a not in g2 and a not in tab)
    print(kind,dict(A),"excess children of an open problem %.2f"%(ex[0]/ex[1] if ex[1] else 0),"| new-table answers",T[0],"already reachable",T[1],"problems opened only through them",T[2])
g,ch=closure(set(P),seed,False); g3,_=closure(set(P),seed|tab,False); print("all together: reachable",sum(v>0 for v in g.values()),collections.Counter(g.values()),"| new tables",len(tab),"already reachable",sum(a in g for a in tab),"opened only through them",sum(1 for a in g3 if a not in g and a not in tab))
left=[a for a in op if a not in g]; par={a:a for a in left}
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for j in left:
    for i in E.get(j,{}):
        if i in par: par[find(i)]=find(j)
c=collections.Counter(collections.Counter(find(a) for a in left).values()); print("open and not reachable",len(left),"in groups of two or more with no solved member",sum(k*v for k,v in c.items() if k>1),"groups",sum(v for k,v in c.items() if k>1),"| new tables that solve a member of such a group",sum(1 for a in tab if a in par and sum(find(b)==find(a) for b in left)>1))
