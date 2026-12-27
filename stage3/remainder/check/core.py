"""python3 core.py <E> <dev.json> <left.json> <seconds left>   (PLAN.md, 사)"""
import sys,json,os,collections,resource,subprocess,tempfile,time; a4=sys.argv[1:5]; s=open(os.path.dirname(os.path.abspath(__file__))+"/left.py").read(); s=s.split("def tree(z)")[1].split("rows=[]")[0]; import re; exec("def tree(z)"+s)
r0=open(os.path.dirname(os.path.abspath(__file__))+"/room.py").read(); exec(r0[r0.index("def t(x,v)"):r0.index("def run(")]); E,dj,lj,LEFT_S=a4; d=json.load(open(dj)); tup=lambda t:t if isinstance(t,str) else (t[0],)+tuple(tup(c) for c in t[1:]); G={q:tup(t) for q,t in d["goals"].items()}
size=lambda t:1 if isinstance(t,str) else 1+sum(size(c) for c in t[1:])
def places(t,p=()): return [(p,t)]+([] if isinstance(t,str) else [z for k,c in enumerate(t[1:],1) for z in places(c,p+(k,))])
def put(t,p,v): return v if not p else t[:p[0]]+(put(t[p[0]],p[1:],v),)+t[p[0]+1:]
def swap(t,a,v): return v if t==a else t if isinstance(t,str) else (t[0],)+tuple(swap(c,a,v) for c in t[1:])
def core(t):
    n=0
    while True:
        for c in ([t[2]] if t[0]=="i" else [])+[swap(t,a,f"w{n}") for a in sorted({a for _,a in places(t)[1:] if not isinstance(a,str)},key=lambda a:(-size(a),repr(a)))]+[put(t,p,f"w{n}") for p,a in sorted(places(t)[1:],key=lambda z:-size(z[1])) if not (isinstance(a,str) and sum(b==a for _,b in places(t))==1)]:
            if not isinstance(c,str) and len(vs(c,set()))<=12 and true(c): t=c; n+=1; break
        else: return canon(t)
t0=time.process_time(); C={q:core(t) for q,t in G.items() if len(vs(t,set()))<=12}; q3=lambda v:[sorted(v)[int(p*(len(v)-1))] for p in(.25,.5,.75)]
print("goals",len(C),"| size",q3([size(G[q]) for q in C]),"-> after taking away what is not needed",q3([size(c) for c in C.values()])); N=collections.Counter(C.values()); print("different cores",len(N),"| goals whose core another goal also has",sum(k for k in N.values() if k>1),"| largest groups",[(k,size(c)) for c,k in N.most_common(8)])
L=json.load(open(lj))["rows"]; U=[r["q"] for r in L if not r["solved"] and r["q"] in C]; NU=collections.Counter(C[q] for q in U); print("unsolved goals",len(U),"| share a core with another unsolved goal",sum(k for k in NU.values() if k>1),"| size",q3([size(G[q]) for q in U]),"->",q3([size(C[q]) for q in U]),"| counting cpu",round(time.process_time()-t0,1),flush=True)
ok=0; asked=0
for c,k in sorted(NU.items(),key=lambda z:repr(z[0])):
    a=resource.getrusage(resource.RUSAGE_CHILDREN)
    if a.ru_utime+a.ru_stime+time.process_time()>float(LEFT_S)-3: print("stopped by the cap"); break
    x=problem.__code__; ax=[["i","v0",["i","v1","v0"]],["i",["i","v0",["i","v1","v2"]],["i",["i","v0","v1"],["i","v0","v2"]]],["i",["i",["n","v0"],["n","v1"]],["i","v1","v0"]]]
    f=tempfile.NamedTemporaryFile("w",suffix=".p",delete=False); f.write("cnf(mp,axiom,(~t(i(X,Y))|~t(X)|t(Y))).\n"+"".join(f"cnf(a{j},axiom,t({t(z,1)})).\n" for j,z in enumerate(ax))+f"cnf(g,negated_conjecture,~t({t(c,0)})).\n"); f.close()
    o=subprocess.run([E,"--auto","--soft-cpu-limit=2","--cpu-limit=3","--memory-limit=2500","-s",f.name],capture_output=True,text=True).stdout; os.unlink(f.name); asked+=k; ok+=k*("Refutation found" in o or "Unsatisfiable" in o)
a=resource.getrusage(resource.RUSAGE_CHILDREN); print("unsolved goals tried through their core",asked,"| opened",ok,"| cpu in all",round(a.ru_utime+a.ru_stime+time.process_time()))
