"""After recount.py, not in the frozen plan: why one count differs, where the saving sits, the used sequences, and the relations in the hand-written tables. No engine is run."""
import io,contextlib,sys,re,ast,glob,json,collections,statistics as st
sys.argv=["r","../mid1/run1"]
with contextlib.redirect_stdout(io.StringIO()): exec(open("recount.py").read().split('json.dump(dict(unsolved')[0])
r=lambda a,i:R[a][i]["right"]
lost=[i for i in S70 if not(r("G",i) if R["G"][i]["ans"] else Er(i))]; print("1. of the 70, not right with G first and then E = RES:",lost,"| who had solved them",{i:[a for a in E0 if E0[a][i]["verdict"]=="VERIFIED"] for i in lost},"| G on them",{i:R["G"][i]["v"] for i in lost},"| wrong answers of G there",len(wr("G",S70)))
b=sorted(g&ri("W80",S81)); d=sorted(b,key=lambda i:R["W80"][i]["cpu"]-R["G"][i]["cpu"],reverse=True); t=sum(R["W80"][i]["cpu"]-R["G"][i]["cpu"] for i in b); print("2. saving on the %d solved by both: %.0f CPU s, of which the five largest tasks give %.0f%%"%(len(b),t,100*sum(R["W80"][i]["cpu"]-R["G"][i]["cpu"] for i in d[:5])/t),"| G slower than W80 on",sum(R["G"][i]["cpu"]>R["W80"][i]["cpu"] for i in b),"tasks")
print("   laws in one answer, G right of the 81:",collections.Counter(R["G"][i]["laws"] for i in g),"| the ten that G has and W does not at 5 s:",{i:R["G"][i]["laws"] for i in g-ri("W",S81)})
print("   H at 80 s was run only on",sum(i in R["H80"] for i in S81),"tasks unsolved at 5 s: H in all",len(ri("H",S81)|ri("H80",S81)),"| G80",len(ri("G80",S81)))
print("   only the used columns forbidden: of",len(F),"answers with a formed column",len(F-nX),"solved again")
L=open("../mid1/seq.txt").read().split("\n"); eng=json.load(open("../mid1/seq_engine.json")); X={}
for k in range(0,len(L)-2,3):
    i=L[k].split()[0]; v=list(map(int,L[k+2].split())); n=v[0]; X[i]=(v[1:n+1],v[n+2:])
c=collections.Counter()
for f in glob.glob("../mid1/run1/seqG.*.txt"):
    for l in open(f):
        q=json.loads(l); x,y=X[q["id"]]; ok=bool(q["law"]) and q["v"] in(0,1) and run(P(q["law"]).frame(),x)==y; c[(eng[q["id"]]["right"],"right" if ok else "wrong" if q["v"] in(0,1) else "silent")]+=1; assert ok==(q["v"]==1)
print("3. used sequences, laws run again. engine right:",{k[1]:v for k,v in c.items() if k[0]},"| engine not right:",{k[1]:v for k,v in c.items() if not k[0]})
os.chdir("../results/L3/midq"); sys.path.insert(0,"."); import defs
def sk(n):
    if isinstance(n,ast.Constant): return "#"
    if isinstance(n,ast.Name): return n.id
    if isinstance(n,ast.BinOp): return f"({sk(n.left)}{type(n.op).__name__}{sk(n.right)})"
    if isinstance(n,ast.Call): return f"{sk(n.func)}({','.join(map(sk,n.args))})"
    return ast.unparse(n)
sz=lambda n:sum(isinstance(m,(ast.BinOp,ast.Call)) for m in ast.walk(n))
def rel(i): p=defs.ALL[i]; return {sk(m) for e in [e for _,e in p.cols]+[z for w,rp,k,v in p.pieces for z in(k,v)] for m in ast.walk(e) if isinstance(m,(ast.BinOp,ast.Call)) and sz(m)>=3}
def back(I):
    K=collections.defaultdict(set)
    for i in I:
        for k in rel(i): K[k].add(i)
    return K
for nm,I in(("the 81",S81),("the %d solved by nothing"%len(U),sorted(U))):
    K=back(I); m={k:v for k,v in K.items() if len(v)>1}; print("4. hand-written tables,",nm,": relations with 3 or more operations, constants open:",len(K),"different,",len(m),"in 2 or more tasks, in",len({i for v in m.values() for i in v}),"tasks |",[(len(v),k) for k,v in sorted(m.items(),key=lambda z:-len(z[1]))[:4]])
