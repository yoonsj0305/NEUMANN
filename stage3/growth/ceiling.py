"""How much could verified laws help with the NEXT, DIFFERENT law? An upper look from recorded laws and published equations. No engine, no learning run.
n earlier laws -> bits needed to write a later law that is not one of them (search work grows as 2^bits).
 R  nothing kept: every operation and leaf equally likely        F  only habits kept: how often each symbol follows which
 S  habits and principles: parts with open places that shorten the earlier laws, their own cost paid (greedy, as Stitch and form do)
 chance: the same three on laws drawn from the habits of the same corpus, same sizes, so with no shared principle by construction
Fixed before looking: a domain has a principle worth carrying if (F-S) minus its chance value has a 95% interval above 0 at the largest n; it GROWS if that difference is larger at the largest n than at n=20, interval above 0.
python3 ceiling.py > ceiling.txt"""
import sys,json,random,math,collections,itertools,re,ast,glob,os
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__)); S=H+"/.."; sys.path[:0]=[S+"/verify",S+"/recount",S+"/neural/form1",S+"/unify"]
SYM={"add","mul","max","min","eq"}
def canon(t):
    if isinstance(t,str): return t
    a=tuple(canon(z) for z in t[1:]); return (t[0],)+(tuple(sorted(a,key=repr)) if t[0] in SYM else a)
nop=lambda t:0 if isinstance(t,str) else 1+sum(map(nop,t[1:]))
def subs(t):
    yield t
    if not isinstance(t,str):
        for z in t[1:]: yield from subs(z)
HOLE="_"
def cuts(t,k):
    """parts of t starting at its top with at most k operations; open places are _"""
    if isinstance(t,str): return [(t,0)]
    o=[(HOLE,0)] if k>=0 else []
    if k<=0: return [(HOLE,0)]
    r=[]; ch=[[(HOLE,0)]+[c for c in cuts(z,k-1) if c[0]!=HOLE] for z in t[1:]]
    for c in itertools.product(*ch):
        n=1+sum(x[1] for x in c)
        if n<=k: r.append(((t[0],)+tuple(x[0] for x in c),n))
    return r
def match(f,t,h):
    if f==HOLE: h.append(t); return True
    if isinstance(f,str) or isinstance(t,str): return f==t
    if f[0]!=t[0] or len(f)!=len(t): return False
    return all(match(a,b,h) for a,b in zip(f[1:],t[1:]))
class Model:
    def __init__(s,voc): s.voc=voc; s.lib=[]; s.u=collections.Counter(); s.b=collections.Counter(); s.pb=collections.Counter(); s.fb=collections.Counter(); s.flat=True
    def p(s,sym,par):
        V=len(s.voc)
        if s.flat: return 1/V
        N=sum(s.u.values())+s.nf; q=(s.u[sym]+.5)/(N+.5*V+.5*len(s.lib)); return (s.b[par,sym]+2*q)/(s.pb[par]+2)
    nf=0
    def pf(s,i): N=sum(s.u.values())+s.nf; return (s.fb[i]+.5)/(N+.5*len(s.voc)+.5*len(s.lib))
    def cost(s,t,par="^",memo=None):
        memo={} if memo is None else memo
        if (t,par) in memo: return memo[t,par]
        if isinstance(t,str): r=(-math.log2(s.p(t,par)),None)
        else:
            r=(-math.log2(s.p(t[0],par))+sum(s.cost(z,t[0],memo)[0] for z in t[1:]),None)
            for i,f in enumerate(s.lib):
                h=[]
                if f[0]==t[0] and match(f,t,h):
                    c=-math.log2(s.pf(i))+sum(s.cost(z,"#",memo)[0] for z in h)
                    if c<r[0]: r=(c,(i,h))
        memo[t,par]=r; return r
    def count(s,laws):
        u,b,pb,fb=(collections.Counter() for _ in range(4)); nf=0
        for t in laws:
            m={}; q=[(t,"^")]
            while q:
                x,par=q.pop(); c=s.cost(x,par,m)[1]
                if c: fb[c[0]]+=1; nf+=1; q+=[(z,"#") for z in c[1]]; continue
                y=x if isinstance(x,str) else x[0]; u[y]+=1; b[par,y]+=1; pb[par]+=1
                if not isinstance(x,str): q+=[(z,x[0]) for z in x[1:]]
        s.u,s.b,s.pb,s.fb,s.nf,s.flat=u,b,pb,fb,nf,False
def fit(voc,laws,parts):
    m=Model(voc); m.count(laws); m.count(laws)
    if not parts: return m
    where=collections.defaultdict(set)
    for i,t in enumerate(laws):
        for x in set(subs(t)):
            if not isinstance(x,str):
                for f,n in cuts(x,3):
                    if n>=2 or (n==1 and any(z!=HOLE for z in f[1:])): where[f].add(i)
    cand=[f for f,w in where.items() if len(w)>1]; cand.sort(key=lambda f:-len(where[f])*nop(f)); cand=cand[:80]
    for _ in range(12):
        base=[m.cost(t)[0] for t in laws]; best=(0,None)
        for f in cand:
            if f in m.lib: continue
            own=sum(-math.log2(1/len(voc)) for x in subs(f)); m.lib.append(f); m.fb[len(m.lib)-1]=len(where[f]); m.nf+=len(where[f])
            g=sum(base[i]-m.cost(laws[i])[0] for i in where[f])-own; m.nf-=len(where[f]); del m.fb[len(m.lib)-1]; m.lib.pop()
            if g>best[0]: best=(g,f)
        if not best[1]: break
        f=best[1]; m.lib.append(f); m.fb[len(m.lib)-1]=len(where[f]); m.nf+=len(where[f]); m.count(laws); m.count(laws)
    return m
def draw(voc,ar,m,size,rnd):
    """a law of the same size from the habits of a corpus"""
    for _ in range(4000):
        left=[60]
        def go(par):
            left[0]-=1
            if left[0]<0: raise RecursionError
            y=rnd.choices(voc,[m.p(v,par) for v in voc])[0]; return y if not ar[y] else (y,)+tuple(go(y) for _ in range(ar[y]))
        try: t=canon(go("^"))
        except RecursionError: continue
        if nop(t)==size: return t
    return None
def one(job):
    name,units,n,seed,chance=job; r=random.Random(f"{name}{n}{seed}{chance}"); U=list(units); r.shuffle(U); ar={}
    for u in U:
        for t in u:
            for x in subs(t): ar[x if isinstance(x,str) else x[0]]=0 if isinstance(x,str) else len(x)-1
    voc=sorted(ar)
    if chance:
        full=Model(voc); al=[t for u in U for t in u]; full.count(al); full.count(al); U=[[z for z in(draw(voc,ar,full,nop(t),r) for t in u) if z] for u in U]
    past,rest=[],[]
    for u in U:
        if len(past)<n: past+=u[:n-len(past)]
        else: rest+=u
    P=set(past); new=[t for t in rest if t not in P and nop(t)>0]; old=len([t for t in rest if t in P]); r.shuffle(new); new=new[:60]
    if len(new)<10: return None
    R=Model(voc); F=fit(voc,past,False); G=fit(voc,past,True); c=lambda m:sum(m.cost(t)[0] for t in new)/len(new); used=sum(any(m for m in [G.cost(x)[1] for x in subs(t) if not isinstance(x,str)]) for t in new)/len(new)
    return name,n,chance,seed,c(R),c(F),c(G),len(G.lib),old/max(1,len(rest)),used,[repr(f) for f in G.lib[:3]]
def corpora():
    C={}
    # made worlds, true laws: laws of one group share concepts by construction (the positive control)
    T=json.load(open("/tmp/ns0/sealed_terms.json")); tr=lambda t:t if isinstance(t,str) else (t[0],)+tuple(tr(z) for z in t[1:]); g=collections.defaultdict(list)
    for i,t in T.items(): g[i.split("-")[0]].append(canon(tr(t)))
    for k in sorted(g): C["made/"+k]=[[t] for t in dict.fromkeys(g[k])]
    from common import absrec,parse,S as SS; import tarfile,gzip
    A=SS+"/results/L3/abs/"; tf=tarfile.open(A+"runs.tar.gz"); TR=json.load(gzip.open(A+"truth.json.gz")); q=[]
    for w in(f"E{i}" for i in range(1,6)):
        for x in json.load(tf.extractfile(f"runs/eval_{w}.json"))[0]["rows"]:
            if x["s"] and x["p"][0]==TR[w]["problems"][x["id"]]["judged"]:
                s=x["s"]; d=0
                while s.startswith("R[r1 + "): s=s[7:-1]; d+=1
                t=ast.literal_eval(s[2:-1]); t=t if isinstance(t,str) else t
                for _ in range(d): t=("step",t)
                q.append(canon(t))
    C["real sequences"]=[[t] for t in q]
    import laws as RL; q={}
    def ls(e):
        k=e[0]
        if k in "xu": return k
        if k=="c": return "#"
        if k=="o": return (e[1],)+tuple(ls(z) for z in e[2:4] if z)
        if k=="s": return ("scan",ls(e[2]))
        return ({"F":"first","L":"last"}[k],ls(e[2]))
    for f in sorted(glob.glob(SS+"/mid1/run1/*.jsonl")):
        for l in open(f):
            r=json.loads(l)
            if r["v"]==1 and r["arm"]!="X-" and not re.search(r"eq\(|gt\(",r["law"]): q.setdefault(r["id"],[canon(ls(e)) for e in RL.parts(RL.P(r["law"]).frame()) if e!=("x",)])
    C["lists"]=[[t for t in v if nop(t)] for v in q.values()]; C["lists"]=[u for u in C["lists"] if u]
    # chaotic systems: a line = a sum of products of the changing variable s and the others a, b, c; numbers are #
    import contextlib,io; sys.argv=["x","/tmp/dysts_src"]; ns={}
    with contextlib.redirect_stdout(io.StringIO()): exec(open(SS+"/families/recount.py").read().split('print("a line')[0],ns)
    def term(m):
        return "".join(x*e for x,e in zip("sabcdefg",m)) or "#"      # one product = one symbol, so that its shape is not counted as a principle
    def tree(l):
        t=None
        for m in l: t=term(m) if t is None else ("add",term(m),t)
        return canon(t)
    D=[]
    for nm,n,r in ns["S"]: D.append([tree(ns["line"](n,r,i)) for i in range(n)])
    C["dynamics"]=[[t for t in u if nop(t)] for u in D]
    return C
def ci(x,B=4000):
    r=random.Random(1); k=len(x); m=sorted(sum(x[r.randrange(k)] for _ in range(k))/k for _ in range(B)); return sum(x)/k,m[int(.025*B)],m[int(.975*B)]
if __name__=="__main__":
    C=corpora(); N=(10,20,40,80,160); K=24; J=[]
    M=[k for k in C if k[:5]=="made/"]; print({k:(len(v),sum(map(len,v))) for k,v in C.items() if k[:5]!="made/"},"made groups",len(M),"laws each",sorted({len(C[k]) for k in M})[:8],flush=True)
    for k,v in C.items():
        for n in N:
            if sum(map(len,v))<n+25: continue
            for s in range(K if k[:5]!="made/" else 5):
                for ch in(False,True): J.append((k,v,n,s,ch))
    with Pool(2) as p: Z=[z for z in p.imap_unordered(one,J,4) if z]
    json.dump(Z,open(H+"/ceiling.json","w")); A=collections.defaultdict(dict)
    for z in Z: A[("made "+z[0][5]) if z[0][:5]=="made/" else z[0],z[1],z[2]][z[0],z[3]]=z
    for k in("made W","made H","made U","real sequences","lists","dynamics"):
        print("==",k); D={}
        for n in N:
            a,b=A.get((k,n,False)),A.get((k,n,True))
            if not a or not b: continue
            w=sorted(set(a)&set(b)); av=lambda q,f:sum(f(q[i]) for i in w)/len(w); d=[(a[i][5]-a[i][6])-(b[i][5]-b[i][6]) for i in w]; D[n]=d; c=ci(d)
            print(f"   n={n:3d} bits a new law: nothing kept {av(a,lambda z:z[4]):5.1f} | habits save {av(a,lambda z:z[4]-z[5]):5.1f} | principles save further {av(a,lambda z:z[5]-z[6]):+5.2f} (by chance {av(b,lambda z:z[5]-z[6]):+5.2f}), beyond chance {c[0]:+.2f} [{c[1]:+.2f}, {c[2]:+.2f}] | parts kept {av(a,lambda z:z[7]):.1f} (chance {av(b,lambda z:z[7]):.1f}) | later laws that are old ones {100*av(a,lambda z:z[8]):.0f}%")
        if len(D)>1:
            t=max(D); e=[sum(D[t])/len(D[t])]; r=random.Random(2); B=[]; 
            for _ in range(4000): f=lambda x:sum(x[r.randrange(len(x))] for _ in x)/len(x); B.append(f(D[t])-f(D[20]))
            B.sort(); print(f"   growth from n=20 to n={t}: {e[0]-sum(D[20])/len(D[20]):+.2f} [{B[100]:+.2f}, {B[3899]:+.2f}]")
