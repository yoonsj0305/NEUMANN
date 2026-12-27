"""What does the evidence that a search already holds when it answers say about the answer? Recorded fields only, no rule is made of it. python3 free.py > free.txt
Fields of the NF-1 family of engines: seconds, operations of the law, goals opened, steps undone, layer of differences."""
import tarfile; from common import *
def auc(x,y): return sum((a<b)+.5*(a==b) for a in x for b in y)/(len(x)*len(y))      # chance that a right answer has the SMALLER value
def show(name,rows):
    r=[z for z in rows if z[0]]; w=[z for z in rows if not z[0]]; print(f"{name}: right {len(r)} wrong {len(w)} |",*[f"{n} {auc([z[k] for z in r],[z[k] for z in w]):.2f}" for k,n in enumerate(("operations","goals opened","seconds","steps undone","layer"),1)],"| for comparison, computed separately: margin %.2f"%(1-auc([z[6] for z in r],[z[6] for z in w])))
f=lambda z:(int(z[4]),int(z[5]),float(z[3]),int(z[6]),int(z[7]))
C={r["id"]:r for r in col1()}; R=[]
for l in open("/home/claude/col1_run/s.out"):
    z=l.split()
    if z[8]!="-": r=C[z[1]]; R.append((r["right"],*f(z),r["E"]-r["C"]))
show("random OEIS (COL-1)",R)
A=S+"/results/L3/abs/"; FT=json.load(gzip.open(A+"fit.json.gz")); TR=json.load(gzip.open(A+"truth.json.gz")); P={(w,q["id"]):(q["fit"],q["offset"],TR[w]["problems"][q["id"]]["judged"]) for w in(f"E{i}" for i in range(1,6)) for k in FT[w] if isinstance(FT[w][k],list) for q in FT[w][k] if q["id"] in TR[w]["problems"]}
tf=tarfile.open(S+"/results/L3/ns0_run/raw.tar.xz")
for a,n in(("F","frequency order"),("N","network order")):
    R=[]
    for l in tf.extractfile([m for m in tf.getnames() if m.endswith(f"ext{a}.txt")][0]).read().decode().splitlines():
        z=l.split()
        if z[8]!="-" and (z[0],z[1]) in P: q=P[z[0],z[1]]; r=seqrec(parse(z[8]),int(z[7]),q[0][:16],q[1],q[2],f=ev); R.append((r["right"],*f(z),r["E"]-r["C"]))
    show(f"ABS external 750, {n} (NS-0)",R)
