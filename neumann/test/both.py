"""One head, several kinds of worlds: python3 test/both.py <what> ...
  ask  <head> <out.json> <world> <part> [first n]        every problem of that part met with that head, nothing kept
  live <from> <to> <order seed> <sleep|awake> <world:part[:n]> ...   problems of these worlds in one mixed order, one after another, from one folder into another; snapshots on the way
worlds: records (systems of others.py, 1 % scatter; sealed10 and life10 0.2 %), rates (tables of rates.py, 1 %), physics (SRSD-Feynman, 1 %)"""
import sys,os,json,time,shutil,zlib,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); N_=os.environ.get("NEUMANN",T_+"/.."); sys.path[:0]=[N_,T_]
import numpy as np,others,rates; from neumann import Neumann,spoken; from store import value
def world(w,part,n=99999):
    if part=="last71": return [dict(w=w,id=p["id"],p=p,sc=.002) for p in others.load("sealed10")[150:]][:n] # not opened before 0.11 was frozen
    if w=="records": return [dict(w=w,id=p["id"],p=p,sc=.002 if part.endswith("10") else .01) for p in others.load(part)][:n]
    if w=="rates": return [dict(w=w,id=p["id"],p=p,sc=.01) for p in rates.load(part)][:n]
    if w=="engineering": import engineering; return [dict(w=w,id=p["id"],p=p,sc=.01) for p in engineering.load(part)][:n]
    if w=="physics": import physics; return [dict(w=w,id=p["id"],p=p,sc=.01) for p in physics.load(part)][:n]
def meet(n,q,keep,sec=float(os.environ.get("SEC",20))):
    """-> what came of one problem: off (how far from the truth, at worst), sure, known (law by law), cpu"""
    from life import lab_; p=q["p"]; t=time.process_time()
    try:
        if q["w"]=="records":
            A,asked=n.explore(lab_(p,q["sc"]),(p["U"][0]*1.25 if q.get("again") else p["U"][0]),[f"u{j+1}" for j in range(p["d"])],frm=p["id"],sec=sec,keep=keep); E=spoken(A); cpu=time.process_time()-t; off=others.rights(p,E); return dict(id=p["id"],w=q["w"],ok=bool(max(off)<.03),near=bool(max(off)<.1),law=all(a.law for a in A.values()),oks=[bool(z<.03) for z in off],nears=[bool(z<.1) for z in off],known=[bool(a.law or getattr(a,"known",False)) for a in A.values()],e=E,cpu=cpu,asked=len(asked))
        m=__import__(q["w"]); X,Z,_=m.rows(p,int(os.environ.get("ROWS",400)),again=q.get("again",0)); XT,_,YT=m.rows(p,1000,0.,1); a=n.see(X,Z,[f"{p['id']} {j+1}" for j in range(p["d"])],frm=p["id"],sec=sec,keep=keep); cpu=time.process_time()-t; e=a.raw.get("e") if isinstance(getattr(a,"raw",None),dict) else None; P=value(XT,e) if e else np.full(len(YT),np.nan); f=float(np.mean((P-YT)**2)/np.var(YT)) if np.all(np.isfinite(P)) else 9.
        return dict(id=q["id"],w=q["w"],ok=f<1e-5,near=f<1e-4,law=bool(a.law),oks=[f<1e-5],nears=[f<1e-4],known=[bool(a.law)],e=[e],off=f,cpu=cpu,asked=1,text=a.text[:200] if a.text else None)
    except Exception as x: d=p["d"] if q["w"]=="records" else 1; return dict(id=p["id"],w=q["w"],ok=False,near=False,law=False,oks=[False]*d,nears=[False]*d,known=[False]*d,e=None,cpu=time.process_time()-t,asked=0,broke=repr(x)[:120])
def tally(R): K=[(k,o,m) for r in R for k,o,m in zip(r["known"],r["oks"],r["nears"])]; return dict(n=len(R),right=sum(r["ok"] for r in R),sure_right=sum(r["law"] and r["ok"] for r in R),sure_wrong=sum(r["law"] and not r["ok"] for r in R),gross=sum(r["law"] and not r["near"] for r in R),laws_right=sum(o for r in R for o in r["oks"]),known=sum(k for k,*_ in K),known_wrong=sum(k and not o for k,o,_ in K),cpu=round(sum(r["cpu"] for r in R)),broke=sum("broke" in r for r in R))
def one(z): h,q,m=z; n=Neumann(h if h and os.path.exists(h+"/store.json") else ""); m and m(n); return meet(n,q,False)
def less(n): # what is taken away from a head, to see what it gave
    m=os.environ.get("LESS","")
    if "net" in m: n.store.facts.pop("sense",None)
    if "forms" in m: n.store.facts.pop("forms",None)
    if "words" in m: n.store.facts.pop("sayings",None)
    if "relate" in m: import moving; moving.RELATE=False
    if "blind" in m: # it has the language in which axioms are said, and no experience of which is true
        import axiom; axiom.believed=lambda s:({"1":1,"0":1,"2":1},{k:1 for k in axiom.KINDS}); axiom.BLIND=True; n.store.facts["axioms"]=dict(laws={},tries={},fewer=[1,1])
    if "axioms" in m: n.store.facts.pop("axioms",None)
    if "symmetry" in m: import axiom; axiom.WITHOUT+=(1,)
    if "veil" in m: import axiom; axiom.WITHOUT+=(2,)
    if "wider" in m: import axiom; axiom.WITHOUT+=(3,)
    if "kept" in m: import moving; moving.KEPT=False
    if "depths" in m: [n.store.facts.pop(k,None) for k in("depths","depths of tables")]
    if "parts" in m: import rough; rough.builds=lambda *a,**k:[] # it may not take a whole apart
if __name__=="__main__":
    w,a=sys.argv[1],sys.argv[2:]
    if w=="ask":
        import multiprocessing as mp; Q=world(a[2],a[3],int(a[4]) if len(a)>4 else 99999)
        Q=[dict(q,again=10*k) for k in range(int(os.environ.get("FIRST",0)),int(os.environ.get("FIRST",0))+int(os.environ.get("AGAIN",1))) for q in Q] # the same laws on other rows with other scatter
        for q in Q:
            if q["again"]: q["id"]+=f" again {q['again']}"
        with mp.get_context("fork").Pool(int(os.environ.get("JOBS",1))) as q: R=q.map(one,[(a[0],p,less) for p in Q],chunksize=1)
        json.dump(dict(tally=tally(R),R=R),open(a[1],"w"),default=float); print(a[0],*a[2:],tally(R),flush=True)
    if w=="live":
        os.makedirs(a[1],exist_ok=True); [shutil.copy(f"{a[0]}/{f}",a[1]) for f in(os.listdir(a[0]) if os.path.isdir(a[0]) else []) if os.path.isfile(f"{a[0]}/{f}")]
        Q=[q for z in a[4:] for q in world(z.split(":")[0],z.split(":")[1],int((z.split(":")+["99999"])[2]))]; Q=[Q[i] for i in np.random.default_rng(int(a[2])).permutation(len(Q))]; n=Neumann(a[1]); L=[]; slept=0.; last=-1
        for i,q in enumerate(Q):
            r=meet(n,q,True); L.append(r); print(i,{k:v for k,v in r.items() if k not in("e","text")},flush=True)
            rest=i-last>=max(8,(i+1)//10) # it sleeps when a tenth more has been lived
            if rest: last=i
            if a[3]=="sleep" and rest: t=time.process_time(); new,done=n.sleep(sec=20.,most=60.); t=time.process_time()-t; slept+=t; r["slept"]=t; print("  slept",round(t,1),new,[f for f,_ in done],flush=True)
            if a[3]=="mull" and rest: t=time.process_time(); V=n.reconsider(); t=time.process_time()-t; slept+=t; r["slept"]=t; r["anew"]=V; print("  reconsidered",round(t,2),len(V),flush=True)
            if a[3]=="sleep" and rest: r["anew"]=getattr(n,"seen_anew",[]); n.seen_anew=[]
            if i+1 in(16,32,64,128,256,512,1024) or i+1==len(Q):
                n.save(); k=f"{a[1]}/{i+1}"; os.makedirs(k,exist_ok=True); [shutil.copy(f"{a[1]}/{f}",k) for f in os.listdir(a[1]) if os.path.isfile(f"{a[1]}/{f}")]; json.dump(L,open(a[1]+"/life.json","w"),default=float)
        print(a[1],{v:tally([r for r in L if r["w"]==v]) for v in {r["w"] for r in L}},"slept",round(slept),flush=True)
