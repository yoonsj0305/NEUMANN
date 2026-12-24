"""OBS-A, sequences: what does asking for a further observation buy, apart from every other mechanism?
The frozen structural engine of NF-1 is called as it is (16 terms in, one law out). Asking lives in this wrapper only:
the law is run on; the next term is asked; if it is as told, go on; if not, the law is dead and the engine searches again on the 16 terms that end with the refuting one,
inside the SAME search budget. Every law must hold on every term seen (from the fourth on). obs.py <all.txt> <ids> <out> <seconds> [ask]"""
import sys,os,json,math,subprocess,tempfile,time
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,"../neural/form1"))
from later import parse,ev,nops,nleaf,code
from multiprocessing import Pool
RUN="/home/claude/nf1_run"; ASK=8; FIRST,LAST=24,38                       # at most 8 asked terms (16..23); every arm is judged on terms 24..37
def evid(v):
    r=range(3,len(v)); return min(code([v[i]-q[i-3] for i in r]) for q in ([0]*len(r),[v[i-1] for i in r],[2*v[i-1]-v[i-2] for i in r],[3*v[i-1]-3*v[i-2]+v[i-3] for i in r],[v[i-2] for i in r],[v[i-3] for i in r],[2*v[i-1] for i in r],[v[i-1]*v[i-1]//max(1,v[i-2]) for i in r]))
def size(t): return nops(t)*3.585+nleaf(t)*2
def enough(v,t): return evid(v)-size(t)>=-10                                # the frozen evidence rule, for any number of terms
def next_(law,v,off):
    """the law's word on the term after v"""
    t,la=law; n=len(v); w=[v[i]-v[i-1] for i in range(n-3,n)] if la else v[-3:]
    if min(w)<0: return None
    r=ev(t,{"x":off+n,"r1":w[-1],"r2":w[-2],"r3":w[-3]}); return None if r is None else r+v[-1] if la else r
def holds(law,v,off,a=3): return all(next_(law,v[:i],off)==v[i] for i in range(a+law[1],len(v)))
def told(law,v,off):
    v=list(v)
    while len(v)<LAST:
        r=next_(law,v,off)
        if r is None: return None
        v.append(r)
    return v[FIRST:LAST]
def line(i,off,w): return f"R {i} {off} 0 0 0 "+" ".join(map(str,w))+" 0"*14
def engine(lines,B,part=0,parts=1):
    f=tempfile.NamedTemporaryFile("w",suffix=".prob",delete=False); f.write(f"{len(lines)}\n"+"\n".join(lines)+"\n"); f.close()
    o=subprocess.run(["./run",f.name,"freq","weights/F.txt",f"2:{min(.02,B/2)},3:{B-min(.02,B/2)}","-","0",str(part),str(parts)],cwd=RUN,capture_output=True,text=True).stdout; os.unlink(f.name); R={}
    for l in o.splitlines(): a=l.split(); R[int(a[1])]=(None if a[8]=="-" else (parse(a[8]),int(a[7])),float(a[3]))
    return R
def follow(job):
    """the asking loop for one problem. trace: one entry for every law that was entertained: [law, seconds of its search, terms seen when it died or was answered]"""
    i,off,y,law,cpu,B=job; seen=16; T=[]; end="no law"; t0=time.process_time()
    while law:
        while seen<16+ASK and next_(law,y[:seen],off)==y[seen]: seen+=1
        if seen==16+ASK: T.append([law,seen,"kept"]); end="kept"; break
        seen+=1; T.append([law,seen,"refuted"]); law=None; end="refuted"    # the refuting term has been seen as well
        while B-cpu>.03:
            a=seen-16; r=engine([line(i,off+a,y[a:seen])],B-cpu)[i]; cpu+=r[1]; law=r[0]; break
        if law and not holds(law,y[:seen],off): T.append([law,seen,"fails on an earlier term"]); law=None; end="fails earlier"
        elif law is None: end="refuted, nothing after"
    return i,dict(trace=T,cpu=cpu,end=end,asked=seen-16,own=time.process_time()-t0)
def problems(A,ids):
    I=set(map(int,open(ids).read().split())); Y={}
    for l in open(A):
        a=l.split(" ",4); i=int(a[0])
        if i in I: Y[i]=(int(a[1]) if abs(int(a[1]))<=1000 else 1,[int(x) for x in a[4].split()[:LAST]])
    return Y
if __name__=="__main__":
    A,ids,out,B=sys.argv[1:5]; B=float(B); Y=problems(A,ids); L=[line(i,*(Y[i][0],Y[i][1][:16])) for i in sorted(Y)]
    with Pool(2) as p:
        R={}; [R.update(r) for r in p.starmap(engine,[(L,B,k,2) for k in (0,1)])]
        rec={i:dict(law=R[i][0],cpu=R[i][1]) for i in Y}
        if len(sys.argv)>5:
            J=[(i,Y[i][0],Y[i][1][:16+ASK],R[i][0],R[i][1],B) for i in Y if R[i][0]]       # only the 8 askable terms are handed over
            for i,d in p.imap_unordered(follow,J): rec[i]["ask"]=d
    json.dump(rec,open(out,"w"))
