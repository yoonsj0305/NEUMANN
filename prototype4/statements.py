"""Two different random three quarters of the same table: does what is said of the phenomenon contradict itself?
prototype 3 and Operon give one law, so the law says something on every question. prototype 4 says only what its explanations agree on. python3 statements.py"""
import json,re,sys,numpy as np,data; from shared import *; from essence import traits,grid; from compare import hide,gp; from conditions import frame,settle; H=os.path.dirname(os.path.abspath(__file__)); Q=["goes","bend","end","start","reaches","rule"]
def opfun(t):
    t=re.sub(r"X(\d+)",lambda m:f"Z[:,{int(m.group(1))-1}]",t.replace("^","**")); env={k:getattr(np,k) for k in("sin","cos","exp","log","sqrt","tanh","abs","square","cbrt")}; env.update(pow=np.power); return lambda Z:eval(t,{**env,"Z":Z})*np.ones(len(Z))
def jitter(e,rng,n):
    yield e
    for i in range(n): yield " ".join(("?" if t[0]=="?" else "")+"%.5g"%(float(t.strip("?"))*math.exp((.5+.5*(i%2))*rng.normal())) if isn(t) else t for t in e.split())
import os; NEW=os.environ.get("NEW"); S_=data.NEW if NEW else data.T; O=f"{H}/run" if NEW else f"{H}/../prototype3/run"; R={}; T=list(S_) # NEW=1: the tables chosen after the program was fixed
for nm in T:
    d=S_[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; lo=np.median([X[c==g,0].min() for g in range(G)]); hi=np.median([X[c==g,0].max() for g in range(G)]); x=grid(lo,hi); gs=np.arange(G) if G<=24 else np.linspace(0,G-1,24).astype(int); xg=np.tile(x,len(gs))[:,None]; cg=np.repeat(gs,len(x))
    for s in(1,2):
        h=hide(y,c,G,s); a=~h; f=nm.replace(" ","-"); r=json.load(open(f"{O}/cmp_p3_{f}_60_{s}.json"))["random"]; sx,sy=frame(X[a],y[a]); best=None
        for e in jitter(r["e"],np.random.default_rng(0),24):
            g=settle(X[a]/sx,y[a]/sy,c[a],G,e,80)[0]; q=abs(np.log(nmse(value(X[h]/sx,c[h],G,g)*sy,y[h])/r["test"]))
            if best is None or q<best[0]: best=(q,g)
            if q<.02: break
        if best[0]<.1: R["p3",nm,s]=traits(value(xg/sx,cg,G,best[1]).reshape(len(gs),-1)*sy,x)
        r=json.load(open(f"{O}/cmp_operon_{f}_60_{s}.json"))["random"]
        try: z=opfun(r["text"])(np.c_[xg,cg]).reshape(len(gs),-1); R["operon",nm,s]=traits(z,x) if np.all(np.isfinite(z)) else {}
        except Exception: pass
        m=gp(X[a],y[a],c[a],G,xg,cg,s)[0]; R["gp",nm,s]=traits(np.asarray(m).reshape(len(gs),-1),x)
        r=json.load(open(f"{H}/run/cmp_p4_{f}_60_{s}.json"))["random"]; R["p4",nm,s]={q:v[0] for q,v in r["held"].items() if v[1]>=.9 and q in Q}; R["p4 all",nm,s]={q:v[0] for q,v in r["held"].items() if q in Q}; R["ways",nm,s]={"w":r["held"].get("conditions differ by",[None,0])}
neutral={"-","mixed"}
for M in("p4","p4 all","p3","gp","operon"):
    n=bad=said=0; W=[]
    for nm in T:
        a,b=R.get((M,nm,1)),R.get((M,nm,2))
        if a is None or b is None: continue
        for q in Q:
            u,v=a.get(q),b.get(q); said+=(u is not None and u not in neutral)+(v is not None and v not in neutral)
            if u in neutral or v in neutral or u is None or v is None: continue
            n+=1
            if u!=v: bad+=1; W.append((nm,q,u,v))
    print(f"{M:8s} statements made by both samples {n}, contradicting each other {bad} ({bad/max(n,1):.0%}); statements made in all {said}"); 
    if M=="p4": print("   ",W)
print("what differs between conditions, from both samples:"); 
for nm in T: a,b=R["ways",nm,1]["w"],R["ways",nm,2]["w"]; print(f"  {nm:22s} {a[0]} ({a[1]:.2f}) | {b[0]} ({b[1]:.2f})")
