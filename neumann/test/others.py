"""Systems that other people wrote down, all in one form, so that a life can be lived among them: published models of cells, epidemics, hormones, nerves (BioModels, CC0), chaotic flows (dysts, Apache 2.0) and ODEBench (MIT).
python3 test/others.py make      reads the three public repositories (paths below) and writes one cache; nothing of them is kept in this repository.
Taken: whole, without events, switches or time in the equations, one to four quantities that move. Time is stretched so that a record lasts from 0 to 10; quantities are measured in tens so that the largest is between 1 and 10. No other choice is made by hand."""
import sys,os,re,json,math,pickle,hashlib,signal,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; from scipy.integrate import solve_ivp
BIO=os.environ.get("BIOMODELS","/tmp/lab/ext9/temp-biomodels/final"); DY=os.environ.get("DYSTS","/tmp/lab/ext9/dysts"); CACHE=os.environ.get("OTHERS","/home/claude/ext/w9/others.pkl")
ENV={k:getattr(np,k) for k in("sin","cos","tan","exp","log","sqrt","abs","tanh","sinh","cosh","log10")}|dict(ln=np.log,pow=np.power,pi=np.pi,arctan=np.arctan,atan=np.arctan)
class Late(BaseException): pass
def late(*a): raise Late()
MENV={k:getattr(math,k) for k in("sin","cos","tan","exp","log","sqrt","tanh","sinh","cosh","log10")}|dict(abs=abs,ln=math.log,pow=math.pow,pi=math.pi,arctan=math.atan,atan=math.atan)
def field(E):
    d=len(E); a=",".join(f"x{i}" for i in range(d)); c=[compile(e,"e","eval") for e in E]; one=eval(f"lambda {a}:["+",".join(f"({e})" for e in E)+"]",dict(MENV))
    def f(t,u):
        if np.ndim(u[0])==0: return np.array(one(*[float(v) for v in u]),float)
        return np.array([eval(q,ENV,{f"x{i}":u[i] for i in range(d)})*np.ones_like(u[0]) for q in c],float)
    return f
def run(f,u0,t,fine=1e-9):
    n=[0]
    def g(t_,u):
        n[0]+=1
        if n[0]>(30000 if fine<1e-7 else 5000): raise OverflowError
        return f(t_,u)
    try: r=solve_ivp(g,(t[0],t[-1]),u0,t_eval=t,rtol=fine,atol=fine*(np.abs(u0).max()+1e-300)*1e-2,method="LSODA"); return r.y.T if r.y.shape[1]==len(t) and np.all(np.isfinite(r.y)) else None
    except Exception: return None
# ---------------------------------------------------------------- models of living things
def bio(path,most=12):
    import libsbml as L; D=L.readSBML(path); M=D.getModel()
    if M is None or M.getNumEvents() : return None,"events or unreadable"
    for o in("expandFunctionDefinitions","expandInitialAssignments","promoteLocalParameters"): c=L.ConversionProperties(); c.addOption(o,True); D.convert(c)
    M=D.getModel(); S={}; val={}; conc={}
    for i in range(M.getNumCompartments()): c=M.getCompartment(i); val[c.getId()]=c.getSize() if c.isSetSize() else 1.
    for i in range(M.getNumParameters()): p=M.getParameter(i); val[p.getId()]=p.getValue()
    amount={}
    for i in range(M.getNumSpecies()):
        s=M.getSpecies(i); k=s.getId(); v=val.get(s.getCompartment(),1.); a=s.getHasOnlySubstanceUnits(); amount[k]=1. if a else v
        val[k]=(s.getInitialConcentration()*(v if a else 1) if s.isSetInitialConcentration() else s.getInitialAmount()/(1 if a else v) if s.isSetInitialAmount() else float("nan"))
    f=lambda m:"("+L.formulaToL3String(m)+")"; put={}; rate={}
    for i in range(M.getNumRules()):
        r=M.getRule(i)
        if r.isAlgebraic(): return None,"algebraic rule"
        (put if r.isAssignment() else rate)[r.getVariable()]=f(r.getMath())
    for i in range(M.getNumReactions()):
        r=M.getReaction(i); k=r.getKineticLaw()
        if k is None or k.getMath() is None: return None,"a reaction without a rate"
        for l,sg in((r.getListOfReactants(),-1),(r.getListOfProducts(),1)):
            for j in range(l.size()):
                q=l.get(j); n=q.getSpecies(); s=M.getSpecies(n)
                if s.getBoundaryCondition() or s.getConstant() or n in rate or n in put: continue
                if q.isSetStoichiometryMath() if hasattr(q,"isSetStoichiometryMath") else False: return None,"stoichiometry by formula"
                S[n]=S.get(n,"")+f"+({sg*q.getStoichiometry()!r})*{f(k.getMath())}/({amount[n]!r})"
    S.update(rate)
    if not S: return None,"nothing moves"
    word=re.compile(r"[A-Za-z_]\w*")
    def whole(e,depth=0): # everything that is only a name for something else is written out
        if depth>25: raise ValueError
        return word.sub(lambda m:"("+whole(put[m[0]],depth+1)+")" if m[0] in put else m[0],e)
    names=list(S)
    if len(names)>most: return None,"too many quantities"
    E=[whole(S[n]) for n in names]; bad=set()
    for e in E:
        for w in word.findall(e):
            if w in("time","t") and w not in val or w in("piecewise","delay","gt","lt","geq","leq","floor","ceil","factorial","rateOf"): bad.add(w)
        if any(z in e for z in("<",">","&&","==")): bad.add("switch")
    if bad: return None,"switches, delays or time: "+",".join(sorted(bad))
    idx={n:i for i,n in enumerate(names)}
    def py(e): 
        e=word.sub(lambda m:f"x{idx[m[0]]}" if m[0] in idx else m[0] if m[0] in ENV and m[0] not in val else {"exponentiale":"2.718281828459045","avogadro":"6.02214179e23"}.get(m[0]) or (repr(float(val[m[0]])) if m[0] in val else "nan"),e); return e.replace("^","**")
    E=[py(e) for e in E]; u0=np.array([val[n] for n in names],float)
    if not np.all(np.isfinite(u0)) or any("nan" in e for e in E): return None,"numbers missing"
    return dict(e=E,u0=u0,names=names,what=(M.getName() or M.getId())[:80]),""
def chaos():
    import ast; src=open(DY+"/dysts/flows.py").read(); J=json.load(open(DY+"/dysts/data/chaotic_attractors.json")); O=[]
    for c in [n for n in ast.parse(src).body if isinstance(n,ast.ClassDef)]:
        q=J.get(c.name); g=next((b for b in c.body if isinstance(b,ast.FunctionDef) and b.name=="_rhs"),None)
        if q is None or g is None: continue
        O.append((c.name,g,q))
    return O
def written(name,g,q):
    """the equations of one flow as plain formulas of its quantities: the function is run on names instead of numbers"""
    import ast,sympy as sp; a=[z.arg for z in g.args.args]; d=q["embedding_dimension"] if "embedding_dimension" in q else len(q["initial_conditions"]); P=q["parameters"]; X=sp.symbols(" ".join(f"x{i}" for i in range(d)),real=True); X=X if isinstance(X,(tuple,list)) else (X,); t=sp.Symbol("t")
    env={"np":type("N",(),{k:staticmethod(getattr(sp,{"arctan":"atan","abs":"Abs"}.get(k,k))) for k in("sin","cos","tan","exp","log","sqrt","tanh","cosh","sinh","arctan","abs","sign")}|{"pi":sp.pi}),"abs":sp.Abs}; g.decorator_list=[]; exec(compile(ast.Module([g],[]),"f","exec"),env)
    r=env["_rhs"](*X,t,*[P[k] if not isinstance(P[k],list) else np.array(P[k]) for k in a[d+1:]]); r=[sp.sympify(z) for z in r]
    if any(z.has(t) or z.has(sp.sign) or z.has(sp.Abs) or z.has(sp.Piecewise) for z in r): return None
    return dict(e=[str(sp.N(z)) for z in r],u0=np.array(q["initial_conditions"],float).ravel(),names=[f"x{i}" for i in range(d)],what=name,period=q.get("period"))
# ---------------------------------------------------------------- one form
def moving_part(p):
    """quantities that never change are numbers"""
    f=field(p["e"]); return p
def lasting(f,u0,period=None):
    """how long a record of 150 numbers should last: until nearly all that ever happens has happened, while something still goes on and no turn is missed"""
    if period: return 5.*period
    v=np.abs(f(0,u0)); s=np.abs(u0).max()+1e-300; T0=s/(v.max()+1e-300) if v.max()>0 else 1.; R=[]; bad=0
    for T in T0*np.geomspace(1e-2,1e5,22):
        U=run(f,u0,np.linspace(0,T,150),1e-6)
        if U is None:
            bad+=1
            if R and bad>1: break
            continue
        R.append((T,U,np.ptp(U,0)))
    if not R: return None
    W=np.max([w for _,_,w in R],0); best=None
    for T,U,w in R:
        k=w>1e-3*(np.abs(U).max(0)+1e-300)
        if not k.any(): continue
        z=(U[:,k]-U[:,k].mean(0))/w[k]; bent=np.abs(np.diff(z,2,axis=0)).max(); m=np.abs(np.diff(z,axis=0)).max(1); go=np.mean(m>.02*m.max()); q=go+float(np.mean(w[k]/W[k]))-3*max(0,bent-.12)
        if best is None or q>best[0]+1e-6: best=(q,T)
    return best and best[1]
def settled(p,frm):
    """one form: time 0 to 10, every quantity of size one to ten, two paths from two starts and the change along both"""
    if len(p["u0"])>12: return None,"too many quantities"
    f=field(p["e"]); u0=p["u0"]; T=lasting(f,u0,p.get("period"))
    if not T: return None,"nothing happens"
    U=run(f,u0,np.linspace(0,T,150))
    if U is None: return None,"runs away"
    k=np.ptp(U,0)>1e-3*np.abs(U).max(0)
    if not k.all(): # what stands still is a number
        if not k.any(): return None,"nothing happens"
        i=np.flatnonzero(k); new={f"x{a}":f"x{list(i).index(a)}" if k[a] else repr(float(u0[a])) for a in range(len(k))}; E=[re.sub(r"\bx\d+\b",lambda m:new[m[0]],p["e"][a]) for a in i]; return settled(dict(p,e=E,u0=u0[i],names=[p["names"][a] for a in i],period=None if not p.get("period") else p["period"]),frm)
    d=len(u0)
    if d>4: return None,"too many quantities"
    s=10.**np.floor(np.log10(np.abs(U).max(0))); E=[f"({float(T/10/s[a])!r})*("+re.sub(r"\bx(\d+)\b",lambda m:f"(x{m[1]}*{float(s[int(m[1])])!r})",e)+")" for a,e in enumerate(p["e"])]; f=field(E); t=np.linspace(0,10,150); r=np.random.default_rng(int(hashlib.sha256(frm.encode()).hexdigest()[:8],16)); U=run(f,u0/s,t); O=[]
    if U is None: return None,"runs away"
    if p.get("start2") is not None: O=[np.asarray(p["start2"],float)/s]
    else: O=[np.where(u0/s!=0,u0/s*np.exp(r.uniform(-.7,.7,d)),r.uniform(0,.3,d)*np.abs(U).max(0)*(U.min(0)>-1e-9)) if not p.get("period") else U[-1]*(1+.15*r.normal(size=d)) for _ in range(6)]
    for o in O:
        V=run(f,o,t)
        if V is not None and np.abs(V).max()<200: break
    else: return None,"no second start"
    D=[f(0,U.T).T,f(0,V.T).T]
    if not all(np.all(np.isfinite(z)) for z in D): return None,"not finite"
    if np.abs(np.diff((U-U.mean(0))/np.ptp(U,0),2,axis=0)).max()>.5: return None,"too fast for 150 numbers"
    return dict(id=frm,what=p["what"],d=d,e=E,t=t,U=U,V=V,DU=D[0],DV=D[1],start=u0/s,names=p["names"]),""
def form(p):
    """what kind of equations these are, without their numbers and names: for finding doubles"""
    from sayings import summed,blank,pieces; import said_as; o=[]
    try:
        for e in p["e"]: o.append(sorted(str([sorted((repr(blank(q)[0]),tuple(blank(q)[1])) for q in pieces(m) or [()]) ]) for m in summed(said_as.post(e))))
    except Exception: return None
    import itertools; best=None
    for perm in itertools.permutations(range(p["d"])):
        z=str([[re.sub(r"'x(\d+)'\)",lambda m:m[0],q) for q in o[i]] for i in perm]); best=min(best,z) if best else z
    return best
def make():
    signal.signal(signal.SIGALRM,late); O=[]; why={}
    def take(p,w,frm):
        if p is None: why[w.split(":")[0]]=why.get(w.split(":")[0],0)+1; return
        signal.alarm(25)
        try: q,w=settled(p,frm)
        except Late: q,w=None,"takes too long"
        except Exception as x: q,w=None,"broke "+type(x).__name__
        signal.alarm(0)
        if q: O.append(q); print(len(O),frm,q["d"],q["what"][:60],flush=True)
        else: why[w]=why.get(w,0)+1; print("-",frm,w,flush=True)
    for m in sorted(os.listdir(BIO)):
        F=[f for f in os.listdir(f"{BIO}/{m}") if f.endswith("_url.xml")] or [f for f in os.listdir(f"{BIO}/{m}") if f.endswith(".xml") and "sbml" in open(f"{BIO}/{m}/{f}",errors="ignore").read(600).lower()]
        if not F: why["no file"]=why.get("no file",0)+1; continue
        signal.alarm(30)
        try: p,w=bio(f"{BIO}/{m}/{sorted(F,key=len)[0]}")
        except Late: p,w=None,"takes too long"
        except Exception as x: p,w=None,"broke "+type(x).__name__
        signal.alarm(0); take(p,w,"bio "+m)
    for n,g,q in chaos():
        try: p=written(n,g,q); w="time or switches in it"
        except Exception as x: p,w=None,"broke "+type(x).__name__
        take(p,w,"chaos "+n)
    import odebench as ob
    for p in ob.problems("AB"): take(dict(e=[re.sub(r"\bx_(\d+)",r"x\1",e.replace("^","**").replace("cot(","1/tan(")) for e in p["substituted"][0]],u0=np.array(p["init"][0],float),start2=p["init"][1],names=[f"x{i}" for i in range(p["dim"])],what=p["eq_description"],period=2.),"","ode "+str(p["id"]))
    pickle.dump(O,open(CACHE,"wb")); print(len(O),why)
CACHE2=CACHE.replace("others","others2")
def clamped(p,seed,k):
    """one to four quantities of a large model that act on each other are left to move; all others are held where they begin (what begins at nothing, at the middle of the others)"""
    n=len(p["names"]); r=np.random.default_rng(seed); R=[{int(z) for z in re.findall(r"\bx(\d+)\b",e)} for e in p["e"]]; N=[(R[i]|{j for j in range(n) if i in R[j]})-{i} for i in range(n)]; u=np.array(p["u0"],float); mid=float(np.median(np.abs(u[u!=0]))) if (u!=0).any() else 1.; hold=np.where(u!=0,u,mid)
    S=[int(r.integers(n))]
    while len(S)<k:
        c=sorted(set().union(*[N[i] for i in S])-set(S))
        if not c: break
        S.append(int(r.choice(c)))
    new={f"x{i}":f"x{S.index(i)}" if i in S else repr(float(hold[i])) for i in range(n)}; return dict(p,e=[re.sub(r"\bx\d+\b",lambda m:new[m[0]],p["e"][i]) for i in S],u0=u[S],names=[p["names"][i] for i in S])
def make2(): # large models that were refused before, one to three pieces of each
    signal.signal(signal.SIGALRM,late); O=[]; why={}; old={form(p) for p in pickle.load(open(CACHE,"rb"))}; seen=set()
    for m in sorted(os.listdir(BIO)):
        F=[f for f in os.listdir(f"{BIO}/{m}") if f.endswith("_url.xml")] or [f for f in os.listdir(f"{BIO}/{m}") if f.endswith(".xml") and "sbml" in open(f"{BIO}/{m}/{f}",errors="ignore").read(600).lower()]
        if not F: continue
        signal.alarm(40)
        try: p,w=bio(f"{BIO}/{m}/{sorted(F,key=len)[0]}",60)
        except Late: p,w=None,"late"
        except Exception as x: p,w=None,"broke"
        signal.alarm(0)
        if p is None or len(p["names"])<5: continue
        got=0
        for a in range(6):
            sd=int(hashlib.sha256(f"{m} {a}".encode()).hexdigest(),16)%2**32; k=int(np.random.default_rng(sd).choice([1,2,3,4],p=[.05,.3,.4,.25])); signal.alarm(25)
            try: q,w=settled(clamped(p,sd,k),f"part {m[-10:]}.{a}")
            except Late: q,w=None,"takes too long"
            except Exception as x: q,w=None,"broke "+type(x).__name__
            signal.alarm(0)
            if q:
                q["form"]=form(q)
                if q["form"] is None or q["form"] in old or q["form"] in seen or size(q)>8: q,w=None,"met before, or long"
            if q: seen.add(q["form"]); O.append(q); got+=1; print(len(O),q["id"],q["d"],q["what"][:50],flush=True)
            else: why[w]=why.get(w,0)+1
            if got==2: break
    pickle.dump(O,open(CACHE2,"wb")); print(len(O),why)
def size(p):
    from sayings import summed; import said_as
    try: return max(len(summed(said_as.post(e))) for e in p["e"])
    except Exception: return 99
def load(part=None):
    """part: life (to live among), dev (to look at while building), sealed (once, at the end). One of each form, no law longer than eight terms; which part is decided by the form alone. What was opened before (ODEBench) is never sealed"""
    if part in("sealed10","life10"): # of the new ones those that could be read at all from four records with 0.2 % scatter (given the true terms); sealed10 is opened once, when 0.10 is frozen
        A=pickle.load(open(CACHE.replace("others","answerable_s002all"),"rb")); o=[]
        for p in pickle.load(open(CACHE2,"rb")): m=p["id"].split(".")[0]; h=int(hashlib.sha256(("0.10 "+m).encode()).hexdigest(),16)%100; o+=[dict(p,part="sealed10" if h<72 else "life10",order=int(hashlib.sha256(("order "+p["form"]).encode()).hexdigest(),16))] if h>=13 and A[p["id"]][0]<.03 else []
        return sorted([p for p in o if p["part"]==part],key=lambda p:p["order"])
    if part in("dev2","sealed2","life2"): # pieces of large models; all pieces of one model are on the same side
        o=[]
        for p in pickle.load(open(CACHE2,"rb")): m=p["id"].split(".")[0]; h=int(hashlib.sha256(("0.10 "+m).encode()).hexdigest(),16)%100; o.append(dict(p,part="dev2" if h<13 else "sealed2" if h<29 else "life2",order=int(hashlib.sha256(("order "+p["form"]).encode()).hexdigest(),16)))
        return sorted([p for p in o if p["part"]==part],key=lambda p:p["order"])
    O=pickle.load(open(CACHE,"rb")); F={}
    for p in O:
        p.setdefault("form",form(p))
        if p["form"] and size(p)<=8: F.setdefault(p["form"],[]).append(p)
    o=[]
    for f,G in F.items():
        p=next((q for q in G if q["id"].startswith("ode")),G[0]); h=int(hashlib.sha256(("0.9 "+f).encode()).hexdigest(),16); k=h%100; w="sealed" if k<33 and not p["id"].startswith("ode") else "dev" if k<55 else "life"
        if part in(None,w): o.append(dict(p,part=w,order=h//100))
    return sorted(o,key=lambda p:p["order"])
def seen(p,sc,k=0,half=False):
    """the record of one system with scatter, as anyone would have measured it"""
    import zlib; g=np.random.default_rng(zlib.crc32(p["id"].encode())+k); Z=p["V" if k%2 else "U"]; Z=Z*(1+sc*g.normal(size=Z.shape)); t=p["t"]
    if half: i=np.sort(g.permutation(len(t))[:len(t)//2]); return t[i],Z[i]
    return t,Z
def rights(p,E):
    """for each quantity, the largest share of its change that these formulas miss, on both paths"""
    from core import value; o=[]
    for j in range(p["d"]):
        w=9.
        if j<len(E) and E[j] is not None:
            w=0.
            for X,D in((p["U"],p["DU"]),(p["V"],p["DV"])):
                with np.errstate(all="ignore"): v=np.broadcast_to(value(X,E[j]),(len(X),))
                w=max(w,float(np.sqrt(np.mean((v-D[:,j])**2)/(np.mean((D[:,j]-D[:,j].mean())**2)+1e-6*np.mean(D[:,j]**2)+1e-300))) if np.all(np.isfinite(v)) else 9.)
        o.append(min(w,9.))
    return o
def right(p,E): return max(rights(p,E))
if __name__=="__main__": (make2 if "make2" in sys.argv else make)()
