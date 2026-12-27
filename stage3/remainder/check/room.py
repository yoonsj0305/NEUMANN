"""python3 room.py <E> <vampire> <dev.json> <out>   room for a question, development goals only (PLAN.md, 나 and 다)."""
import sys,json,random,subprocess,resource,time,os,collections,tempfile
E,V,dj,out=sys.argv[1:5]; d=json.load(open(dj)); G,L,anc=d["goals"],d["lemmas"],d["anc"]; r=random.Random("room"); Q=r.sample(sorted(G),48); CAP=1650; O=dict(sample=len(Q),rows=[]); spent=0
def t(x,v): return (x.upper() if v else x) if isinstance(x,str) else ("i(%s,%s)"%(t(x[1],v),t(x[2],v)) if x[0]=="i" else "n(%s)"%t(x[1],v))
def problem(q,extra=()):
    ax=[["i","v0",["i","v1","v0"]],["i",["i","v0",["i","v1","v2"]],["i",["i","v0","v1"],["i","v0","v2"]]],["i",["i",["n","v0"],["n","v1"]],["i","v1","v0"]]]
    return "cnf(mp,axiom,(~t(i(X,Y))|~t(X)|t(Y))).\n"+"".join(f"cnf(a{k},axiom,t({t(a,1)})).\n" for k,a in enumerate(ax+list(extra)))+f"cnf(g,negated_conjecture,~t({t(G[q],0)})).\n"
def run(who,text,sec):
    global spent
    f=tempfile.NamedTemporaryFile("w",suffix=".p",delete=False); f.write(text); f.close(); a=resource.getrusage(resource.RUSAGE_CHILDREN)
    cmd=[E,"--auto-schedule=1",f"--cpu-limit={sec}","--memory-limit=2500","-s",f.name] if who=="E" else [V,"--mode","casc","--cores","1","-t",f"{sec}s","-m","2500","-p","off",f.name]
    try: o=subprocess.run(cmd,capture_output=True,text=True,timeout=sec*3+10).stdout
    except subprocess.TimeoutExpired: o=""
    b=resource.getrusage(resource.RUSAGE_CHILDREN); c=b.ru_utime+b.ru_stime-a.ru_utime-a.ru_stime; spent+=c; os.unlink(f.name); return ("Unsatisfiable" in o or "Refutation found" in o),round(c,2)
def save(): O["cpu"]=round(spent,1); json.dump(O,open(out,"w"))
for q in Q:
    if spent>CAP: break
    O["rows"].append(dict(q=q,E=run("E",problem(q),10),V=run("V",problem(q),10))); save()
R=O["rows"]; print("sample",len(R),"| E",sum(x["E"][0] for x in R),"| Vampire",sum(x["V"][0] for x in R),"| neither",sum(not x["E"][0] and not x["V"][0] for x in R),"| cpu",round(spent),flush=True)
H=[x for x in R if not x["E"][0] and not x["V"][0]]; use=collections.Counter(a for x in anc.values() for a in x if a in L)
def special(a,b):
    s={}
    def m(p,q):
        if isinstance(p,str): return s.setdefault(p,q)==q
        return not isinstance(q,str) and p[0]==q[0] and all(m(c,e) for c,e in zip(p[1:],q[1:]))
    return m(a,b)
for x in H:
    if spent>CAP-20: x["skipped"]=True; continue
    q=x["q"]; mine=[a for a in anc[q] if a in L and use[a]>1 and not special(L[a],G[q])]; top=sorted(mine,key=lambda a:(-use[a],a))[:20]; other=[a for a in sorted(L) if a not in set(anc[q]) and not special(L[a],G[q])]; rnd=random.Random(q).sample(other,len(top)); x["given"]=len(top)
    best="E" if sum(y["E"][0] for y in R)>=sum(y["V"][0] for y in R) else "V"; x["who"]=best; x["human"]=run(best,problem(q,[L[a] for a in top]),10); x["random"]=run(best,problem(q,[L[a] for a in rnd]),10); save()
D=[x for x in H if "human" in x]; print("neither solved, tried again",len(D),"of",len(H),"| with 20 middle theorems of its own that other goals also use",sum(x["human"][0] for x in D),"| with as many random true ones",sum(x["random"][0] for x in D),"| cpu",round(spent)); save()
