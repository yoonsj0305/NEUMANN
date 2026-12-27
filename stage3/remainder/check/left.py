"""python3 left.py <E> <dev.json> <room.json> <out>   what unfinished runs still hold (PLAN.md, 바). Development goals only."""
import sys,json,random,subprocess,resource,re,collections,tempfile,os
E,dj,rj,out=sys.argv[1:5]; s=open(os.path.dirname(os.path.abspath(__file__))+"/room.py").read().split("def run(")[0].replace("sys.argv[1:5]","'','',dj,''"); exec(s); E,dj,rj,out=sys.argv[1:5]; LIM=1800-json.load(open(rj))["cpu"]; P=random.Random("left").sample(sorted(G),100); LEFT=re.compile(r"^cnf\([^,]*, [a-z_]*, \(~t\(([^|~]*)\)\)\)\.")
def tree(z):
    p=0
    def f():
        nonlocal p
        if z[p] in "in" and z[p+1]=="(":
            k=z[p]; p+=2; a=f()
            if k=="n": p+=1; return ("n",a)
            p+=1; b=f(); p+=1; return ("i",a,b)
        m=re.match(r"\w+",z[p:]).group(); p+=len(m); return m
    return f()
def canon(t):
    m={}; f=lambda t:m.setdefault(t,f"v{len(m)}") if isinstance(t,str) else (t[0],)+tuple(f(c) for c in t[1:]); return f(t)
def vs(t,o): (o.add(t) if isinstance(t,str) else [vs(c,o) for c in t[1:]]); return o
def true(t):
    V=sorted(vs(t,set())); n=len(V); M=(1<<(1<<n))-1; col={}
    for k,v in enumerate(V):
        w=1<<k; o=((1<<w)-1)<<w; L=2*w
        while L<(1<<n): o|=o<<L; L*=2
        col[v]=o
    f=lambda t:col[t] if isinstance(t,str) else (M&~f(t[1]) if t[0]=="n" else (M&~f(t[1]))|f(t[2])); return f(t)==M
rows=[]; tup=lambda t:t if isinstance(t,str) else (t[0],)+tuple(tup(c) for c in t[1:])
for q in P:
    a=resource.getrusage(resource.RUSAGE_CHILDREN)
    if a.ru_utime+a.ru_stime>LIM-8: break
    f=tempfile.NamedTemporaryFile("w",suffix=".p",delete=False); f.write(problem(q)); f.close(); o=subprocess.run([E,"--auto","--soft-cpu-limit=2","--cpu-limit=8","--memory-limit=2500","-s","--print-saturated=eigEIG",f.name],capture_output=True,text=True).stdout; os.unlink(f.name)
    if "Refutation found" in o or "Unsatisfiable" in o: rows.append(dict(q=q,solved=True)); continue
    one=set(); multi=0; pos=0
    for l in o.split("\n"):
        if not l.startswith("cnf"): continue
        m=LEFT.match(l)
        if m and not re.search(r"X\d",m.group(1)): one.add(canon(tree(m.group(1))))
        elif "~t(" in l and not re.search(r"[(|]t\(",l): multi+=1
        elif "~t(" not in l: pos+=1
    one.discard(tup(G[q])); T={t for t in one if len(vs(t,set()))<=14 and true(t)}; rows.append(dict(q=q,solved=False,one=len(one),true=sorted(map(repr,T)),multi=multi,pos=pos))
a=resource.getrusage(resource.RUSAGE_CHILDREN); cpu=a.ru_utime+a.ru_stime; json.dump(dict(cpu=round(cpu,1),rows=rows),open(out,"w")); U=[r for r in rows if not r["solved"]]; C=collections.Counter(t for r in U for t in r["true"]); own={repr(tup(t)) for t in G.values()}
print("goals",len(rows),"| solved in 2 s",len(rows)-len(U),"| cpu",round(cpu)); md=lambda v:sorted(v)[len(v)//2] if v else 0
print("closed remainders with one part per unsolved goal, median",md([r["one"] for r in U]),"total",sum(r["one"] for r in U),"| true",sum(len(r["true"]) for r in U),"| goals with a true one",sum(bool(r["true"]) for r in U)); print("remainders with several parts, median",md([r["multi"] for r in U]),"| verified theorems in hand, median",md([r["pos"] for r in U]))
sh={t for t,k in C.items() if k>1}; print("goals that share a true remainder with another unsolved goal",sum(bool(set(r["true"])&sh) for r in U),"of",len(U),"| different shared remainders",len(sh),"| most shared",[C[t] for t in sorted(sh,key=lambda t:-C[t])[:8]],"| remainders that are themselves a development goal",sum(t in own for t in C))
