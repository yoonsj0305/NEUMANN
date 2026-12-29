"""Rules for calling a statement certain, tried on the stored looks.   [NEW=1] python3 witness.py
   one look: nine tenths of the explanations of one search say it.  two looks: two separate searches of the same rows say it.  with a witness: a smooth curve through the same rows (Gaussian process, no formula at all) does not deny it"""
import json,os,sys,numpy as np,data; from compare import hide,gp; from essence import traits,grid; H=os.path.dirname(os.path.abspath(__file__)); NEW=os.environ.get("NEW"); S=data.NEW if NEW else data.T; Q=["goes","bend","end","start","reaches","rule"]; neutral={"-","mixed"}
L={}; W={}
for nm in S:
    d=S[nm](); X,y,c,G=d["X"],d["y"],d["c"],d["G"]; lo=np.median([X[c==g,0].min() for g in range(G)]); hi=np.median([X[c==g,0].max() for g in range(G)]); x=grid(lo,hi); gs=np.arange(G) if G<=24 else np.linspace(0,G-1,24).astype(int); xg=np.tile(x,len(gs))[:,None]; cg=np.repeat(gs,len(x)); f=nm.replace(" ","-")
    for s in(1,2):
        a=~hide(y,c,G,s); m=np.asarray(gp(X[a],y[a],c[a],G,xg,cg,s)[0]).reshape(len(gs),-1); W[nm,s]=traits(m,x)
        for k,p in(("a",f"{H}/run/cmp_p4_{f}_60_{s}.json"),("b",f"{H}/run/again/{f}_{s}.json")):
            if os.path.exists(p): r=json.load(open(p)); h=r["random"]["held"] if k=="a" else r["held"]; L[nm,s,k]={q:v[0] for q,v in h.items() if v[1]>=.9 and q in Q and v[0] not in neutral}
def both(a,b): return {q:v for q,v in a.items() if b.get(q)==v}
def seen(a,w): return {q:v for q,v in a.items() if w.get(q)==v}
def pair(A,B):
    n=bad=0; w=[]
    for nm in S:
        a,b=A(nm),B(nm)
        if a is None or b is None: continue
        for q in a.keys()&b.keys(): n+=1; bad+=a[q]!=b[q]; w+=[(nm,q,a[q],b[q])]*(a[q]!=b[q])
    return n,bad,w
g=lambda nm,s,k:L.get((nm,s,k)); say=lambda t,r:print(f"{t:64s} {r[1]} of {r[0]} contradict ({r[1]/max(r[0],1):.0%})",r[2][:6])
for s in(1,2): say(f"the same rows searched twice, sample {s}, one look",pair(lambda n:g(n,s,"a"),lambda n:g(n,s,"b")))
for s in(1,2): say(f"the same rows searched twice, sample {s}, with a witness",pair(lambda n:g(n,s,"a") and seen(g(n,s,"a"),W[n,s]),lambda n:g(n,s,"b") and seen(g(n,s,"b"),W[n,s])))
for k in "ab": say(f"two samples, one look ({k})",pair(lambda n:g(n,1,k),lambda n:g(n,2,k)))
say("two samples, two looks each",pair(lambda n:g(n,1,"a") is not None and g(n,1,"b") is not None and both(g(n,1,"a"),g(n,1,"b")) or None,lambda n:g(n,2,"a") is not None and g(n,2,"b") is not None and both(g(n,2,"a"),g(n,2,"b")) or None))
for k in "ab": say(f"two samples, with a witness ({k})",pair(lambda n:g(n,1,k) and seen(g(n,1,k),W[n,1]),lambda n:g(n,2,k) and seen(g(n,2,k),W[n,2])))
say("two samples, the witness alone",pair(lambda n:{q:v for q,v in W[n,1].items() if v and v not in neutral},lambda n:{q:v for q,v in W[n,2].items() if v and v not in neutral}))
