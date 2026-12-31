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
    home,p,sc,sec=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); lab=lab_(p,sc); known=()
    if MODE=="nonet": n.store.facts.pop("sense",None)
    if MODE=="netonly": # the network alone: what was counted is forgotten
        q=n.store.facts.get("sense"); n=Neumann(""); n.store.facts["sense"]=q
    if MODE=="memory": # whole laws as they were met, nothing taken from them
        S=[z["laws"] for z in n.store.facts.get("sayings",[]) if len(z["laws"])==p["d"] and all(z["laws"])]; n=Neumann(""); known=[[plainly(e) for e in L] for L in S]
    t0=time.process_time()
    try: A,asked=n.explore(lab,p["U"][0],[f"u{j+1}" for j in range(p["d"])],most=ASK,proof=PROOF,frm=p["id"],sec=sec,keep=False,known=known); E=spoken(A); r=dict(off=others.right(p,E),offs=others.rights(p,E),law=all(a.law for a in A.values()),known=[bool(a.law or getattr(a,"known",False)) for a in A.values()],chi=float(list(A.values())[0].miss),e=E,asked=len(asked))
    except Exception as x: r=dict(off=9.,law=False,chi=9.,e=None,broke=repr(x)[:90],asked=ASK)
    return dict(id=p["id"],cpu=time.process_time()-t0,**r)
def four(z):
    """four records from four starts that nobody chose"""
    import zlib; home,p,sc,sec=z; n=Neumann(home if os.path.exists(home+"/store.json") else ""); lab=lab_(p,sc); g=np.random.default_rng(zlib.crc32(p["id"].encode())+99); X=np.r_[p["U"],p["V"]]; lo,hi=X.min(0),X.max(0); R=[others.seen(p,sc,0),others.seen(p,sc,1)]
    for _ in range(12):
        q=lab(lo+(hi-lo)*g.random(p["d"])); R+=[q] if q else []
        if len(R)==4: break
    t0=time.process_time()
    try: A,_=n.record(np.concatenate([t for t,_ in R]),np.concatenate([Z for _,Z in R]),[f"u{j+1}" for j in range(p["d"])],run=np.concatenate([np.full(len(t),k) for k,(t,_) in enumerate(R)]),frm=p["id"],sec=sec,keep=False); E=spoken(A); r=dict(off=others.right(p,E),law=all(a.law for a in A.values()),chi=float(list(A.values())[0].miss),e=E)
    except Exception as x: r=dict(off=9.,law=False,chi=9.,e=None,broke=repr(x)[:90])
    return dict(id=p["id"],cpu=time.process_time()-t0,**r)
def plainly(e): # formula -> [(term, how much)]
    from sayings import summed,said; return [(said(m),c) for m,c in summed(e).items()]
MODE=os.environ.get("MODE",""); ASK=int(os.environ.get("ASK",4)); PROOF=int(os.environ.get("PROOF",2))
def tally(R,tol=3e-2): return dict(n=len(R),right=sum(r["off"]<tol for r in R),sure_right=sum(r["law"] and r["off"]<tol for r in R),sure_wrong=sum(r["law"] and r["off"]>=tol for r in R),near=sum(r["off"]<.1 for r in R),cpu=round(sum(r["cpu"] for r in R)),records=sum(r.get("asked",1) for r in R),laws=sum(len(r.get("offs",[])) for r in R),laws_right=sum(z<tol for r in R for z in r.get("offs",[])),known=sum(sum(r.get("known",[])) for r in R),known_right=sum(k and z<tol for r in R for k,z in zip(r.get("known",[]),r.get("offs",[]))))
def meet(home,out,part,sc,sec,jobs=2,how=one):
    import multiprocessing as mp; P=others.load(part)[:int(os.environ.get("FIRST",9999))]; Z=[(home,p,sc,sec) for p in P]
    with mp.get_context("fork").Pool(jobs) as q: R=q.map(how,Z,chunksize=1)
    json.dump(dict(tally=tally(R),R=R),open(out,"w"),indent=0,default=float); print(home,part,sc,tally(R),flush=True); return R
if __name__=="__main__":
    w,a=sys.argv[1],sys.argv[2:]
    if w in("meet","ask","four"): meet(a[0],a[1],a[2],float(a[3]),float(a[4]),jobs=int(os.environ.get("JOBS",2)),how=dict(meet=one,ask=two,four=four)[w])
    if w in("live","told"):
        os.makedirs(a[1],exist_ok=True); [shutil.copy(f"{a[0]}/{f}",a[1]) for f in(os.listdir(a[0]) if os.path.isdir(a[0]) else []) if os.path.isfile(f"{a[0]}/{f}")]
        n=Neumann(a[1]); P=others.load(os.environ.get("LIFE","life")); sd=int(os.environ.get("ORDER",0)); P=[P[i] for i in np.random.default_rng(sd).permutation(len(P))] if sd else P; t0=time.process_time(); L=[]; most=int(a[2])
        if w=="told":
            import said_as; from sayings import heard; from sense import taught
            for p in P[:most]: heard(n.store,[said_as.post(e) for e in p["e"]],p["id"])
            print(taught(n.store)); n.save()
        else:
            sc=float(a[3]); rest=next((z for z in("sleep","net","retry") if z in a[4:]),"") # sleep: the network learns and open questions are looked at again; net, retry: one of the two only
            choose=os.environ.get("CHOOSE"); left={p["id"]:p for p in P}; first={k:lab_(p,sc)(p["U"][0]) for k,p in left.items()} if choose else {}
            for i in range(min(most,len(P))):
                q=time.process_time()
                if choose: k=n.which({k:first[k] for k in left}); p=left.pop(k) # it chooses itself what to study next
                else: p=P[i]
                chosen=time.process_time()-q
                try: A,asked=n.explore(lab_(p,sc),p["U"][0],[f"u{j+1}" for j in range(p["d"])],frm=p["id"])
                except Exception as x: L.append(dict(id=p["id"],off=9.,offs=[9.]*p["d"],known=[False]*p["d"],law=False,cpu=time.process_time()-q,asked=4)); print(i,"broke",repr(x)[:200],flush=True); A=None
                if A: L.append(dict(id=p["id"],off=others.right(p,spoken(A)),offs=others.rights(p,spoken(A)),known=[bool(x.law or getattr(x,"known",False)) for x in A.values()],law=all(x.law for x in A.values()),cpu=time.process_time()-q,chosen=chosen,asked=len(asked))); print(i,L[-1],flush=True)
                if choose: n.store.facts.setdefault("tries",[]).append([n.skimmed[p["id"]][0],n.skimmed[p["id"]][1],bool(any(L[-1]["known"]))])
                if rest and i%8==7: q=time.process_time(); new,done=n.sleep(sec=20.,most=60.,learn=rest!="retry",retry=rest!="net"); byid={p["id"]:p for p in P}; L[-1]["sleep"]=dict(cpu=time.process_time()-q,new=new,done=[(f,others.right(byid[f],s_)) for f,s_ in [(f,z) for f,z in [(f,[e for e in next(S["laws"] for S in n.store.facts["sayings"] if S["seen"]==f)]) for f,_ in done if f in byid]]]); print("  slept",L[-1]["sleep"],flush=True)
                if i+1 in(8,16,32,64,128,most): n.save(); os.makedirs(f"{a[1]}/{i+1}",exist_ok=True); [shutil.copy(f"{a[1]}/{f}",f"{a[1]}/{i+1}") for f in os.listdir(a[1]) if os.path.isfile(f"{a[1]}/{f}")]; json.dump(dict(cpu=time.process_time()-t0,L=L),open(f"{a[1]}/{i+1}/life.json","w"),default=float)
        if w=="live": n.save()
        S=n.store.facts.get("sayings",[]); json.dump(dict(cpu=time.process_time()-t0,L=L,sayings=len(S)),open(a[1]+"/life.json","w"),default=float); print(a[1],"understood",len(S),"open",len(n.open),"deepest",max([z.get("depth",0) for z in S],default=0),round(time.process_time()-t0))
