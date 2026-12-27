# reach of the unfolded law (own past values needed), length in the old language, two-step formation, and the work of each way
import sys, json, collections, statistics as st, math
sys.path.insert(0,"."); import a6,a7sig as S
X=a6.X
R=[json.loads(l) for p in (0,1) for l in open(f"all_{p}.jsonl")]; It={i[0]:i for i in X.items("ABS")}; F=json.load(open("factors.json")); flat=json.load(open("flat.json"))
def d(t): return max([0]+[int(x[1:]) for x in leaves(t) if x[0]=="r"])
def leaves(t): return [t] if isinstance(t,str) else [z for u in t[1:] for z in leaves(u)]
def tup(t): return t if isinstance(t,(str,int)) else tuple(tup(x) for x in t)
def reach(q,k,u):
    """own past values of y needed: refs of the inner law on layer k of y' reach d(u)+k values of y' back (k if none), each needs q there; q itself at n"""
    lq=q if isinstance(q,int) else d(q); back=(d(u)+k) if d(u) else k
    return max(lq, back+lq if back else 0, back)
print("problem class: least reach over all right tables (<=3 means the old language could have written it)")
for c in ("longer","lags"):
    op=[r for r in R if r[1]==c and any(len(t)>5 and t[5] for t in r[4])]; H=collections.Counter(); farq=0; new=[]
    for r in op:
        G=[t for t in r[4] if len(t)>5 and t[5]]; H[min(reach(tup(t[3]),t[7],tup(t[8])) for t in G)]+=1; farq+=all(isinstance(t[3],int) for t in G)
        z=min(G,key=lambda t:t[1]+t[6]+1); new.append(z[1]+z[6]+1)
    print(c,len(op),dict(sorted(H.items())),"only through a farther own value",farq,"| new length (q + inverse + inner law)",sorted(collections.Counter(new).items()))
def flatlen(a):
    """operations of the recurrence written out with add/sub/dbl/inc... : (terms-1) + cost of coefficients (binary) ; coefficients of the minimal recurrence"""
    import gzip
    global LW
    if "LW" not in globals(): LW=json.load(gzip.open("/home/claude/neumann/stage3/results/L3/extfail/laws.json.gz"))
    c=LW[a]["cfin"]
    if not c: return None
    cs=[abs(int(x)) for x in c[1] if x!="0"] if all("/" not in x for x in c[1]) else None
    return None if not cs else len(cs)-1+sum(v.bit_length()-1+bin(v).count("1")-1 for v in cs)
D=[]
for r in R:
    if r[1] in ("longer","lags") and any(len(t)>5 and t[5] for t in r[4]):
        n=min(t[1]+t[6]+1 for t in r[4] if len(t)>5 and t[5]); f=flatlen(r[0])
        if f is not None: D.append((f,n))
print("recurrence written out vs new length: median",st.median(a for a,b in D),st.median(b for a,b in D),"shorter by (median)",st.median(a-b for a,b in D),"n",len(D),"| quartiles of the saving",[sorted(a-b for a,b in D)[int(len(D)*q)] for q in (.25,.5,.75)])
