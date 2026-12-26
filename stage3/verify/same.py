"""After the count, not part of it: the same 750 external problems (ABS external) told by engines that open laws in different orders. Records of ABS and NS-0. python3 same.py > same.txt"""
import tempfile; from common import *
E=[f"E{i}" for i in range(1,6)]; A=S+"/results/L3/abs/"; FT=json.load(gzip.open(A+"fit.json.gz")); TR=json.load(gzip.open(A+"truth.json.gz")); P={(w,q["id"]):(q["fit"],q["offset"],TR[w]["problems"][q["id"]]["judged"]) for w in E for k in FT[w] if isinstance(FT[w][k],list) for q in FT[w][k] if q["id"] in TR[w]["problems"]}
X={"shortest first, small laws only (C-4)":{r["id"]:r for r in absrec(E,"RESET",0,"c",0)}}; tf=tarfile.open(S+"/results/L3/ns0_run/raw.tar.xz"); names=tf.getnames()
for a,n in(("U","short order, 0.5 s (NS-0 U)"),("F","frequency order, 0.5 s (NS-0 F)"),("N","network order, 0.5 s (NS-0 N)")):
    m=[z for z in names if z.endswith(f"ext{a}.txt")][0]; X[n]={}
    for l in tf.extractfile(m).read().decode().splitlines():
        z=l.split()
        if z[8]=="-" or (z[0],z[1]) not in P: continue
        f,o,j=P[z[0],z[1]]; r=seqrec(parse(z[8]),int(z[7]),f[:16],o,j,f=ev); X[n][z[0]+"/"+z[1]]=r
M=lambda r:r["E"]-r["C"]; B=[(-999,-10),(-10,0),(0,10),(10,20),(20,9999)]
print("problems",len(P)); 
for n,R in X.items(): R=R.values(); print(f"{n:40s} right {sum(r['right'] for r in R):3d} wrong {sum(not r['right'] for r in R):3d} | share right by margin",*[(lambda q:f"[{a},{b}) {100*sum(r['right'] for r in q)/max(1,len(q)):.0f}% of {len(q)}")([r for r in R if a<=M(r)<b]) for a,b in B],"| common rule -10: right",sum(r["right"] and M(r)>=-10 for r in R),"wrong",sum(not r["right"] and M(r)>=-10 for r in R))
c,f=X["shortest first, small laws only (C-4)"],X["frequency order, 0.5 s (NS-0 F)"]; b=[i for i in c if i in f and c[i]["right"] and f[i]["right"]]; print("right in both C-4 and F",len(b),"| the law costs the same",sum(abs(c[i]["C"]-f[i]["C"])<.1 for i in b),"| one passes the common rule and the other does not",sum((M(c[i])>=-10)!=(M(f[i])>=-10) for i in b))
d=[i for i in f if not f[i]["right"]]; print("F wrong",len(d),"| C-4 on them: silent",sum(i not in c for i in d),"right",sum(i in c and c[i]["right"] for i in d),"wrong",sum(i in c and not c[i]["right"] for i in d))
