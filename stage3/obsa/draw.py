"""2,000 real sequences never used here, 38 terms, none negative; the first 800 of the random order also go to the 4-second arm. draw.py <all.txt> <seed> <col1 ids> <out folder>"""
import sys,random,hashlib,json
A,seed,c1,out=sys.argv[1:5]; U=set(json.load(open("/tmp/col/used.json")))|set(map(int,open(c1).read().split())); E=[]
for l in open(A):
    a=l.split(" ",4); i=int(a[0])
    if int(a[3])<38 or i in U or "dead" in a[2] or "-" in " ".join(a[4].split()[:38]) or hashlib.sha256(f"NEUMANN-RESERVE|{i}".encode()).digest()[0]&1: continue
    E.append(i)
T=random.Random(seed).sample(sorted(E),2000); open(out+"/ids","w").write("\n".join(map(str,T))+"\n"); open(out+"/ids4","w").write("\n".join(map(str,T[:800]))+"\n"); print("eligible",len(E),"drawn",len(T))
