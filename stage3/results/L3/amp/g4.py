# relation density of random natural sequences against experience size (already used sequences only)
import collections,random,statistics as st,sys,math
sys.path.insert(0,"."); import contextlib,io,os
P={}
for l in open("./nat/problems.txt").read().split("\n")[1:]:
    if l: q=l.split(); P[q[0]]=(q[1],int(q[2]),list(map(int,q[3:])))
op=set(open("./nat/open.txt").read().split()); os.chdir(".")
with contextlib.redirect_stdout(io.StringIO()): import g1
D={j:g1.left(P[j][2]) for j in op}; E=collections.defaultdict(set)
for p in (0,1):
    for l in open(f"./nat/edges_{p}.txt"):
        i,j,a,b=l.split()
        if D[j]>=45: E[j].add(i)
N=sorted(P); r=random.Random(3); print("natural",len(N),"open",len(op),"open with a parent",len(E))
def close(S):
    g={a for a in S if a not in op}; ch=collections.defaultdict(list)
    for j in E:
        if j in S:
            for i in E[j]:
                if i in S: ch[i].append(j)
    fr=set(g); k=0; gen=[]
    while fr:
        nx={j for i in fr for j in ch[i] if j not in g}; g|=nx; gen.append(len(nx)); fr=nx
    return gen,ch
print("   n | reached %, by generation | open children of an open problem (its parent not counted) | open problems in groups of two or more %")
for n in (344,688,1375,2750,5500):
    A=[];B=[];C=[];G=[0]*4
    for k in range(1 if n==5500 else 16):
        S=set(r.sample(N,n)); gen,ch=close(S); o=S&op; A.append(100*sum(gen)/len(o)); 
        for q in range(4): G[q]+=gen[q] if q<len(gen) else 0
        d=[len({j for j in ch[i] if j in o and i!=j}) for i in o]; e=sum(d); B.append(sum(x*(x-1) for x in d)/e if e else 0); C.append(100*sum(x>0 for x in d)/len(o))
    print("%5d | %.2f %s | %.2f | %.2f"%(n,st.mean(A),[round(x/(1 if n==5500 else 16),1) for x in G],st.mean(B),st.mean(C)))
