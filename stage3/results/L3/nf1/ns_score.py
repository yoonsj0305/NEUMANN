"""Independent scoring: reads the printed terms, computes values 17-30 with the frozen language semantics (abs_enum.ev) and compares them with
the sealed truth. usage: ns_score.py <truth problems .txt> <arm>=<run file> ...   (arm names are used by verdict())"""
import sys,os,re,random,collections
sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../..")))
from abs_enum import ev
GRID=[.001,.002,.005,.01,.02,.05,.1,.2,.5]
def parse(s):
    tok=re.findall(r"[a-z0-9#]+|[(),]",s); i=0
    def t():
        nonlocal i
        f=tok[i]; i+=1
        if i<len(tok) and tok[i]=="(":
            a=[]
            while tok[i]!=")": i+=1; a.append(t())
            i+=1; return (f,*a)
        return f
    return t()
def right(term,layer,off,v):
    h=[list(v[:16])]
    for k in range(layer): h.append([0]*(k+1)+[h[k][i]-h[k][i-1] for i in range(k+1,16)])
    for i in range(16,30):
        w=ev(term,{"x":off+i,"r1":h[layer][i-1],"r2":h[layer][i-2],"r3":h[layer][i-3]})
        if w is None: return False
        h[layer].append(w)
        for k in range(layer-1,-1,-1): h[k].append(h[k][i-1]+h[k+1][i])
        if h[0][i]!=v[i]: return False
    return True
def truth(fn):
    P={}
    for l in open(fn).read().split("\n")[1:]:
        if l: a=l.split(); P[a[1]]={"g":a[0],"off":int(a[2]),"k":int(a[3]),"hard":int(a[4])>=5,"v":list(map(int,a[6:]))}
    return P
def load(fn,P):
    R={}
    for l in open(fn):
        g,i,_,t,size,goals,steps,layer,term=l.split(); t=float(t); p=P[i]
        R[i]=(0 if term=="-" else 1 if right(parse(term),int(layer),p["off"],p["v"]) else -1,t,int(size),int(goals),int(steps),term)
    assert set(R)==set(P),(fn,len(R),len(P)); return R
def solved(R,ids,b): return sum(R[i][0]==1 and R[i][1]<=b for i in ids)
def cost(R,ids,b): return sum(min(R[i][1],b) for i in ids)
def cstar(R,ids,q):
    for b in GRID:
        if solved(R,ids,b)>=q: return cost(R,ids,b),b
    return None,None
def diff(A,B,P,ids,b,bb=None,n=10000):
    """difference of solved rates in %p at budget b (and bb for B), 95% interval over resampled groups"""
    bb=bb or b; D=collections.defaultdict(lambda:[0,0])
    for i in ids: d=D[P[i]["g"]]; d[0]+=(A[i][0]==1 and A[i][1]<=b)-(B[i][0]==1 and B[i][1]<=bb); d[1]+=1
    G=list(D.values()); r=random.Random(0); s=[]
    for _ in range(n): q=[r.choice(G) for _ in G]; s.append(100*sum(x[0] for x in q)/sum(x[1] for x in q))
    s.sort(); return 100*sum(x[0] for x in G)/sum(x[1] for x in G),s[int(.025*n)],s[int(.975*n)]
if __name__=="__main__":
    P=truth(sys.argv[1]); A={a.split("=")[0]:load(a.split("=")[1],P) for a in sys.argv[2:]}; H=[i for i in P if P[i]["hard"]]
    for nm,ids in (("all",list(P)),("hard",H)):
        print(f"== {nm} n={len(ids)}: % solved within the budget (ms) | wrong | CPU s at 500 ms")
        for a,R in A.items(): print(a.ljust(8)," ".join(f"{1e3*b:g}:{100*solved(R,ids,b)/len(ids):.1f}" for b in GRID),"|",sum(R[i][0]<0 for i in ids),f"| {cost(R,ids,.5):.1f}")
