import json,collections,statistics as st,random,math
R=[json.loads(l) for p in (0,1) for l in open(f"all_{p}.jsonl")]; print(len(R))
F=json.load(open("factors.json"))
def rank(T,key):
    """1-based rank of the first right table and of the first table with any law"""
    o=sorted(range(len(T)),key=lambda i:key(T[i])); f=a=None
    for r,i in enumerate(o,1):
        if len(T[i])>5:
            if a is None: a=(r,T[i][5])
            if T[i][5]: f=r; break
    return f,a
K={"bits":lambda t:(t[0][0],t[1]),"DL (repeats free)":lambda t:(t[0][1],t[1]),"change bits":lambda t:(t[0][2],t[1]),"short q first":lambda t:(t[1],t[0][0]),"q ops + DL":lambda t:(t[1]*1.0+t[0][1]),"random":None}
C=collections.defaultdict(list)
for r in R: C[r[1]].append(r)
for c,A in C.items():
    op=[r for r in A if any(len(t)>5 and t[5] for t in r[4])]; print(c,len(A),"openable",len(op),"already short on the original",sum(1 for r in A if r[3] and r[3][1]),"median tables",st.median(len(r[4]) for r in A),"right tables per openable problem",st.median([sum(1 for t in r[4] if len(t)>5 and t[5]) for r in op]) if op else "-","wrong-law tables per problem",st.median(sum(1 for t in r[4] if len(t)>5 and not t[5]) for r in A))
print()
for c in ("longer","lags","information"):
    op=[r for r in C[c] if any(len(t)>5 and t[5] for t in r[4])]
    for n,k in K.items():
        rs=[];first=0
        for r in op:
            if k is None:
                g=sum(1 for t in r[4] if len(t)>5 and t[5]); rs.append((len(r[4])+1)/(g+1)); continue
            f,a=rank(r[4],k); rs.append(f); first+=a[1] is True
        print(c.ljust(12),n.ljust(18),"rank of first right table: median",round(st.median(rs),1),"| within 1/3/10/30/100:",[sum(1 for x in rs if x<=m) for m in (1,3,10,30,100)],"of",len(op),"| first law found is right",first if k else "-")
