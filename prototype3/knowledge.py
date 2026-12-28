"""What was learned from other phenomena. A form is a law with its numbers taken out; it is worth keeping if it also says phenomena it was not found in.
A form that is known costs little to say again, is tried before anything is searched for, and if it already says all that the network finds sayable, nothing is searched."""
import json,os; from shared import *
def bare(e): return " ".join(("?" if t[0] in "{?" else "")+"%.5g"%(np.mean([float(z) for z in t.strip("{}?").split(",")])) if isn(t) else t for t in e.split())
def nx(e): return 1+max([int(t[1:]) for t in e.split() if t[0]=="x"],default=-1)
class Knowledge:
    """forms: shape -> e (numbers as they last were, in units of the table's own size), on: tables it says well, from_: tables it was found in"""
    def __init__(s,path=None):
        s.path=path; s.F={}; s.S={}
        if path and os.path.exists(path): z=json.load(open(path)); s.F,s.S=z["laws"],z["systems"]
    def add(s,e,table,found=True):
        e=bare(e); k=shape(e); f=s.F.setdefault(k,dict(e=e,on=[],from_=[]))
        if table not in f["on"]: f["on"].append(table)
        if found and table not in f["from_"]: f["from_"].append(table)
    def learn(s,law,table):
        s.add(law.e,table)
        for a in law.alt: s.add(a[0][0],table)
    def learn_system(s,m,table):
        import system as Y
        for z in [m.s]+m.alt[:2]:
            f=s.S.setdefault(Y.shape(z,m.G),dict(s=Y.regroup(z),on=[]))
            if table not in f["on"]: f["on"].append(table)
    def systems(s): return [f["s"] for f in sorted(s.S.values(),key=lambda f:-len(f["on"]))]
    def save(s,path=None): json.dump(dict(laws=s.F,systems=s.S),open(path or s.path,"w"),indent=0)
    def forms(s,K): # most widely true first
        return sorted([f for f in s.F.values() if nx(f["e"])<=K],key=lambda f:(-len(f["on"]),len(f["e"].split())))
    def said(s): n=max(2,len(s.F)); return {k:3+math.log2(n)-math.log2(len(f["on"])) for k,f in s.F.items()}
def starts(e,rng,n):
    o=[e]
    for i in range(n): m=.5+.5*(i%2); o.append(" ".join(("?" if t[0]=="?" else "")+"%.5g"%(float(t.strip("?"))*math.exp(m*rng.normal())) if isn(t) else t for t in e.split()))
    return o
def place(e,x,y,c,G,rng,n=5,its=30):
    """the form on another table: its numbers are looked for from several places"""
    if G<2: e=e.replace("?","")
    b=(1e30,e)
    for s in starts(e,rng,n):
        f,g=fit(x,y,c,G,s,its)
        if f<b[0]: b=(f,g)
    return b
def recall(known,Z,T,c,G,J,rng,sec,keep=10):
    """-> the forms known from elsewhere that say this table best, already put to the test"""
    t0=time.process_time(); h=J.F[0]; a=~h; per=np.bincount(c,minlength=G).min(); R=[]
    for f in known.forms(Z.shape[1]):
        if time.process_time()-t0>.6*sec: break
        if f["e"].count("?")>max(1,per-3): continue
        v,g=place(f["e"],Z[a],T[a],c[a],G,rng)
        if v<1e29: r=value(Z[h],c[h],G,g)-T[h]; r=float(np.mean(np.minimum(np.nan_to_num(r*r,nan=9.),J.cap*4))); R.append((r+.2*v,g))
    R.sort(key=lambda z:z[0]); o=[]
    for r,g in R[:keep]:
        if time.process_time()-t0>sec: break
        J(g); o.append(g)
    return o,len(R)
