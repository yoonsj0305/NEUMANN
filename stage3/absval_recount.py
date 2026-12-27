"""Independent recount of the four controls on the sealed ABS test. Shares no code with the engine, with the ABS programs or with absval_controls.py:
its own reader of the recorded structures and concepts, its own arithmetic, its own enumeration of short rules (numpy).
  python3 absval_recount.py <fit.json[.gz]> <truth.json[.gz]> <folder with the extracted runs> [absval.json to compare with]
The cost of trying rules is not counted here (it is 1-7% of the cost at 1 s and at most 0.4% at 20 s); search costs and learning costs are."""
import collections, gzip, json, re, sys
import numpy as np
op=lambda f: json.load(gzip.open(f) if f.endswith("gz") else open(f))
fit,truth,RUNS=op(sys.argv[1]),op(sys.argv[2]),sys.argv[3]; LIM=10**15; KW=1.9994661710079816e-07; B=(20,10,3,1); NS=(10,20,40,80)
def toks(s): return re.findall(r"\(|\)|[#\w]+",s)
def tree(s):
    st=[[]]
    for w in toks(s):
        if w=="(": st.append([])
        elif w==")": g=st.pop(); st[-1].append(g)
        else: st[-1].append(w)
    return st[0][0]
def put(t,a): return a[int(t[1:])] if isinstance(t,str) and t[0]=="#" else t if isinstance(t,str) else [t[0]]+[put(x,a) for x in t[1:]]
def flat(t,C):
    """write the concepts out"""
    if isinstance(t,str): return C[t] if t in C else t
    a=[flat(x,C) for x in t[1:]]; return put(C[t[0]],a) if t[0] in C else [t[0]]+a
def rule(s,C): d=s.count("R[r1 + "); return d,flat(tree(s[s.index("T[")+2:len(s)-1-d]),C)
def size(t): return 0 if isinstance(t,str) else 1+sum(size(x) for x in t[1:])
def val(t,e):
    if isinstance(t,str): return e[t]
    a=[val(x,e) for x in t[1:]]
    if None in a: return None
    o,x=t[0],a[0]
    if len(a)==1: v={"inc":x+1,"dec":max(0,x-1),"dbl":2*x,"half":x//2,"sq":x*x}[o]
    else:
        y=a[1]
        if o in("div","mod") and y==0: return None
        v=x+y if o=="add" else max(0,x-y) if o=="sub" else x*y if o=="mul" else x//y if o=="div" else x%y if o=="mod" else max(x,y) if o=="max" else min(x,y)
    return None if v>LIM else v
def apply(r,o):
    d,t=r; v=list(o["fit"]); lv=[v]
    for _ in range(d):
        v=[b-a for a,b in zip(v,v[1:])]
        if min(v)<0: return None
        lv.append(v)
    w=list(lv[-1]); n0=o["offset"]+d
    if any(val(t,{"x":n0+j,"r1":w[j-1],"r2":w[j-2],"r3":w[j-3]})!=w[j] for j in range(3,len(w))): return None
    last=[u[-1] for u in lv[:-1]]; out=[]
    for _ in range(14):
        q=val(t,{"x":n0+len(w),"r1":w[-1],"r2":w[-2],"r3":w[-3]})
        if q is None: return out+[None]*(14-len(out))
        w.append(q)
        for i in range(len(last)-1,-1,-1): q+=last[i]; last[i]=q
        out.append(q)
    return out
def short_rules(P):
    best={}
    for d in (0,1,2):
        rows,key,start=[],[],[]
        for k,o in P.items():
            v=list(o["fit"]); bad=False
            for _ in range(d):
                v=[b-a for a,b in zip(v,v[1:])]
                if min(v)<0: bad=True; break
            if bad: continue
            key.append(k); start.append(len(rows)); rows+=[(o["offset"]+d+j,v[j-1],v[j-2],v[j-3],v[j]) for j in range(3,len(v))]
        a=np.array(rows,dtype=np.int64).T; y=a[4]; leaf=[(n,a[i]) for i,n in enumerate(("x","r1","r2","r3"))]
        fix=lambda v,ok: np.where(ok&(v<=LIM)&(v>=0),v,-1)
        def un(t,v):
            g=v>=0; w=np.where(g,v,0)
            for o,z,h in (("inc",w+1,g),("dec",np.maximum(0,w-1),g),("dbl",2*w,g),("half",w//2,g),("sq",np.minimum(w,31622776)**2,g&(w<=31622776))): yield [o,t],fix(z,h)
        def bi(s,u,t,w):
            g=(u>=0)&(w>=0); u=np.where(g,u,0); w=np.where(g,w,0); nz=w>0; ww=np.where(nz,w,1); sm=u.astype(float)*w.astype(float)<2e15
            for o,z,h in (("add",u+w,g),("sub",np.maximum(0,u-w),g),("mul",np.where(sm,u,0)*np.where(sm,w,0),g&sm),("div",u//ww,g&nz),("mod",u%ww,g&nz),("max",np.maximum(u,w),g),("min",np.minimum(u,w),g)): yield [o,s,t],fix(z,h)
        def look(t,v,n):
            for j in np.flatnonzero(np.logical_and.reduceat(v==y,start)):
                if key[j] not in best or n+d<best[key[j]][0]: best[key[j]]=(n+d,(d,t))
        for t,v in leaf: look(t,v,0)
        one=[z for t,v in leaf for z in un(t,v)]+[z for t,v in leaf for s,u in leaf for z in bi(t,v,s,u)]
        for t,v in one: look(t,v,1)
        for t,v in one:
            for z in un(t,v): look(*z,2)
            for s,u in leaf:
                for z in bi(t,v,s,u): look(*z,2)
                for z in bi(s,u,t,v): look(*z,2)
    return {k:apply(r,P[k]) for k,(_,r) in best.items()}
EV={(g,o["id"]):o for g in fit for o in fit[g]["eval"]}; SH=short_rules(EV); Z={(g,i):x["judged"] for g in truth for i,x in truth[g]["problems"].items()}
tot=collections.defaultdict(lambda:[[0]*4,[0]*4,[0.0]*4]); eq=collections.defaultdict(list); chk=[0,0]
for g in fit:
    L=json.load(open(f"{RUNS}/learn_{g}.json")); E={(e["arm"],e["n"]):e["rows"] for e in json.load(open(f"{RUNS}/eval_{g}.json"))}; LO={o["id"]:o for o in fit[g]["learn"]}; lib={}; acq={"RESET":0.0}
    for a in ("RESET","ABS","STITCH"):
        seen={}
        for i,t in enumerate(L[a]["tasks"]):
            if not t["s"]: continue
            m=max(x for x in (0,)+NS if x<=i); C={c["name"]:c["body"] for c in L[a]["snapshots"][str(m)]["concepts"]} if m else {}
            r=rule(t["s"],C); chk[0]+=1; chk[1]+=apply(r,LO[t["id"]])==t["p"]; seen.setdefault(json.dumps(r),i)
        lib[a]=[json.loads(x) for x in sorted(seen,key=lambda x:(json.loads(x)[0]+size(json.loads(x)[1]),seen[x]))]
        acq[a]=sum(t["a"] for t in L[a]["tasks"])*KW+L[a]["snapshots"]["80"]["learning_cpu"]
    memo={(a,o["id"]):next((p for p in (apply(r,o) for r in lib[a]) if p),None) for a in lib for o in fit[g]["eval"]}; per={}
    for name,rows,s,m,learn in (("N",E["RESET",0],0,None,0),("S",E["RESET",0],1,None,0),("M",E["RESET",0],0,"RESET","RESET"),("SM",E["RESET",0],1,"RESET","RESET"),("A",E["ABS",80],0,None,"ABS"),("T",E["STITCH",80],0,None,"STITCH"),("SMA",E["ABS",80],1,"ABS","ABS"),("SMT",E["STITCH",80],1,"STITCH","STITCH")):
        T=tot[g[0],name]; q=[]
        for i in range(4):
            ok=bad=0; w=0.0
            for r in rows:
                p=(SH.get((g,r["id"])) if s else None) or (memo[m,r["id"]] if m else None)
                if p is None: p=r["p"][i]; w+=r["a"][i]*KW
                ok+=p==Z[g,r["id"]]; bad+=p is not None and p!=Z[g,r["id"]]
            T[0][i]+=ok; T[1][i]+=bad; T[2][i]+=w; q.append((ok,w+(acq[learn] if learn else 0)))
        per[name]=(q,len(rows))
    for i in range(4):
        ta=per["A"][0][i][1]
        for base in ("N","T"):
            up=[z for z in per[base][0] if z[1]>=ta]; lo=[z for z in per[base][0] if z[1]<=ta]
            for side,c in (("at least",min(up,key=lambda z:z[1]) if up else None),("at most",max(lo,key=lambda z:z[1]) if lo else None)):
                eq[g[0],base,B[i],side].append(None if c is None else (100*(per["A"][0][i][0]-c[0])/per["A"][1],c[1]/ta))
print("recorded learning answers reproduced:",chk[1],"of",chk[0])
for k,v in tot.items(): print(k[0],f"{k[1]:4s} solved {v[0]} wrong {v[1]} search cost {[round(x) for x in v[2]]}")
print("equal total budget, ABS minus baseline, percentage points (groups where the baseline has such a step)")
for (k,b,s,side),v in eq.items():
    w=[x for x in v if x]
    if w: print(f"  {k} ABS at {s:2d} s - {b} with {side} the same total: {sum(x[0] for x in w)/len(w):+.1f}  ({len(w)}/{len(v)} groups, total of the baseline {sum(x[1] for x in w)/len(w):.2f} of ABS)")
if len(sys.argv)>4:
    X=json.load(open(sys.argv[4])); bad=n=0
    for (k,a),v in tot.items():
        for i in range(4):
            c=[X[g]["cells"][f"{a}|{0 if a in('N','S') else 80}"][i] for g in X if g[0]==k]; n+=2; bad+=(sum(sum(x["ok"]) for x in c)!=v[0][i])+(sum(sum(x["wr"]) for x in c)!=v[1][i])
    print("solved and wrong counts equal to absval_controls.py:",n-bad,"of",n)
