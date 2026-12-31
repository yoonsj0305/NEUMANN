"""What does living do? python3 test/life.py <what> ...
  live  <from> <to> <amount> <scatter> [sleep]   it meets so many systems one after another (part 'life'), from the knowledge in one folder into another
  told  <from> <to> <amount>                     the same systems, but their true laws are simply told: how much could be learned from them at most?
  meet  <knowledge> <out.json> <part> <scatter> <seconds>    every system of a part met with that knowledge, nothing kept; two at a time
  ask   (the same)    it may ask the system itself, up to four records from starts it chooses"""
import sys,os,json,time,shutil,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.environ.get("NEUMANN",T_+"/.."),T_]
import numpy as np,others; from neumann import Neumann,spoken
def one(z):
    home,p,sc,sec=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); t,Z=others.seen(p,sc); t0=time.process_time()
    try: A,_=n.record(t,Z,[f"u{j+1}" for j in range(p["d"])],frm=p["id"],sec=sec,keep=False); E=spoken(A); r=dict(off=others.right(p,E),law=all(a.law for a in A.values()),chi=float(list(A.values())[0].miss),e=E)
    except Exception as x: r=dict(off=9.,law=False,chi=9.,e=None,broke=repr(x)[:90])
    return dict(id=p["id"],cpu=time.process_time()-t0,**r)
def lab_(p,sc):
    """the system itself, from any start it can bear"""
    f=others.field(p["e"]); import zlib; g=np.random.default_rng(zlib.crc32(p["id"].encode())+7); big=max(np.abs(p["U"]).max(),np.abs(p["V"]).max())
    def lab(u0): V=others.run(f,np.asarray(u0,float),p["t"],1e-7); return None if V is None or np.abs(V).max()>1e4*big else (p["t"],V*(1+sc*g.normal(size=V.shape)))
    return lab
def two(z):
    home,p,sc,sec=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); t0=time.process_time(); lab=lab_(p,sc)
    try: A,asked=n.explore(lab,p["U"][0],[f"u{j+1}" for j in range(p["d"])],most=ASK,proof=PROOF,frm=p["id"],sec=sec,keep=False); E=spoken(A); r=dict(off=others.right(p,E),law=all(a.law for a in A.values()),chi=float(list(A.values())[0].miss),e=E,asked=len(asked))
    except Exception as x: r=dict(off=9.,law=False,chi=9.,e=None,broke=repr(x)[:90],asked=ASK)
    return dict(id=p["id"],cpu=time.process_time()-t0,**r)
ASK=int(os.environ.get("ASK",4)); PROOF=bool(int(os.environ.get("PROOF",0)))
def tally(R,tol=3e-2): return dict(n=len(R),right=sum(r["off"]<tol for r in R),sure_right=sum(r["law"] and r["off"]<tol for r in R),sure_wrong=sum(r["law"] and r["off"]>=tol for r in R),near=sum(r["off"]<.1 for r in R),cpu=round(sum(r["cpu"] for r in R)),records=sum(r.get("asked",1) for r in R))
def meet(home,out,part,sc,sec,jobs=2,how=one):
    import multiprocessing as mp; P=others.load(part); Z=[(home,p,sc,sec) for p in P]
    with mp.get_context("fork").Pool(jobs) as q: R=q.map(how,Z,chunksize=1)
    json.dump(dict(tally=tally(R),R=R),open(out,"w"),indent=0,default=float); print(home,part,sc,tally(R),flush=True); return R
if __name__=="__main__":
    w,a=sys.argv[1],sys.argv[2:]
    if w in("meet","ask"): meet(a[0],a[1],a[2],float(a[3]),float(a[4]),jobs=int(os.environ.get("JOBS",2)),how=dict(meet=one,ask=two)[w])
    if w in("live","told"):
        os.makedirs(a[1],exist_ok=True); [shutil.copy(f"{a[0]}/{f}",a[1]) for f in(os.listdir(a[0]) if os.path.isdir(a[0]) else [])]
        n=Neumann(a[1]); P=others.load("life")[:int(a[2])]; t0=time.process_time(); L=[]
        if w=="told":
            import said_as; from sayings import heard
            for p in P: heard(n.store,[said_as.post(e) for e in p["e"]],p["id"])
        else:
            sc=float(a[3])
            for i,p in enumerate(P):
                t,Z=others.seen(p,sc); q=time.process_time(); A,_=n.record(t,Z,[f"u{j+1}" for j in range(p["d"])],frm=p["id"]); L.append(dict(id=p["id"],off=others.right(p,spoken(A)),law=all(x.law for x in A.values()),cpu=time.process_time()-q)); print(i,L[-1],flush=True)
                if len(a)>4 and i%8==7: n.sleep(sec=20.,most=200.)
        n.save(); json.dump(dict(cpu=time.process_time()-t0,L=L,sayings=len(n.store.facts.get("sayings",[]))),open(a[1]+"/life.json","w"),default=float); print(a[1],len(n.store.facts.get("sayings",[])),time.process_time()-t0)
