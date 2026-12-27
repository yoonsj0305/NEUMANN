"""OBS-A, lists: the frozen list engine (l3lst.py, arm RES, untouched, 30 CPU s) on the random 20 of the 84 development tasks that MIDQ gave 4 times its time (0 of 20 solved).
Here it gets observations instead: 16 more, drawn at random, or 16 chosen by one rule for every task. Answers to new inputs come from the hand-written tables (defs.py), which the engine never sees.
Judged on examples 16-31 as before. lists.py <rand|chosen> <part> <out> [seconds]"""
import sys,os,json,re,random,time
S=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")); M=S+"/results/L3/midq"; os.chdir(M); sys.path[:0]=[M,S]
from more_time import ids; import l3lst as L; from defs import ALL,ex
def ask(i,xs):
    try: o=ALL[i].run(xs); return None if o is None or len(o)>40 else tuple(map(int,o))
    except Exception: return None
def rand(i,E,r):
    v=[e for x,_ in E for e in x]
    while True: yield tuple(r.choice(v) for _ in range(len(r.choice(E)[0])))
def chosen(i,E,r):
    """what the same law does to the smallest inputs and to the structural predecessors: the empty list, then every tail of shown inputs, longest input first, then those inputs with one element changed"""
    yield (); X=sorted({x for x,_ in E},key=lambda x:(-len(x),x))
    for x in X[:2]:
        for k in range(len(x)-1,0,-1): yield x[k:]
    for x in X:
        for k in range(len(x)): yield x[:k]+(x[k]+1,)+x[k+1:]
def more(i,E,how,n=16):
    r=random.Random("OBSA"+i); A=dict(E); o=[]
    for x in globals()[how](i,E,r):
        if x in A: continue
        y=ask(i,x)
        if y is None: continue
        A[x]=y; o.append((x,y))
        if len(o)==n: break
    return o
if __name__=="__main__":
    how,p,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]; B=float(sys.argv[4]) if len(sys.argv)>4 else 30.; T=ids[:20][p::2] if B==30 else ids[20:22]
    for i in T:
        A=ex(i); E,J=A[:16],A[16:32]; N=more(i,E,how); assert all(tuple(map(int,ALL[i].run(x)))==y for x,y in A); t=time.process_time(); s=L.solve(E+N,{},"RES",0,t+B)
        ok=None if s is None else all(L.run_st(s,x,{})==y for x,y in J); print(json.dumps(dict(id=i,asked=len(N),ok=ok,cpu=round(time.process_time()-t,1),law=s and L.show(s),new=N[:4])),file=open(out,"a"),flush=True)
