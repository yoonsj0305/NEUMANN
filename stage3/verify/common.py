"""One question put to every recorded law, whatever domain or engine it came from:  how many bits of what was seen does it explain, and how many bits does it take to say?
No engine is run. A record = dict(dom, id, arm, right, now (does today's rule of that domain let it answer), E, C, E3, C3, cpu, ms, pred)"""
import json,sys,os,glob,math,re,ast,tarfile,gzip,time,collections
H=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(H,".."); sys.path[:0]=[S+"/recount",S+"/neural/form1",S+"/unify"]
import laws as RL; from later import parse,ev; from one import OP,BOUND
OPB,LEAF=3.585,2.                                                          # the frozen prices of the sequence rule, unchanged
def code(res):                                                             # the frozen coder of the sequence rule, unchanged
    s=set(); b=0
    for x in res: b+=1 if x in s else 2*math.log2(1+abs(x))+1+(x!=0); s.add(x)
    return b
def nulls(v,r,x):
    a,b,c=(v[r-j] if r>=j else 0 for j in(1,2,3)); return (0,a,2*a-b,3*a-3*b+c,b,c,2*a,a*a//max(1,b),x)
def evidence(runs,k,nine=True):
    """runs = [(values, the value standing at each row)]. Bits the shown rows from k on would cost by the best simple guess"""
    R=[(v[r],nulls(v,r,x[r] if r<len(x) else 0)) for v,x in runs for r in range(k,len(v))]
    return min(code([y-n[j] for y,n in R]) for j in range(9 if nine else 8)) if R else 0.
# ---- sequence laws: a term over x, r1, r2, r3 and how many times the column was differenced
def leaves(t): return 1 if isinstance(t,(str,int)) else sum(leaves(z) for z in t[1:])
def nop(t): return 0 if isinstance(t,(str,int)) else 1+sum(nop(z) for z in t[1:])
def lag(t): return (int(t[1]) if t in("r1","r2","r3") else 0) if isinstance(t,(str,int)) else max(lag(z) for z in t[1:])
def evs(t,env):                                                            # semantics of the common executor (unify/one.py)
    if isinstance(t,int): return t
    if isinstance(t,str): return env[t]
    a=[evs(z,env) for z in t[1:]]
    if None in a: return None
    v=OP[t[0]](a[0],a[1] if len(a)>1 else 0); return None if v is None or v>BOUND else v
def follow(t,d,v,off,f=evs):
    """the term after v"""
    lv=[list(v)]
    for _ in range(d): lv.append([b-a for a,b in zip(lv[-1],lv[-1][1:])])
    w=lv[-1]; g=lambda j:w[-j] if len(w)>=j else 0
    r=f(t,dict(x=off+len(v),r1=g(1),r2=g(2),r3=g(3))); return None if r is None else r+sum(z[-1] for z in lv[:-1])
def seqrec(t,d,shown,off,judged,cost=None,f=evs):
    """k = the first row from which the law tells every shown row; the rows above it are given by observation"""
    k=len(shown)
    while k>lag(t)+d and follow(t,d,shown[:k-1],off,f)==shown[k-1]: k-=1
    v=list(shown)
    while len(v)<len(shown)+len(judged):
        z=follow(t,d,v,off,f)
        if z is None: break
        v.append(z)
    runs=[(shown,[off+i for i in range(len(shown))])]; o,l=(nop(t),leaves(t)) if cost is None else cost
    return dict(right=v[len(shown):]==list(judged),k=k,E=evidence(runs,k),C=(o+d)*OPB+(l+2*d)*LEAF,E3=evidence(runs,3,False),C3=o*OPB+l*LEAF,pred=str(v[len(shown):]))
# ---- table laws: every different column once; reading a column, a list operation, a cut and a joint are one operation each; a start is one bit
def lops(q): return 0 if q[0]=="xs" else 1+lops(q[1])+(lops(q[2]) if q[2] else 0)
def tcost(f):
    seen=set(); o=l=b=0
    def go(e):
        nonlocal o,l,b
        k=e[0]
        if k in "xuc": l+=1; return
        if repr(e) in seen: l+=1; return                                   # a column used again is read, not written again
        seen.add(repr(e))
        if k=="o": o+=1; go(e[2]); e[3] and go(e[3])
        elif k=="s": b+=1; go(e[2])
        else: o+=1+lops(e[1]); go(e[2])
    for p in f:
        o+=(p[0] in "KA")+(lops(p[1]) if p[0] in "QKM" else 0)
        for e in RL.parts([p]):
            if not(p[0]=="K" and e==("x",)): go(e)
    return o+len(f)-1,l,b
def tabrec(law,shown,judged):
    f=RL.P(law).frame(); o,l,b=tcost(f); g=[RL.run(f,x) for x,_ in judged]; fit=all(RL.run(f,x)==y for x,y in shown); runs=[(y,x) for x,y in shown]
    return dict(fit=fit,right=g==[y for _,y in judged],k=0,E=evidence(runs,0),C=o*OPB+l*LEAF+b,E3=evidence(runs,3 if len(shown)==1 else 0,False),C3=o*OPB+l*LEAF,pred=str(g))
OLD=lambda r:r["E3"]-r["C3"]>=-10                                          # the sequence rule of today
def timed(fn,*a,**k): t=time.process_time(); r=fn(*a,**k); r["ms"]=(time.process_time()-t)*1e3; return r
def col1():
    A={}; I=set(open("/home/claude/col1_run/ids").read().split())
    for l in open("/tmp/col/all.txt"):
        a=l.split(" ",4)
        if a[0] in I: A[int(a[0])]=(int(a[1]) if abs(int(a[1]))<=1000 else 1,[int(z) for z in a[4].split()[:30]])
    cpu=0
    for l in open("/home/claude/col1_run/s.out"):
        a=l.split(); cpu+=float(a[3])
        if a[8]=="-": continue
        off,y=A[int(a[1])]; r=timed(seqrec,parse(a[8]),int(a[7]),y[:16],off,y[16:30],f=ev); r.update(dom="sequences A (COL-1)",id=a[1],arm="s",now=OLD(r)); yield r
    CPU["sequences A (COL-1)"]=cpu
def obsa():
    from score import lw
    W="/home/claude/obsa_run/"; I=set(open(W+"ids").read().split()); A={}
    for l in open("/tmp/col/all.txt"):
        a=l.split(" ",4)
        if a[0] in I: A[a[0]]=(int(a[1]) if abs(int(a[1]))<=1000 else 1,[int(z) for z in a[4].split()[:30]])
    R=json.load(open(W+"s1.json")); CPU["sequences B (OBS-A)"]=sum(q["cpu"] for q in R.values())
    for i,q in R.items():
        if not q["law"]: continue
        t,d=lw(q["law"]); off,y=A[i]; r=timed(seqrec,t,int(d),y[:16],off,y[16:30],f=ev); r.update(dom="sequences B (OBS-A)",id=i,arm="s",now=OLD(r)); yield r
def absrec(worlds,arm,n,dom,lib):
    A=S+"/results/L3/abs/"; tf=tarfile.open(A+"runs.tar.gz"); FT=json.load(gzip.open(A+"fit.json.gz")); TR=json.load(gzip.open(A+"truth.json.gz")); CPU[dom]=0
    tup=lambda b:b if isinstance(b,(str,int)) else (b[0],)+tuple(tup(z) for z in b[1:])
    for w in worlds:
        a=[z for z in json.load(tf.extractfile(f"runs/eval_{w}.json")) if z["arm"]==arm and z["n"]==n][0]; P={q["id"]:q for k in FT[w] if isinstance(FT[w][k],list) for q in FT[w][k]}; L={}
        if lib:
            for c in json.load(tf.extractfile(f"runs/learn_{w}.json"))[arm]["snapshots"][str(n)]["concepts"]: L[c["name"]]=dict(b=tup(c["body"]))
        for q in a["rows"]:
            CPU[dom]+=q.get("cpu",0)
            if not q["s"] or not q["p"][0]: continue   # p[0]: the answer at the largest of the four recorded budgets
            s=q["s"]; d=0
            while s.startswith("R[r1 + "): s=s[7:-1]; d+=1
            raw=ast.literal_eval(s[2:-1]); t=expand(raw,L); p=P[q["id"]]; r=timed(seqrec,t,d,p["fit"],p["offset"],TR[w]["problems"][q["id"]]["judged"],cost=(nop(raw)+isinstance(raw,str)*(raw in L),leaves(raw))); r.update(dom=dom,id=w+"/"+q["id"],arm=arm,now=True); yield r
def expand(t,L):                                                           # a kept concept written out (as in unify/rerun.py)
    if isinstance(t,str): return L[t]["b"] if t in L else t
    if isinstance(t,int): return t
    a=[expand(z,L) for z in t[1:]]
    if t[0] in L:
        s=lambda z:a[int(z[1:])] if isinstance(z,str) and z[0]=="#" else z if isinstance(z,(str,int)) else (z[0],)+tuple(s(q) for q in z[1:])
        return s(L[t[0]]["b"])
    return (t[0],)+tuple(a)
def tabseq():
    L=open(S+"/mid1/seq.txt").read().split("\n"); X={}; dom="table on sequences"; CPU[dom]=0
    for k in range(0,len(L)-2,3): n=lambda z:(lambda w:(w[1:w[0]+1],w[w[0]+2:]))(list(map(int,z.split()))); X[L[k].split()[0]]=(n(L[k+1]),n(L[k+2]))
    for f in sorted(glob.glob(S+"/mid1/run1/seqG.*.txt")):
        for l in open(f):
            q=json.loads(l); CPU[dom]+=q["cpu"]
            if q["law"]: r=timed(tabrec,q["law"],[X[q["id"]][0]],[X[q["id"]][1]]); r.update(dom=dom,id=q["id"],arm="G",now=q["v"] in(0,1)); yield r
def lists():
    D={}; dom="lists"; CPU[dom]=0; seen=set()
    for f in sorted(glob.glob(S+"/mid1/run1/*.jsonl")):
        b=os.path.basename(f).split(".")[0]
        for l in open(f):
            q=json.loads(l); arm=("X-" if q["arm"]=="X-" else "G" if b=="X" else b); i=q["id"]; CPU[dom]+=q["cpu"] if arm=="G" else 0
            if not q["law"]: continue
            if i not in D: D[i]=[(json.loads(e["input"]),(lambda y:y if isinstance(y,list) else [y])(json.loads(e["target"]))) for e in json.load(open(S+f"/results/L3/ar59/listfn/{i}.json"))["examples"][:32]]
            r=timed(tabrec,q["law"],D[i][:16],D[i][16:]); r.update(dom=dom,id=i,arm=arm,now=q["v"] in(0,1),law=q["law"]); yield r
CPU={}
def everything():
    sys.path.insert(0,S+"/obsa"); E=[f"E{i}" for i in range(1,6)]; W=[f"W{i}" for i in range(1,11)]
    for g in(col1(),obsa(),absrec(E,"RESET",0,"sequences C (ABS external)",0),absrec(W,"RESET",0,"made sequences (ABS)",0),absrec(W,"ABS",80,"made sequences, concepts",1),tabseq(),lists()): yield from g
if __name__=="__main__":                                                    # does every record re-run as recorded? nothing about any rule is printed
    c=collections.defaultdict(collections.Counter)
    for r in everything(): c[r["dom"]]["laws"]+=1; c[r["dom"]]["right" if r["right"] else "wrong"]+=1; c[r["dom"]]["tells the last 8 shown rows" if r["k"]<=8 else "k>8"]+=1; c[r["dom"]]["fits"]+=r.get("fit",True)
    for d in c: print(d,dict(c[d]),"search CPU s",round(CPU[d]))
