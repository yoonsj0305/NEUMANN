"""problems: sequences with 30 terms, none negative, all below 1e15, drawn at random. targets.py <all.txt> <seed> <n> <used|fresh> <out>; fresh: never named in any file of this repository's results"""
import sys,random,hashlib,os,re,json,subprocess
S=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")); U=set()
if not os.path.exists("/tmp/col/used.json"):
    out=subprocess.run(["grep","-rhoE","A[0-9]{6}",S],capture_output=True,text=True).stdout; U={int(x[1:]) for x in set(out.split())}
    sys.path.insert(0,S); import l3pc_sepdata as Q; U|={int(str(x)[1:]) if str(x)[0]=="A" else int(x) for x in Q.used()}; json.dump(sorted(U),open("/tmp/col/used.json","w"))
def reserved(i): return hashlib.sha256(f"NEUMANN-RESERVE|{i}".encode()).digest()[0]&1
U=set(json.load(open("/tmp/col/used.json"))); E=[]
for l in open(sys.argv[1]):
    a=l.split(" ",4)
    if int(a[3])<30 or "dead" in a[2] or "-" in " ".join(a[4].split()[:30]): continue
    i=int(a[0])
    if sys.argv[4]!="used" and reserved(i): continue                      # half of the numbers stay untouched as problems, for later tests
    if (i in U)==(sys.argv[4]=="used"): E.append(i)
r=random.Random(sys.argv[2]); T=sorted(r.sample(E,int(sys.argv[3]))); open(sys.argv[5],"w").write("\n".join(map(str,T))+"\n"); print("used",len(U),"eligible",len(E),"drawn",len(T))
