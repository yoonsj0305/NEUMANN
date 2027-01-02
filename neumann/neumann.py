"""NEUMANN 0.12.4: one thing that looks, understands, keeps what it understood, and uses it first next time.

    python3 neumann.py table  <file.csv> <answer> [condition]   a table: which law gives the answer; condition: a column that says which rows belong together
    python3 neumann.py record <file.csv> <time> [run]           a record in time: what drives each quantity; run: a column that tells one run from the next
    python3 neumann.py process <file.csv> <run>                 a process in whole numbers, step by step: what is done, when otherwise, and when it stops
    python3 neumann.py whole  water|gas|frame <seed>            a network or frame seen only from outside: what its parts obey, and what is wrong with its map
    python3 neumann.py rebuild <problem> <seconds> [seed]       a cheaper design that still does what is asked (hanoi, newyork, ten, ten2, power33, ...)
    python3 neumann.py rethink <problem> <seconds>              which demand makes it cost what it costs, and what a little more room there would save
    python3 neumann.py know | sleep                             what it knows; put what was learned into what is known

What it is given may differ, what it does with it does not: everything becomes quantities and an answer; one eye reads what acts together, one map says which curve it is, one store holds what proved itself."""
import sys,os,time,math,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H] if H not in sys.path else []
import store as store_
from relation import Store,understand,remember,rooted,fewrows,value,nmse,say,Look,fit,path
VERSION="0.12.4"; STRICT=True # a law has foretold so many records in a row
class Answer:
    """what was understood: it can be asked, it says how sure it is, what it cost, and whether it is a law or only a look"""
    def __init__(s,text,ask,miss,how,cpu,law,**more): s.text,s.ask,s.miss,s.how,s.cpu,s.law=text,ask,miss,how,cpu,law; s.__dict__.update(more)
    def __call__(s,*a): return s.ask(*a)
    unit="hidden rows missed by {:.1e} of their spread"
    def __str__(s): return f"{s.text}\n  {s.unit.format(s.miss)}, {'a law' if s.law else 'only a smooth look'}; {', '.join(s.how) or 'nothing recognised'}; {s.cpu:.2f} CPU s"
def leftover(X,e,seed=0):
    """is there anything in what is left over? a smooth look at most of it, judged on the rest"""
    o=np.random.default_rng(seed).permutation(len(e)); h=max(4,len(e)//5); return Look(X[o[h:]],e[o[h:]],X[o[:h]],e[o[:h]],mixed=bool((X<=0).any()),seed=seed)
def parted(X,Y,between,beyond):
    """between the rows one answer, beyond them another: the farther from everything that was seen, the more the second has to say"""
    from scipy.spatial import cKDTree; m,z=X.mean(0),X.std(0)+1e-300; T=cKDTree((X-m)/z); r=float(np.quantile(T.query((X-m)/z,2)[0][:,1],.8))+1e-9; lo,hi=Y.min(),Y.max(); R=hi-lo
    def f(Z): Z=np.asarray(Z,float).reshape(len(Z),-1); w=1/(1+(T.query((Z-m)/z)[0]/(2*r))**4); return w*np.clip(between(Z),lo-.3*R,hi+.3*R)+(1-w)*np.clip(np.nan_to_num(beyond(Z),nan=Y.mean()),lo-2*R,hi+2*R)
    return f
def crossed(make,X,Y,k=5):
    """share of the spread missed on rows left out, a fifth at a time"""
    o=np.random.default_rng(0).permutation(len(Y))%k; p=np.empty(len(Y))
    for f in range(k): p[o==f]=make(np.flatnonzero(o!=f))(X[o==f])
    return nmse(p,Y) if np.all(np.isfinite(p)) else 9e9
def spoken(A): return [(getattr(a,"raw",None) or {}).get("e") for a in A.values()]
class Neumann:
    def __init__(s,home=None,dreams=2):
        """home: the folder of what is known (None: the one it grew up with; '': nothing, and nothing is written)"""
        s.open=[]; s.home=store_.HOME if home is None else home; s.store=Store(s.home+"/store.json",dreams,s.home+"/map.npz") if s.home else Store(None,dreams,store_.HOME+"/map.npz" if os.path.exists(store_.HOME+"/map.npz") else None)
        f=s.home+"/open.npz"
        if s.home and os.path.exists(f): z=np.load(f); s.open=[dict(q,X=z[f"X{i}"],Y=z[f"Y{i}"]) for i,q in enumerate(json.loads(str(z["what"])))]
    # ---- a table
    def see(s,X,Y,names=None,group=None,sec=20.,frm="a table",keep=True,seed=0,log=None,exact=1e-12,bends=None,of=None):
        """quantities and an answer, perhaps under conditions that nobody measured"""
        from rough import overlaid; overlaid.depth=None
        t0=time.process_time(); X=np.asarray(X,float); X=X[:,None] if X.ndim==1 else X; Y=np.asarray(Y,float); names=list(names or [f"q{j+1}" for j in range(X.shape[1])])
        if group is None and 15<=len(Y)<200 and np.std(Y)>0: # few rows: may they be told as all laws that are known are told?
            from axiom import of_few,search_pays; z=of_few(X,Y,s.store,crossed,log)
            if z and (z[2] or z[0]<.05 and not search_pays(s.store)): overlaid.depth=dict(wide=0,spent=[time.process_time()-t0]+[0.]*4,scatter=math.sqrt(z[3])*np.std(Y),one=None); return Answer(say(z[1],names)+("" if z[2] else " (the best of what was asked; not sure)"),lambda Z,e=z[1]:value(np.asarray(Z,float).reshape(len(Z),-1),e),z[0],[f"read from {len(Y)} rows: it foretells those it has not seen as well as it tells the others" if z[2] else f"read from {len(Y)} rows"],time.process_time()-t0,z[2],raw=dict(e=z[1]))
        if group is not None or len(Y)<200 and X.shape[1]==1:
            from several import several; g=np.unique(np.zeros(len(Y),int) if group is None else np.asarray(group),return_inverse=True)[1]; r=several(X[:,0],Y,g,int(g.max())+1,s.store,sec=min(sec,8.),seed=seed,log=log,names=(names[0],"condition"))
            return Answer(r["text"] or "a smooth look, one for each condition",lambda x,c=None:r["predict"](np.asarray(x,float).ravel(),np.zeros(len(np.atleast_1d(x)),int) if c is None else np.asarray(c)),float(r["hidden"]) if r.get("hidden") is not None else float("nan"),[f"laws have {1-r['trust']['inside'][0]:.0%} of the say between the rows, {1-r['trust']['beyond'][0]:.0%} beyond them"],r["cpu"],bool(r["laws"]),differ=r["differ"],raw=r)
        ask=lambda e:(lambda Z:value(np.asarray(Z,float).reshape(len(Z),-1),e)); few=len(Y)<200; K=fewrows(X,Y,names,s.store) if few else []; cv=None; plain_=(9.,None)
        if few and len(Y)>=15 and X.shape[1]>1 and np.std(Y)>0:
            from rough import plain; plain_=plain(X,Y); K=[k for k in K if k[0]<(1+20/len(Y))*plain_[0]] # what is known has to do better than the plainest thing the rows could be saying
        if K and K[0][0]<.25: # few rows: what is known comes first, if it foretells hidden rows better than a smooth look does; and only what it leaves unexplained is looked at
            v,e,L=K[0]; E=Y-value(X,e); cv=crossed(lambda a:leftover(X[a],Y[a],seed),X,Y); left=crossed(lambda a:leftover(X[a],E[a],seed),X,E) if v<.7*cv else 0.
            if left>.8: L["held"]+=keep; return Answer(say(e,names),ask(e),v,[f"known from {L['seen'][0]}: only its scales were open, and it leaves nothing but scatter"],time.process_time()-t0,True,raw=dict(e=e))
        try: r=understand(X,Y,names,s.store,sec=sec,seed=seed,log=log,exact=exact,bends=bends,noise=1e-7 if bends else 1e-12)
        except (np.linalg.LinAlgError,ValueError,ZeroDivisionError,FloatingPointError) as q: r=dict(e=None,text=None,hidden=9e9,exact=False,how=[(f"gave up looking for a law ({q!r:.60})",)],look=None,led=[]) # a table that breaks the reading is still answered with a look
        law=bool(r["exact"]); r["how"]=list(r["how"])
        if law and " F" in r["e"] and path(X): law=False; r["how"].append(("the rows are a mere path, and across it this may be anything",))
        if keep and overlaid.depth and overlaid.depth.get("after") and "axioms" in s.store.facts: from axiom import came_true; s.store.facts["axioms"]["last"]=("",time.process_time()-t0); came_true(s.store,law and overlaid.depth.get("better",True),"search after it")
        if keep and overlaid.depth and not overlaid.depth.get("one") and not overlaid.depth.get("enough"): from moving import deeper; deeper(s.store,[overlaid.depth],law,"depths of tables")
        if law and keep:
            for L in [l for D in s.store.laws.values() for l in D if l["on"] and sorted(l.get("names",[]))==sorted(names) and l.get("of")==of]: # called the same, but does it say the same?
                i=[L["names"].index(v) for v in names]; m=[names.index(v) for v in L["names"]]; old=" ".join(f"x{m[int(t[1:])]}" if t[0]=="x" and t[1:].isdigit() else t for t in L["e"].split()); off=nmse(value(X,old),Y) if np.all(np.isfinite(value(X,old))) else 9.
                if off<=max(1e-6,3*r["hidden"]): continue
                if L["pattern"] is not None and not r.get("rough"): # perhaps only in other units
                    q=fewrows(X[:120],Y[:120],names,s.store,1,[L])
                    if q and q[0][0]<=1e-6: continue
                if "lo" in L: # where the old law was found, does the new one say the same? Then it was not wrong but narrow: it keeps its place there, and nowhere else
                    lo,hi=np.array(L["lo"])[i],np.array(L["hi"])[i]; Z=np.random.default_rng(0).uniform(lo,hi,(600,len(names))); p,q=value(Z,old),value(Z,r["e"]); near=nmse(q,p) if np.all(np.isfinite(p))and np.all(np.isfinite(q)) else 9.; wide=bool(np.any(X.min(0)<lo-.1*(hi-lo)) or np.any(X.max(0)>hi+.1*(hi-lo)))
                    if near<max(3*L.get("scatter",0.),1e-3) and wide: L["only"]=True; L["wider"]=r["e"]; r["how"].append((f"the law from {L['seen'][0]} is this one where it was seen, and only there",)); continue
                L["failed"]+=1; L["on"]=L["failed"]<=L["held"]; r["how"].append((f"it contradicts what was known from {L['seen'][0]}",))
            if r.get("rough"): r["root"]=rooted(X,Y,r["e"])
            K_=remember(r,X,names,s.store,frm)
            [L.update(of=of) for L in K_ if isinstance(L,dict) and "names" in L and "of" not in L]
            from sayings import heard; from met import trace; " F" in r["e"] or (heard(s.store,[r["e"]],frm,table=X.shape[1],X=X,one=None if (overlaid.depth or {}).get("inner") else (overlaid.depth or {}).get("one")),(overlaid.depth or {}).get("inner") and s.store.facts["axioms"].setdefault("inner",{}).update({frm:overlaid.depth["inner"]}),trace(s.store,frm,X,Y,np.sqrt(np.mean((value(X,r["e"])-Y)**2)),r["e"]) if r.get("rough") else None)
            if r.get("rough"): [L.update(scatter=float(r["hidden"])) for L in K_ if isinstance(L,dict)]
        if law and keep: from axiom import ponder; ponder(s.store)
        if law and r.get("rough"): return Answer(r["text"],ask(r["e"]),r["hidden"],["read through scatter: its numbers are known no better than that, and what it leaves tells nothing more"]+[h[0] for h in r["how"][1:]],time.process_time()-t0,True,raw=r)
        if law: return Answer(r["text"],ask(r["e"]),r["hidden"],[h[0] for h in r["how"]],time.process_time()-t0,True,raw=r)
        if keep and not few and sum(q.get("kind")!="record" for q in s.open)<60 and not any(q["frm"]==frm for q in s.open): i=np.random.default_rng(0).permutation(len(Y))[:1200]; s.open.append(dict(frm=frm,names=names,X=X[i],Y=Y[i],tried=1,words=len(s.store.facts.get("sayings",[])))) # not understood: a question to come back to
        from met import trace
        if keep and not few and getattr(overlaid,'depth',None): trace(s.store,frm,X,Y,overlaid.depth['scatter'],None)
        G=leftover(X,Y,seed) if few or r["look"] is None else r["look"]; K=K or fewrows(X,Y,names,s.store); O=[((cv or crossed(lambda a:leftover(X[a],Y[a],seed),X,Y)) if few else G.v,"no law found: a smooth look at "+", ".join(names),lambda Z:G(np.asarray(Z,float).reshape(len(Z),-1)),[],False)]
        if plain_[1]: O.append((plain_[0],say(plain_[1],names)+" (the plainest that the few rows allow)",ask(plain_[1]),["read from few rows"],False))
        if r["e"]: O.append((crossed(lambda a:ask(fit(X[a],Y[a],r["e"],100)[1]),X,Y) if few else r["hidden"],r["text"],ask(r["e"]),[h[0] for h in r["how"]],False))
        if r["e"] and not few and r["hidden"]<.9: # a formula that is nearly right, and a smooth look at what it leaves: between the rows the look corrects it, beyond them the formula goes on alone
            E=Y-value(X,r["e"]); 
            if np.all(np.isfinite(E)): rest=leftover(X,E,seed); O.append((.9*r["hidden"]*min(rest.v,1.),r["text"]+" and a smooth look at what it leaves",lambda Z:ask(r["e"])(Z)+rest(np.asarray(Z,float).reshape(len(Z),-1)),[h[0] for h in r["how"]],False))
        if K and K[0][0]<.25: v,e,L=K[0]; E=Y-value(X,e); rest=leftover(X,E,seed); left=crossed(lambda a:leftover(X[a],E[a],seed),X,E) if few else rest.v; more=left<.8; O.append((v*min(left,1.),say(e,names)+(" and a smooth look at what it leaves" if more else ""),(lambda Z:ask(e)(Z)+rest(np.asarray(Z,float).reshape(len(Z),-1))) if more else ask(e),[f"known from {L['seen'][0]}: only its scales were open"],not more))
        m,text,f,how,law=min(O,key=lambda o:o[0])
        F=next((o for o in O[1:2] if r["e"] and o[0]<.5),None) # a formula that is nearly right goes on beyond the rows, where a look knows nothing
        if not law: text=text if F is None or F[1] in text else f"{text}; beyond the rows {F[1]}"; f=parted(X,Y,f,F[2] if F else f)
        return Answer(text,f,m,how,time.process_time()-t0,law,raw=r)
    # ---- a record in time
    def record(s,t,Z,names=None,run=None,sec=20.,frm="a record",log=None,keep=True,known=(),held=(),full=False):
        """what drives each quantity -> {name: Answer}, share of the record not retold. A clean record is first read at a glance, from the change itself; what is not plain at once is read from what the change adds up to, which stands scatter too. Only a law that says itself as laws do, and retells the record, is one"""
        from moving import moving,sure,formulas,unsure,oddly,tells; from sayings import heard,learned
        t,Z=np.asarray(t,float),np.asarray(Z,float); names=list(names or [f"z{j+1}" for j in range(Z.shape[1])]); run=np.zeros(len(t),int) if run is None else np.unique(run,return_inverse=True)[1]; R=[(lambda i:i[np.argsort(t[i])])(np.flatnonzero(run==g)) for g in range(run.max()+1)]
        def shaky(z): # numbers with scatter grow when they are subtracted from each other again and again; smooth ones shrink
            a,b=np.std(np.diff(z,5,axis=0),0),np.std(np.diff(z,6,axis=0),0); return np.any((b>1.5*a)&(b/30>1e-6*(np.std(z,0)+1e-300)))
        rough=shaky(Z[R[0]]); T=learned(s.store,True); plainly=lambda A:oddly(spoken(A),T)<=max(12.,1.2*T.odd); first=None
        if not rough:
            first=s.glance(t,Z,names,R,1.5,frm,log,keep=False)
            if first[1]<1e-10 and all(a.law for a in first[0].values()) and plainly(first[0]): keep and heard(s.store,spoken(first[0]),frm,X=Z); return first
        r=moving([(t[i],Z[i]) for i in R],s.store,sec=sec,log=log,floor=0. if rough else 1e-3,known=known,held=held,full=full) if min(map(len,R))>40 else None; ok=r is not None and sure(r)
        if not ok and not rough:
            A,e=s.glance(t,Z,names,R,sec,frm,log,keep=keep)
            if e<1e-9 and all(a.law for a in A.values()) and (plainly(A) or any(" F" in e_ for e_ in spoken(A) if e_) or oddly(spoken(A),T)<45 and max(a.miss for a in A.values())<1e-16): # what is said oddly has to be right to many more places
                 keep and heard(s.store,spoken(A),frm,X=Z); return A,e
            [setattr(a,"law",False) for a in A.values()]
            if r is None or not tells(r) or r["odd"]>20: return A,e
        if r is None: raise ValueError("too few numbers to say anything")
        e=formulas(r); A={}; w=[] if ok else [unsure(r)]; ask=lambda e:lambda z:value(np.asarray(z,float).reshape(len(z),-1),e); why=dict(words="no law that I can say retells it",scatter="the laws that retell it differ by less than the scatter",elsewhere="other laws retell this record as well and part elsewhere",nothing="other laws retell this record as well")
        for j,n in enumerate(names): A[n]=Answer(say(e[j],names),ask(e[j]),r["chi"],["put to work from the start of every stretch it retells the record "+("up to its scatter" if rough else f"to {r['sharp']:.0e} of its spread")]+[why[u["why"]]+("" if u["start"] is None else "; a record that starts at "+", ".join(f"{m}={v:.3g}" for m,v in zip(names,u["start"]))+" would tell") for u in w],r["cpu"]/len(names),ok,unit="retold to {:.2f} scatters squared for each number written down",raw=dict(r,e=e[j]),wanted=w[0] if w else None)
        if ok and keep: heard(s.store,e,frm,X=Z)
        if not ok and keep and len(s.open)<24: s.open[:]=[q for q in s.open if q["frm"]!=frm]+[dict(frm=frm,kind="record",names=names,X=np.c_[np.concatenate([np.full(len(i),float(k)) for k,i in enumerate(R)]),np.concatenate([t[i] for i in R]),np.concatenate([Z[i] for i in R])],Y=np.zeros(1),tried=1,words=len(s.store.facts.get("sayings",[])))] # a question to come back to, when more has been heard
        return A,max(r["chi"]-1,0.) if rough else r["sharp"]**2
    def explore(s,lab,start,names=None,most=4,sec=20.,frm="a system",keep=True,log=None,proof=2,known=()):
        """a system that can be asked: lab(start) gives a record (times, numbers) from any start. The next record begins where the laws still in the race part the most. proof: a law is believed only when it has foretold so many records that it had not seen; one that fails is remembered as refuted -> ({name: Answer}, starts asked)"""
        from moving import unsure,foretold,settled,formulas,sure,each,tells,states,deeper; from sayings import heard; from terms import bare; part=[]; shape=lambda c:sorted(bare(t) for t,_ in c); T,Z,G,asked=[],[],[],[]; u=np.asarray(start,float); A=None; race=known; no=[]; R_=[]; held=lost=0; g=np.random.default_rng(0)
        def say_(r,ok,how):
            for a,e in zip(A.values(),formulas(r)): a.raw=dict(r,e=e); a.text=say(e,list(A)); a.ask=(lambda e:lambda z:value(np.asarray(z,float).reshape(len(z),-1),e))(e); a.miss=r["chi"]; a.law=ok; a.wanted=None; a.how=how
        old=None
        for k in range(most):
            q=lab(u)
            if q is None and k and k<most-1: q=lab(np.median(Z[0],0)*(1+.3*g.normal(size=len(u)))) # it cannot begin there
            if q is None: break
            q=(np.asarray(q[0],float),np.asarray(q[1],float)); T.append(q[0]); Z.append(q[1]); G.append(np.full(len(q[0]),k)); asked.append(u); one=A and list(A.values())[0]; raw=(one.raw or {}) if one else {}; again=True
            if raw.get("G") is not None and raw["chi"]<9: # does what was read so far foretell it?
                c=foretold(raw,q)/max(1.,raw["chi"]) if tells(raw) else 9.; part=[shape(raw["c"][j]) if ok or c<1.5 and j<len(part) and part[j]==shape(raw["c"][j]) else None for j,ok in enumerate(each(raw,q))]
                if log: log(f"  the new record is foretold to {c:.2f}")
                if tells(raw):
                    r=settled(raw,[(t,z) for t,z in zip(T,Z)]); ok=sure(r); held=held+1 if c<1.5 else 0; again=not ok and not(tells(r) and k==most-1) # numbers that were a little off are not a law that fails: settled on all records, does it tell them all?
                    if not again: say_(r,ok,[f"it has foretold {held} record{'s' if held>1 else ''} that it had not seen"] if held else ["its numbers had to be settled again on a record that it had not seen"])
                    elif c>=1.5: no+=[raw["race"][0]] if raw.get("race") else []; old=raw
            if again: held=0 if STRICT else held; A,_=s.record(np.concatenate(T),np.concatenate(Z),names,run=np.concatenate(G),sec=sec,frm=frm,log=log,keep=False,known=race,held=[j for j,p in enumerate(part) if p] if race else ()); R_+=[a.raw for a in list(A.values())[:1] if "spent" in (a.raw or {})]
            one=list(A.values())[0]; raw=one.raw or {}; race=raw.get("race",()); now=all(a.law for a in A.values())
            if now and (held>=proof or "race" not in raw):
                if "race" not in raw or all(z[0]!="several" for z in states(raw)): break # one more record only where one could tell more
            w=not raw.get("states") and getattr(one,"wanted",None) or (unsure(raw) if raw.get("G") is not None else None)
            lost+=bool(w) and w["why"]=="words"
            if not w or w["start"] is None or lost>1: break # words are missing: more records of the same do not bring them
            if log: log(f"  {'to be sure' if now else 'still '+w['why']}: ask from {w['start']}")
            u=w["start"]
        if old and not("chi" in raw and tells(raw)): say_(old,False,["it tells every record but one that was asked for later, and nothing else tells that one either"]); held=0
        if A and proof and (held<proof if STRICT else not held) and "race" in raw: [(setattr(a,"law",False),a.how.append(f"it has foretold {held} of the {proof} records in a row that it has to")) for a in A.values()]
        K=states(raw) if A and raw.get("G") is not None and tells(raw) else None
        if K:
            for a,(z,p,e),n in zip(A.values(),K,A): # a law is a law only where nothing else could be
                a.state,a.chance=z,1-p
                if z!="law": a.law=False; a.how.append(f"at every moment it is what the others make of it{': '+say(e,list(A)) if e else ''}; how fast it follows cannot be read from such records" if z=="follows" else f"something like {say(e,list(A))} could stand in it as well without having shown (chance {p:.0%})")
            if any(z!="law" for z,_,_ in K): part=[shape(c) if a.state=="law" and (held or j<len(part) and part[j]==shape(c)) else None for j,(a,c) in enumerate(zip(A.values(),raw["c"]))]
        if A and keep and all(a.law for a in A.values()) and (held or not proof): heard(s.store,spoken(A),frm,no,X=np.concatenate(Z))
        elif A and T:
            raw=list(A.values())[0].raw or {}; known=[p is not None and "c" in raw and shape(raw["c"][j])==p for j,p in enumerate(part)] or [False]*len(A) # of some quantities the law may be known, though not of all
            for a,k in zip(A.values(),known): a.known=k
            if keep and any(known): heard(s.store,[e if k else None for e,k in zip(spoken(A),known)],frm,X=np.concatenate(Z))
            if keep: s.wonder(T,Z,G,A,names,frm,len(no))
        if A and keep: deeper(s.store,R_,all(a.law for a in A.values()) or any(getattr(a,"known",False) for a in A.values()))
        return A,asked
    def what_if(s,A,start,t,by):
        """laws that were found, asked what was never tried: by {number of a term (foresee.parts): factor} -> what moves, how far, when, and in which order the news goes round"""
        from foresee import ripple; return ripple(spoken(A),start,np.asarray(t,float),by)
    def aim(s,A,start,t,goal,most=8):
        """backwards from what is wanted (goal(path) is nought where it is met): which one term, changed by how much or taken away, would bring it about, and what else it would move"""
        from foresee import aim; return aim(spoken(A),start,np.asarray(t,float),goal,most)
    def wonder(s,T,Z,G,A,names,frm,refuted=0):
        """what was not understood is a question to come back to, with what it was lacking: words (all that can be said was tried and nothing tells it), time (it was still searching), refuted (what told the first records did not foretell the next), or records: elsewhere, scatter, nothing (rivals tell all that was seen equally well)"""
        from sense import feel; one=list(A.values())[0]; why=(getattr(one,"wanted",None) or {}).get("why","words"); why="time" if why=="words" and (one.raw or {}).get("late") else "refuted" if why=="words" and refuted else why; s.open[:]=[q for q in s.open if q["frm"]!=frm]+[dict(frm=frm,kind="record",names=list(names or A),X=np.c_[np.concatenate(G).astype(float),np.concatenate(T),np.concatenate(Z)],Y=np.zeros(1),tried=1,why=why,words=len(s.store.facts.get("sayings",[])),had=sorted(feel(s.store).first(len(A))),knew=[[list(map(list,c)) for c in one.raw["c"]],[j for j,a in enumerate(A.values()) if getattr(a,"known",False)]] if (one.raw or {}).get("c") else None)]; s.open[:]=s.open[-40:]
    def glance(s,t,Z,names,R,sec,frm,log,keep=True):
        """a clean record: the change is read from it like any table, and what was found is put to work again from the start of every run"""
        from scipy.interpolate import make_interp_spline; from scipy.integrate import solve_ivp; Q=[];D=[]
        for i in R: k=make_interp_spline(t[i],Z[i],k=7).derivative(); m=slice(6,len(i)-6); Q.append(Z[i][m]); D.append(k(t[i][m]))
        Q,D=np.concatenate(Q),np.concatenate(D); o=np.random.default_rng(0).permutation(len(Q))[:3000]; own=list(range(len(names))); same=[]
        while len(own)>1: # does a sum of the quantities never change in this record? then one of them tells nothing of its own, and what holds for another sum cannot be known from here
            z=np.abs(Q[:,own]).max(0)+1e-300; u,v=np.linalg.svd(np.c_[np.ones(len(o)),Q[o][:,own]/z],full_matrices=False)[1:]
            if u[-1]>1e-9*u[0]: break
            w=v[-1][1:]/z; k=int(np.flatnonzero(np.abs(w*z)>1e-6*np.abs(w*z).max())[-1]); w=w/w[k]; same.append(" + ".join(("" if abs(q-1)<1e-6 else f"{q:.4g}·")+names[i] for i,q in zip(own,w) if abs(q)>1e-6)+f" = {float(np.median(Q[:,own]@w)):.4g}"); own.pop(k)
        ask=lambda a:lambda z:a(np.asarray(z,float)[:,own]); A={}
        for j,n in enumerate(names): a=s.see(Q[o][:,own],D[o,j],[names[i] for i in own],sec=sec,frm=f"{frm}: change of {n}",log=log,exact=1e-10,bends=True,of=f"{frm}: change of {n}",keep=keep); a.ask=ask(a.ask); a.how=list(a.how)+[f"known only where {q}, which never changed here" for q in same]; a.same=same; A[n]=a
        e=[]; asked=0
        def f(t_,z):
            nonlocal asked; asked+=1
            if asked>20000: raise OverflowError # runs away: it does not retell the record
            return np.array([float(A[n](z[None])[0]) for n in names])
        for i in R[:8]:
            asked=0
            try: r=solve_ivp(f,(t[i[0]],t[i[-1]]),Z[i[0]],t_eval=t[i],rtol=1e-9,atol=1e-10,max_step=np.ptp(t[i])/50); e.append(np.mean((r.y.T-Z[i])**2,0)/np.var(Z[i],0) if r.success and r.y.shape[1]==len(i) else np.ones(len(names)))
            except (OverflowError,ValueError): e.append(np.ones(len(names)))
        e=float(np.mean(e))
        if e>1e-6: [(setattr(a,"law",False),a.how.append("put to work it does not retell the record")) for a in A.values()]
        return A,e
    # ---- a process in steps
    def process(s,runs,names,frm="a process",keep=True):
        """what is done at each step, read from a few small runs (states in whole numbers, one after another, up to where it stopped): first what is known, perhaps with another operation in the same places, then learning -> a Process that can be run on any numbers, or None"""
        from steps import recognise,learn,again,kept; K=s.store.facts.setdefault("processes",[]); p=recognise(runs,names,[again(z["p"]) for z in sorted(K,key=lambda z:-z["held"])]); 
        if p is None:
            p=learn(runs,names)
            if p and keep: K.append(dict(p=kept(p),seen=frm,held=1))
        elif keep: [z.update(held=z["held"]+1) for z in K if ", ".join(z["p"]["names"])==p.how.split("process of ")[-1].split(", where")[0]]
        return p
    # ---- a whole
    def whole(s,case,frm="a whole",seed=0,log=print):
        """seen from outside: what its parts obey; first what is known, then learning anew; and what has to be wrong with the map"""
        from doubt import meet,formula; ok=meet(case,s.store,frm,seed,log); m,f,th,tc=case.law; z=case.s; e=formula(f,th,np.r_[z.f1,np.exp(np.log(z.X).mean(0))]); return Answer(say(e,["f"]+z.names),lambda Z:value(np.asarray(Z,float),e),m,[case.how]+[f"not as on the map: {q[0]} ({float(q[1] if len(q)<3 else q[3]):.3g})" for q in case.told],case.cpu,ok,told=case.told,unit="instruments missed by {:.2f} times their noise")
    def changes(s,kind="frame",log=print):
        """what one change to a whole does to the rest of it: known, or found out by asking small wholes; tried here before it is relied on"""
        from law import trust; from kinds import small_frame,small_net; return trust(small_frame if kind=="frame" else lambda r:small_net(r,1.),s.store,"small "+kind+"s",log)
    def rebuild(s,W,sec=10.,seed=0,relax=None):
        """a cheaper design that still does all that is asked (relax: also when any one part fails), with the law of changes and the habits it has learned"""
        from invent import begin,Draft,rebuild,trusty,Taste; import mind; L=s.changes("frame" if W.w.kind=="frame" else "net",log=lambda *a:None); mind.LAW=L; T=[Taste.load(f"{store_.HOME}/habit_{k}.npz") for k in("frame","net")]; D=begin(W) if W.w.kind!="grid" else Draft(W,W.z0); g=np.random.default_rng(seed); return D,(rebuild(D,T,g,sec,shake=60) if relax is None else trusty(D,"both",g,sec,relax,T))
    def rethink(s,W,sec=5.,seed=1):
        """which demand makes the design cost what it costs, and what a little more room there would save"""
        from invent import rethink,Taste; import mind; mind.LAW=s.changes("frame" if W.w.kind=="frame" else "net",log=lambda *a:None); return rethink(W,[Taste.load(f"{store_.HOME}/habit_{k}.npz") for k in("frame","net")],np.random.default_rng(seed),sec)
    # ---- what it knows
    def know(s):
        S=s.store; L=[l for D in S.laws.values() for l in D]; o=[f"{len(S.bank.e)} curves on the map, {len(S.curves)} of them used or learned ({sum('known' in c for c in S.curves.values())} without a formula); {len(L)} laws; facts: {', '.join(k for k in S.facts if k not in('dreamt','processes'))}; {len(S.facts.get('processes',[]))} processes; {len(s.open)} questions still open"]
        for c in sorted(S.curves.values(),key=lambda c:-c["held"])[:8]: o.append(f"  curve held {c['held']:3d} times: {say(c['e'],['x'])[:60]:60s} first in {c['seen'][0]}")
        for l in sorted(L,key=lambda l:-l["held"])[:8]: o.append(f"  law   held {l['held']:3d} times: {say(l['e'],l.get('names') or [f'x{j}' for j in range(len(l['size']))])[:60]:60s} first in {l['seen'][0]}")
        from axiom import creed; return "\n".join(o+creed(S))
    def beneath(s,T,Z,names,sec=20.,log=None):
        """records that no law of what was measured can tell: is something moving beneath that nobody measured? What is supposed has to foretell the last record, which it does not see -> Answer about each measured quantity and the unseen one, or None"""
        from moving import unseen
        if len(T)<2 or len(names)>3: return None
        u=unseen(list(zip(T,Z)),s.store,sec,log)
        if u is None: return None
        n=list(names)+[f"what is beneath {names[u['j']]}"]; how=[f"nobody measured it: it is {'the share by which '+names[u['j']]+' changes' if u['share'] else 'the change of '+names[u['j']]}, and with it a record that was kept aside is foretold to {u['misses']:.2f} scatters squared"]
        return {k:Answer(say(e,n),(lambda e:lambda z:value(np.asarray(z,float).reshape(len(z),-1),e))(e),u["misses"],how,u["r"]["cpu"]/len(n),False,raw=dict(u["r"],e=e)) for k,e in zip(n,u["laws"])}
    def again(s,least=.1):
        """open records worth another look: they lacked words (not records: more words do not tell what was not seen), and much of what would be tried first now has not been tried on them"""
        from sense import feel; F={}; o=[]
        for q in s.open:
            if q.get("kind")!="record" or q.get("why","words") not in("words","time","refuted") or q["words"]==len(s.store.facts.get("sayings",[])): continue
            d=len(q["names"]); now=F.setdefault(d,feel(s.store).first(d)); new=len(now-set(q.get("had",())))/len(now)
            if new>=least or q.get("why")=="time" and q["tried"]<2: o.append((new,q))
        return [q for _,q in sorted(o,key=lambda z:-z[0])]
    def reconsider(s,sec=3.,full=False):
        """what was thought of earlier rows, in the light of what is known now. A thought that its own rows contradict is given up and the rows are read anew; and whatever had leaned on it is read anew without it -> [(where, what was thought, what is thought now)]"""
        from met import reread,forget,forms; from sayings import heard; from rough import left,overlaid; from axiom import believed,ponder,again,said_at,came_true,again_pays,MOST; o=[]; anew=[]; T={z["frm"]:z for z in s.store.facts.get("traces",[])}; fell=set(); S=s.store.facts.get("sayings",[])
        def drop(z,but=()): # it is no longer believed, nor is what only it had taught
            forget(s.store,z["frm"],but); S[:]=[v for v in S if v["seen"]!=z["frm"]]
            for D in s.store.laws.values():
                for L in D:
                    if z["frm"] in L["seen"][:1] and L["on"]: L["on"]=False
        def take(z,e,X,one=None): was=z["e"]; z.update(e=e,was=(z.get("was") or [])+[was]); heard(s.store,[e],z["frm"],table=X.shape[1],X=X,one=one); s.store.facts.get("axioms",dict(laws={}))["laws"].pop(z["frm"]+"|0",None); ponder(s.store); o.append((z["frm"],was,e))
        for z,e,f in reread(s.store):
            X=np.array(z["X"]); q=next((q for q in s.open if q["frm"]==z["frm"]),None)
            if z["e"] is None: # it was open: now all its rows are asked
                if q is None or e is None: continue
                f,e=fit(q["X"],q["Y"],e,80); p=value(q["X"],e)
                if np.mean((p-q["Y"])**2)<1.35*z["sg"]**2 and left(q["X"],q["Y"],e)<.045: s.open[:]=[v for v in s.open if v is not q]; take(z,e,q["X"])
            elif e: drop(z,[k for k,_,_ in forms(e,[1.]*X.shape[1])]); take(z,e,X) # said better now
            else: fell.add(z["frm"]); anew.append(z); drop(z)
        W,K=believed(s.store) # and what was said at length, or not at all: can it be said plainly with what is known now?
        k=str(sorted(map(str,K)))+str(sorted(W)); L=[]
        for z in list(T.values()) if sum(W.values())>=20 else []:
            q=next((q for q in s.open if q["frm"]==z["frm"]),None) if z["e"] is None else z
            if z.get("asked")==k or z["frm"] in fell or q is None: continue
            X,Y=np.array(q["X"]),np.array(q["Y"]); was=said_at(X,Y,z["e"],z["sg"]) if z["e"] else np.inf; more=was-.5*min(MOST,len(Y))-3.*(X.shape[1]+4)
            if X.shape[1]<7 and more>0: L.append((more if z["e"] else 30.,len(L),z,q,X,Y,was))
        for _,_,z,q,X,Y,was in sorted(L,key=lambda v:(-v[0],v[1])): # the longest first
            if not (full or again_pays(s.store)): break # it hardly ever changes anything
            z["asked"]=k; t_=time.process_time(); r=again(X,Y,z["sg"],s.store); yes=r is not None and r[0]<was-3; s.store.facts["axioms"]["last"]=("",time.process_time()-t_); came_true(s.store,yes,"what was known, said again")
            if not yes: continue
            if z["e"]: drop(z)
            else: s.open[:]=[v for v in s.open if v is not q]
            take(z,r[1],X,None if isinstance(r[2],str) else r[2])
        while anew: # and who had it from there?
            z=anew.pop(); X,Y=np.array(z["X"]),np.array(z["Y"])
            for v in T.values():
                if z["frm"] in fell and v["e"] and v["frm"] not in fell and z["frm"] in v.get("by",[]): fell.add(v["frm"]); anew.insert(0,v); drop(v)
            z["by"]=[]; R=overlaid(X,Y,s.store,sec)
            if R and R[0][2]<.045: z["met"]=len(s.store.facts.get("forms",{})); take(z,R[0][1],X)
            else: o.append((z["frm"],z["e"],None)); z.update(e=None,was=(z.get("was") or [])+[z["e"]],met=0)
        return o
    def which(s,offers,look=12):
        """which of these to study next? offers: {name: (times, numbers)}, one record of each. It skims some of them and takes the one it expects most from: how likely is it that something this well told at first glance, of so many quantities, will be understood (its own life says), and is there anything new in it (what is told at once is made of what it knows) -> name"""
        from moving import moving,tells; F=s.store.facts; done=F.setdefault("tries",[]); S=s.skimmed=getattr(s,"skimmed",{}); now=len(F.get("sayings",[])); g=np.random.default_rng(len(offers))
        new=[k for k in offers if k not in S or now>1.5*S[k][3]+4]; [new.remove(k) for k in list(new) if len(new)>look and g.random()<1-look/len(new)]
        for k in new:
            r=moving([offers[k]],s.store,sec=5.,skim=True); S[k]=(offers[k][1].shape[1],float(np.log10(max(r["chi"],.5))),tells(r),now)
        def hope(k):
            d,c,told_,_=S[k]; w=[(math.exp(-(d-a)**2/2-(c-b)**2),z) for a,b,z in done]; return (.5+sum(q*z for q,z in w))/(1+sum(q for q,_ in w))*(.3 if told_ else 1.)
        return max([k for k in offers if k in S],key=hope)
    def sleep(s,sec=20.,most=300.,learn=True,retry=True):
        """between problems, one thing leads to the next: what was learned is put into what is known; words without a formula look for the law they obey and for one another; then the questions that stayed open are looked at again, with whatever is new. As long as something new comes of it, it goes round again -> (what is new, what is understood now)"""
        from sense import taught,feel; from sayings import heard; from moving import foretold,settled,states,tells; t0=time.process_time(); new=[]; done=[]; first=True
        while time.process_time()-t0<most:
            n=s.store.sleep(); got=[f"{n} new curves on the map"] if n else []
            for k,c in list(s.store.curves.items()):
                if "known" in c and not c.get("rule") and not c.get("thought"): 
                    c["thought"]=True; z=s.store.rule(k)
                    if z: got.append(f"the word first met in {c['seen'][0]} obeys a law of its own, {'its slope' if c['rule']['order']==1 else 'its bend' if c['rule']['order']==2 else 'the change of its bend'} = {z[0]}: known from {z[1][0]:.3g} to {z[1][1]:.3g}, seen from {c['rule']['seen'][0]:.3g} to {c['rule']['seen'][1]:.3g}")
            m=s.store.merge(); got+=[f"{m} words said by others"] if m else []
            if not got and not first: break
            V=s.reconsider(); got+=[f"{len(V)} things seen before are seen otherwise now: {', '.join(v[0] for v in V[:6])}"] if V else []; s.seen_anew=getattr(s,"seen_anew",[])+V
            z=taught(s.store) if first and learn else None; got+=[z] if z else []
            new+=got; first=False; W=len(s.store.words()); left=[]
            for q in s.again() if retry else []: # records that lacked words, those first for which most is new
                    dreams=s.store.facts.setdefault("dreams",[0,0,0.]); D=s.store.facts.get("depths")
                    if time.process_time()-t0>most or D and dreams[0]>7 and dreams[2]/(1+dreams[1])>3*sum(d[2] for d in D)/(1+sum(d[1] for d in D)): break # to look again has cost it more for every law than living does
                    t_=time.process_time(); X=q["X"]; R=[X[X[:,0]==k] for k in np.unique(X[:,0])]; m=len(R)-1 if len(R)>2 else len(R); Q=np.concatenate(R[:m]); q["words"]=len(s.store.facts.get("sayings",[])); q["had"]=sorted(set(q["had"])|feel(s.store).first(len(q["names"]))); q["tried"]+=1; k=q.get("knew") # the last record is kept aside: what is found has to foretell it
                    A,_=s.record(Q[:,1],Q[:,2:],q["names"],run=Q[:,0],sec=sec*(1+(q.get("why")=="time")),frm=q["frm"],keep=False,known=[k[0]] if k else (),held=k[1] if k else (),full=True); raw=list(A.values())[0].raw or {}
                    good=all(a.law for a in A.values()) and (m==len(R) or raw.get("G") is not None and foretold(raw,(R[-1][:,1],R[-1][:,2:]))<1.5)
                    if good and raw.get("G") is not None: # nobody can be asked in sleep: only what nothing else could be, on all records, is a law
                        r=settled(raw,[(z[:,1],z[:,2:]) for z in R]); good=tells(r) and all(z[0]=="law" for z in states(r))
                    dreams[0]+=1; dreams[1]+=bool(good); dreams[2]+=time.process_time()-t_
                    if good: s.open[:]=[o for o in s.open if o["frm"]!=q["frm"]]; done.append((q["frm"],list(A.values())[0])); heard(s.store,spoken(A),q["frm"],X=Q[:,2:])
                    elif q["tried"]>2 and "beneath" not in q and time.process_time()-t0<most: # words were missing again and again: perhaps it is not words
                        B=s.beneath([r[:,1] for r in R],[r[:,2:] for r in R],q["names"],sec); q["beneath"]={k:v.text for k,v in B.items()} if B else None; got+=[f"beneath {q['frm']} something moves that nobody measured"] if B else []
            for q in list(s.open):
                if q.get("kind")=="record" or time.process_time()-t0>most: continue
                dreams=s.store.facts.setdefault("dreams",[0,0,0.]); D=s.store.facts.get("depths"); w_=len(s.store.facts.get("sayings",[])); W=w_ if w_ else W
                if q.get("words",0)*1.5+4>W and not got or not retry: continue # nothing much new to look at it with
                if D and dreams[0]>7 and dreams[2]/(1+dreams[1])>3*sum(d[2] for d in D)/(1+sum(d[1] for d in D)): break
                t_=time.process_time(); s.open.remove(q); a=s.see(q["X"],q["Y"],q["names"],sec=sec,frm=q["frm"],seed=q["tried"]+10)
                dreams[0]+=1; dreams[1]+=bool(a.law); dreams[2]+=time.process_time()-t_
                if a.law: done.append((q["frm"],a))
                else: s.open[:]=[o for o in s.open if o["frm"]!=q["frm"]]+[dict(q,tried=q["tried"]+1,words=W)]
            if not any(True for _ in done[len(new):]) and not got: break
        return new,done
    def save(s):
        if s.home: s.store.save(); np.savez_compressed(s.home+"/open.npz",what=json.dumps([{k:v for k,v in q.items() if k not in("X","Y")} for q in s.open]),**{f"{c}{i}":q[c] for i,q in enumerate(s.open) for c in("X","Y")})
def main(a):
    import csv
    if not a or a[0] not in("process","table","record","whole","rebuild","rethink","know","sleep"): print(__doc__); return
    n=Neumann(); t=time.process_time()
    if a[0] in("table","record"):
        R=list(csv.reader(open(a[1]))); head,D=[h.strip() for h in R[0]],[r for r in R[1:] if r]; col=lambda h:[r[head.index(h)] for r in D]; two=a[3] if len(a)>3 else None; q=[h for h in head if h not in(a[2],two)]; X=np.array([[float(v) for v in col(h)] for h in q]).T
        if a[0]=="table": print(n.see(X,np.array([float(v) for v in col(a[2])]),q,group=col(two) if two else None,frm=os.path.basename(a[1]),of=a[2]))
        else:
            A,e=n.record(np.array([float(v) for v in col(a[2])]),X,q,run=col(two) if two else None,frm=os.path.basename(a[1])); [print(f"d{k}/d{a[2]} = {v}") for k,v in A.items()]; print(f"put to work from the start of each run, it misses the record by {e:.1e}")
    elif a[0]=="process": R=list(csv.reader(open(a[1]))); h=[v.strip() for v in R[0]]; i=h.index(a[2]); G={}; [G.setdefault(r[i],[]).append([int(v) for j,v in enumerate(r) if j!=i]) for r in R[1:] if r]; p=n.process(list(G.values()),[v for v in h if v!=a[2]],os.path.basename(a[1])); print(p or "not understood",f"({p.how})" if p else "")
    elif a[0]=="whole":
        sys.path.insert(0,H+"/test"); from cases import water,gas,frame; c=dict(water=water,gas=gas,frame=frame)[a[1]](int(a[2])); print("\nwhat its parts obey:",n.whole(c,f"{a[1]} {a[2]}",int(a[2])))
    elif a[0]=="rebuild":
        sys.path.insert(0,H+"/test"); import bench; D,b=n.rebuild(bench.P[a[1]](),float(a[2]),int(a[3]) if len(a)>3 else 0); print(f"price {D.price:.4f} -> {b.price:.4f}; {b.tries} chains of acts tried in thought, solved in full only to check: {len(b.hist)-1+b.false} drafts; breach {b.breach:.1e}")
    elif a[0]=="rethink":
        sys.path.insert(0,H+"/test"); import bench; r=n.rethink(bench.P[a[1]](),float(a[2])); print(f"price {r['price']:.4f}; {r['asked']} things asked, {r['tight']} at their limit"); [print(f"  a tenth more room for {k} (now {u:.0%} used) saves {v:.2%}") for k,u,v in r["each"]]; print(f"  designed with only {r['kept']} of them in mind: price {r['price_of_few']:.4f}, the others broken by {r['breach_of_all']:.2g}")
    elif a[0]=="sleep": new,done=n.sleep(); [print("  new:",z) for z in new]; print(len(done),"open questions understood now,",len(n.open),"still open"); [print(f"  {q}: {v.text[:120]}") for q,v in done]
    else: print(n.know())
    n.save(); print(f"[{time.process_time()-t:.1f} CPU s]")
if __name__=="__main__": main(sys.argv[1:])
