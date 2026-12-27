"""Counting and running stored definitions only (PLAN.txt). No solver, no learning."""
import sys,os,random,collections,ctypes as ct,subprocess; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+"/../neural/deep"]; os.chdir(H+"/../neural/deep")
from worlds import *; import worlds as WO; from scan import *
open("/tmp/ed.c","w").write("int ed(const int*a,int n,const int*b,int m){int d[400];for(int j=0;j<=m;j++)d[j]=j;for(int i=1;i<=n;i++){int p=d[0];d[0]=i;for(int j=1;j<=m;j++){int t=d[j],v=p+(a[i-1]!=b[j-1]);if(d[j]+1<v)v=d[j]+1;if(d[j-1]+1<v)v=d[j-1]+1;d[j]=v;p=t;}}return d[m];}"); subprocess.run("gcc -O3 -shared -fPIC /tmp/ed.c -o /tmp/ed.so",shell=True,check=True); E=ct.CDLL("/tmp/ed.so")
arr=lambda x:(ct.c_int*max(1,len(x)))(*x)
def like(a,b):
    if a is None: return 0.
    if a==b: return 1.
    if len(a)>150 or len(b)>150: return 0.
    return 1-E.ed(arr(a),len(a),arr(b),len(b))/max(len(a),len(b),1)
def flat_(p,hid): return "x" if p=="x" else put(flat_(hid[p[1]],hid),flat_(p[2],hid)) if p[0]=="I" else (p[0],)+tuple(flat_(c,hid) for c in p[1:])
def put(q,z): return z if q=="x" else (q[0],)+tuple(put(c,z) for c in q[1:])
def names(p,a): (p!="x" and (a.append(p[0]),[names(c,a) for c in p[1:]])); return a
def calls(p,a): (p!="x" and (a.add(p[1]) if p[0]=="I" else None,[calls(c,a) for c in p[1:] if not isinstance(c,int)])); return a
def worse(m,q,r):
    """the same machine with a share q of its cells kept, the others drawn again the way machines are drawn"""
    c=MachC.from_buffer_copy(bytes(m.c())); n=draw(r,c.kf,c.kb,c.each).c()
    for K,A,B in((c.kf,c.nf,n.nf),(c.kb,c.nb,n.nb)):
        for h in range(K):
            for a in range(4):
                if r.random()>q: A[h*4+a]=B[h*4+a]
    for f in range(c.kf):
        for b in range(c.kb):
            for a in range(4):
                k=(f*MJ+b)*4+a
                if r.random()>q: c.el[k]=n.el[k]; c.es[2*k]=n.es[2*k]; c.es[2*k+1]=n.es[2*k+1]
    return Scan(c)
ONE=["rev","sort","tail","init","evens","odds","rotl","rotr","dup","dedup","inc"]; Q=(0,.25,.5,.75,.9,1); r=random.Random("slope"); up=collections.defaultdict(list); ex=collections.defaultdict(list); top=collections.defaultdict(list); cnt=collections.defaultdict(list); f0=WO.F
def other(p): return "x" if p=="x" else (p[0] if p[0][0]=="M" else r.choice(ONE) if len(p)==2 else r.choice(["cat","il"]),)+tuple(other(c) for c in p[1:])
for w in["h3","h4","h5","h6","h7"]+[f"c{k}" for k in range(1,11)]:
    if w[0]=="c": WO.F=lambda z:f"../../circle/worlds/{z}.json"
    d,M,C,hid=build(w); WO.F=f0; P=[(c[0],c[2],flat_(c[2],hid)) for c in C if c[1]]; U={n:[m for m in names(f,[]) if m in M] for n,(_,_,f) in enumerate(P)}
    for m in M: b=[n for n in U if m in U[n]]; only=[n for n in b if set(U[n])=={m}]; cnt["problems that call one hidden operation"].append(len(b)); cnt["of them, nothing else unknown"].append(len(only)); cnt["of them, at most 3 known words around one call"].append(sum(len(U[n])==1 and len(names(P[n][2],[]))<=4 for n in only))
    for i,c in enumerate(C):
        if not c[1]: cnt["problems that call one unposed law"].append(sum(i in calls(p,set()) for _,p,_ in P))
    X=[tuple(r.randrange(4) for _ in range(r.randint(3,9))) for _ in range(24)]
    for n,(lv,_,f) in enumerate(P):
        if not U[n]: continue
        with On(M): Y=[G.safe(f,x,[]) for x in X]
        k=[i for i,y in enumerate(Y) if y is not None]; x_,y_=[X[i] for i in k],[Y[i] for i in k]; D=[other(f) for _ in range(60)]
        for q in Q:
            Z={a:worse(b,q,r) for a,b in M.items()}
            with On(Z): O=[G.safe(f,x,[]) for x in x_]; s=sum(map(like,O,y_))/len(y_); up[q].append(s); ex[q].append(sum(a==b for a,b in zip(O,y_))/len(y_)); s2=[sum(like(G.safe(g,x,[]),y) for x,y in zip(x_,y_))/len(y_) for g in D]
            top[q].append((s>max(s2),sum(z<s for z in s2)/60,len(U[n])))
m=lambda v:sum(v)/len(v); print("(a)",{k:(sorted(v)[len(v)//2],"max",max(v),"none",sum(z==0 for z in v),"of",len(v)) for k,v in cnt.items()})
print("(b) problems",len(up[0])); print("    share of cells right",Q); print("    answers wholly right",[round(m(ex[q]),3) for q in Q]); print("    letters right      ",[round(m(up[q]),3) for q in Q]); a,b,c=m(up[0]),m(up[.5]),m(up[1]); print("    climbed by q=.5",round((b-a)/(c-a),2),"wholly right",round((m(ex[.5])-m(ex[0]))/(m(ex[1])-m(ex[0])),2))
for t,S in(("all",lambda u:True),("one call",lambda u:u==1),("two calls",lambda u:u==2),("three or more",lambda u:u>2)): print("(c) true structure first of 61,",t,sum(S(z[2]) for z in top[0]),[round(m([z[0] for z in top[q] if S(z[2])]),2) for q in Q],"mean rank share",[round(m([z[1] for z in top[q] if S(z[2])]),2) for q in Q])
