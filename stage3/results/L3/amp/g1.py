import collections,math,json,sys,random,statistics as st
P={}
for l in open("problems.txt").read().split("\n")[1:]:
    if l: q=l.split(); P[q[0]]=(q[1],int(q[2]),list(map(int,q[3:])))
op=set(open("open.txt").read().split()); E=collections.defaultdict(list)
for p in (0,1):
    for l in open(f"edges_{p}.txt"): i,j,a,b=l.split(); E[j].append((i,int(a),int(b)))
def dl(w): n=len(w); c=collections.Counter(w); return (sum(max(1,v.bit_length()) for v in c)+n*math.log2(len(c))) if len(c)>1 else 1
def left(v):
    """bits that stay after the best of a few simple predictions"""
    d=[[b-a for a,b in zip(v,v[1:])]]; d.append([b-a for a,b in zip(d[0],d[0][1:])]); d.append([b-a for a,b in zip(d[1],d[1][1:])])
    return min([dl(v[8:])]+[dl([abs(x) for x in q[-22:]]) for q in d])
D={j:left(P[j][2]) for j in op}
print("open",len(op),"with a parent",len(E)); q=[D[j] for j in E]; print("left-over bits of those: quartiles",[round(sorted(q)[int(len(q)*k)]) for k in (.1,.25,.5,.75,.9)])
for th in (0,45,60,80,120):
    J=[j for j in E if D[j]>=th]; T=[j for j in op if D[j]>=th]; print("bits >=",th,"open",len(T),"with a parent",len(J),"parents per child median",st.median(len(E[j]) for j in J) if J else 0)
src=collections.Counter(i for j in E for i,_,_ in E[j]); print("sources used most",src.most_common(8)); print("children by number of parents",sorted(collections.Counter(min(20,len(v)) for v in E.values()).items()))
r=random.Random(1)
for j in r.sample([j for j in E if D[j]>=60],12): print(j,round(D[j]),len(E[j]),E[j][:3],P[j][2][:8])
