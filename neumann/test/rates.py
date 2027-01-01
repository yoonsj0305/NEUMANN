"""Tables of how fast something goes: the rate laws that other people wrote into published models (BioModels, CC0), each met alone, as a formula of what it depends on.
python3 test/rates.py make      reads the models and writes a cache; nothing of them is kept in this repository.
Of every two laws one is asked with its numbers inside (only what moves is varied), one with its numbers varied too (any law is of two to five quantities). One of each form. Which part a law belongs to is decided by its model alone, and as for the systems of others.py: models whose systems are sealed there are sealed here."""
import sys,os,re,glob,pickle,hashlib,signal,warnings; warnings.filterwarnings("ignore"); T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; from others import BIO,ENV,late,Late; CACHE=os.environ.get("RATES","/home/claude/ext/w11/rates.pkl"); H=lambda s:int(hashlib.sha256(s.encode()).hexdigest(),16)
def laws(path):
    import libsbml as L; M=L.readSBML(path); D=M
    M=D.getModel()
    if M is None: return
    for o in("expandFunctionDefinitions","expandInitialAssignments","promoteLocalParameters"): c=L.ConversionProperties(); c.addOption(o,True); D.convert(c)
    M=D.getModel(); val={}; put={}; moves=set(); word=re.compile(r"[A-Za-z_]\w*"); f=lambda m:"("+L.formulaToL3String(m)+")"
    for i in range(M.getNumCompartments()): c=M.getCompartment(i); val[c.getId()]=c.getSize() if c.isSetSize() else 1.
    box=set(val)
    for i in range(M.getNumParameters()): p=M.getParameter(i); val[p.getId()]=p.getValue()
    for i in range(M.getNumSpecies()): s=M.getSpecies(i); moves.add(s.getId()); val[s.getId()]=s.getInitialConcentration() if s.isSetInitialConcentration() else s.getInitialAmount() if s.isSetInitialAmount() else 0.
    for i in range(M.getNumRules()):
        r=M.getRule(i)
        if r.isAssignment(): put[r.getVariable()]=f(r.getMath())
        elif r.isRate(): moves.add(r.getVariable())
    def whole(e,k=0):
        if k>25: raise ValueError
        return word.sub(lambda m:"("+whole(put[m[0]],k+1)+")" if m[0] in put else m[0],e)
    for i in range(M.getNumReactions()):
        q=M.getReaction(i).getKineticLaw()
        if q is None or q.getMath() is None: continue
        try: e=whole(f(q.getMath()))
        except Exception: continue
        W=[w for w in dict.fromkeys(word.findall(e)) if w not in ENV or w in val]
        if len(e)>400 or any(w not in val or not np.isfinite(val[w]) for w in W) or any(z in e for z in("<",">","&&","==","piecewise","floor","time")): continue
        yield M.getReaction(i).getId(),e,W,val,moves,box
def form(e,d):
    """what kind of formula it is, without its numbers and names"""
    import itertools,said_as; from sayings import summed,blank,pieces; P=[[blank(q) for q in pieces(m)] for m in summed(said_as.post(e))]; return min(str(sorted(str(sorted((repr(b),tuple(f"x{a[int(v[1:])]}" for v in n)) for b,n in t)) for t in P)) for a in itertools.permutations(range(d)))
def table(frm,e,W,val,moves,box):
    inside=H("way "+frm)%2==0; Q=[w for w in W if w in moves] if inside else [w for w in W if w not in box and (w in moves or val[w]!=0 and val[w]!=1)]
    if not(1 if inside else 2)<=len(Q)<=5: return None
    some=[abs(val[w]) for w in W if w in moves and val[w]] or [1.]; s=[abs(val[w]) or float(np.median(some)) for w in Q]; n={w:f"(x{i}*{s[i]!r})" for i,w in enumerate(Q)}
    E=re.sub(r"[A-Za-z_]\w*",lambda m:n.get(m[0]) or (m[0] if m[0] in ENV and m[0] not in val else repr(float(val[m[0]]))),e).replace("^","**"); g=np.random.default_rng(H(frm)%2**32); X=g.uniform(.05,4,(3000,len(Q))); y=eval(E,ENV,{f"x{i}":X[:,i] for i in range(len(Q))})*np.ones(len(X))
    if not np.all(np.isfinite(y)) or np.std(y)<1e-3*np.abs(y).max() or np.abs(y).max()>1e3*np.median(np.abs(y)): return None
    for i in range(len(Q)): # everything asked about has to matter
        Z=X.copy(); Z[:,i]=g.permutation(Z[:,i]); z=eval(E,ENV,{f"x{j}":Z[:,j] for j in range(len(Q))})*np.ones(len(X))
        if np.std(z-y)<.02*np.std(y): return None
    k=float(np.std(y)); return dict(id="rate "+frm,d=len(Q),e=f"({E})/{k!r}",names=Q,inside=inside)
def make():
    signal.signal(signal.SIGALRM,late); O={}; n=0
    for d in sorted(glob.glob(BIO+"/BIOMD*")):
        m=os.path.basename(d); f=glob.glob(d+"/*_url.xml")
        if not f: continue
        signal.alarm(120)
        try: L=list(laws(f[0]))
        except (Exception,Late): L=[]
        seen=0
        for k,e,W,val,moves,box in L[:80]:
            if seen>=12: break # no model has more than a dozen say
            signal.alarm(20)
            try:
                p=table(f"{m}.{k}",e,W,val,moves,box); F=form(p["e"],p["d"]) if p and p["d"]<6 else None
            except (Exception,Late): continue
            n+=1
            if not F or len(F)>2500: continue
            h=H("0.10 part "+m[-10:])%100 # as in others.py
            q=dict(p,form=F,model=m,part="sealed" if 13<=h<72 else "open"); seen+=1
            if F not in O: O[F]=q
            elif O[F]["part"]=="sealed" and q["part"]=="open": O[F]=q # a form that is met in the open is not sealed
        signal.alarm(0)
    o=sorted(O.values(),key=lambda p:H("order "+p["form"])); J=[p for p in o if p["part"]=="open"]
    for i,p in enumerate(J): p["part"]="dev" if i%4==0 else "life"
    os.makedirs(os.path.dirname(CACHE),exist_ok=True); pickle.dump(o,open(CACHE,"wb")); print(n,len(o),{w:sum(p["part"]==w for p in o) for w in("life","dev","sealed")})
def many(shut=False):
    """shut: of the models that are sealed for the records and for the 219, as they come, and a law only once from each model. Else: as they come: every law of the models that are open, also where its form was met before; but for the forms of dev"""
    signal.signal(signal.SIGALRM,late); R=pickle.load(open(CACHE,"rb")); dev={p["form"] for p in R if p["part"]=="dev"}; no={p["form"] for p in R if p["part"]=="sealed"}; o=[]
    for d in sorted(glob.glob(BIO+"/BIOMD*")):
        m=os.path.basename(d); f=glob.glob(d+"/*_url.xml")
        if not f or (13<=H("0.10 part "+m[-10:])%100<72)!=shut: continue
        signal.alarm(120)
        try: L=list(laws(f[0]))
        except (Exception,Late): L=[]
        k=0
        for r,e,W,val,moves,box in L[:80]:
            if k>=12: break
            signal.alarm(20)
            try:
                p=table(f"{m}.{r}",e,W,val,moves,box); F=form(p["e"],p["d"]) if p and p["d"]<6 else None
            except (Exception,Late): continue
            if not F or len(F)>2500 or not shut and (F in dev or F in no) or shut and any(p["model"]==m and p["form"]==F for p in o): continue
            k+=1; o.append(dict(p,form=F,model=m,part="many"))
        signal.alarm(0)
    o=sorted(o,key=lambda p:H("sample "+p["id"]))[:200] if shut else o; pickle.dump(o,open(CACHE[:-4]+("_come.pkl" if shut else "_many.pkl"),"wb")); print(len(o),"of",len({p["form"] for p in o}),"forms")
def told(p): Y=rows(p,200)[2]; return bool(np.all(np.isfinite(Y)) and np.std(Y)>0) # a law that gives no number, or always the same, asks nothing
def load(part): return [p for p in pickle.load(open(CACHE[:-4]+"_many.pkl","rb")) if told(p)] if part=="many" else [p for p in pickle.load(open(CACHE[:-4]+"_come.pkl","rb")) if told(p)] if part=="come" else [p for p in pickle.load(open(CACHE,"rb")) if p["part"]==part and told(p)]
def rows(p,n=400,sc=.01,again=0):
    g=np.random.default_rng((H(p["id"])+again)%2**32); X=g.uniform(.05,4,(n,p["d"])); y=eval(p["e"],ENV,{f"x{i}":X[:,i] for i in range(p["d"])})*np.ones(n); return X,y+sc*np.std(y)*g.normal(size=n),y
if __name__=="__main__": many("come" in sys.argv) if "many" in sys.argv else make()
