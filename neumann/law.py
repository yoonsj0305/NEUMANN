"""The law of changes as a piece of knowledge: found once, kept in a file, read again by everything else (design, faults, diagnosis, sparing its own solves)."""
import os,json,re,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); FILE=os.environ.get("LAWFILE",H+"/run/law.json")
def clean(r,names):
    """the found expression in the units of the table, constants made simple where the rows cannot tell the difference"""
    import sympy as sp; V={n:sp.Symbol(n) for n in names}; st=[]
    for t in r["e"].split():
        if re.match(r"^x\d+$",t): j=int(t[1:]); st.append(V[names[j]]/sp.Float(r["sx"][j]))
        elif t in "+-*/^":
            b=st.pop(); a=st.pop()
            if t=="^" and b.is_number and abs(b-round(float(b),2))<1e-6: b=sp.nsimplify(round(float(b),2))
            st.append(a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else a/b if t=="/" else a**b)
        elif t in("neg","inv","sq"): a=st.pop(); st.append(-a if t=="neg" else 1/a if t=="inv" else a**2)
        elif t in("min","max"): b=st.pop(); a=st.pop(); st.append(sp.Min(a,b) if t=="min" else sp.Max(a,b))
        elif re.match("^[a-z]+$",t) and t not in("inf","nan"): st.append(getattr(sp,t)(st.pop()))
        else: st.append(sp.Float(float(t)))
    e=sp.together(sp.expand_mul(st[0]*sp.Float(r["sy"]))); n,d=sp.fraction(e); n,d=sp.expand(n),sp.expand(d); c=d.as_coefficients_dict(); k0=c.get(sp.S.One,None) or max(c.values(),key=abs); R=lambda q:sp.Add(*[(sp.Integer(round(float(v/k0))) if abs(float(v/k0)-np.round(float(v/k0)))<1e-6 else sp.Float(float(v/k0),8))*m for m,v in q.as_coefficients_dict().items()]); return sp.factor(R(n))/sp.collect(R(d),V["R"]) if "R" in V else R(n)/R(d)
class Law:
    def __init__(s,text=None,used=None,cost=0.): s.text,s.used,s.cost=text,used,cost; s.f=eval(f"lambda {','.join(used)}: {text}",{"np":np}) if text else None
    def __call__(me,**v): return me.f(*[v[k] for k in me.used])
    def check(me,make,seed,wholes=40):
        from changes import table,NAMES; X,Y,_=table(make,seed,wholes); p=me(**{n:X[:,j] for j,n in enumerate(NAMES)}); ok=np.abs(Y)<=np.quantile(np.abs(Y),.97); return float(np.median(np.abs(p-Y)/(np.abs(Y)+1e-12))),float(np.mean((p-Y)[ok]**2)/np.var(Y[ok]))
    def save(me,**more): json.dump(dict(text=me.text,used=me.used,cost=me.cost,**more),open(FILE,"w"),indent=1)
def known():
    if not os.path.exists(FILE): return None
    r=json.load(open(FILE)); return Law(r["text"],r["used"],r["cost"])
def look(make,seed=1,sec=60,wholes=60,log=print):
    """look for the law of changes on small wholes of one kind: first turn the wholes as one to see what can only enter together, then give what is left to the law finder; judged on wholes it did not see"""
    import sys,time; sys.path.insert(0,H+"/../prototype2"); t=time.process_time(); import neumann as P2; from changes import table,together,units,bare,NAMES
    piv,E=units(together(make,seed)); X,Y,G=table(make,seed,wholes); Z,T,rest=bare(X,Y,piv,E); g=np.all(np.isfinite(Z),1)&np.isfinite(T)&(np.abs(X[:,3])>1e-9)&(np.abs(X[:,2])>1e-9); Z,T=Z[g],T[g]; ok=(np.abs(T)<=np.quantile(np.abs(T),.97))&np.all(np.abs(Z)<=np.quantile(np.abs(Z),.95,0)*1.0001,1); un=lambda j:"*".join([f"{NAMES[p]}**{int(e) if e==int(e) else e}" if e!=1 else NAMES[p] for p,e in zip(piv,E[j]) if e]) or "1"
    names=["q%d"%i for i in range(len(rest))]; log(f"  units: {', '.join(NAMES[p] for p in piv)}; left over: "+", ".join(f"{NAMES[j]}/({un(j)})" for j in rest)+f"; the answer in units {un(X.shape[1])}")
    r=P2.solve(Z[ok],T[ok],names,None,sec,seed,log=log); e=clean(r,names); text=f"({un(X.shape[1])})*({e})"
    for i,j in enumerate(rest): text=text.replace(names[i],f"({NAMES[j]}/({un(j)}))")
    import sympy as sp; text=str(sp.factor(sp.simplify(sp.sympify(text)))); used=sorted(str(v) for v in sp.sympify(text).free_symbols); L=Law(text,used,time.process_time()-t); L.names=NAMES; L.new=L.check(make,seed+1000); L.rows=len(Y); return L
def find(make,seed=1,tries=4,want=1e-6,log=print,**k):
    """look again with other wholes until what was found holds on wholes it did not see; what the failures cost is counted"""
    cost=0.
    for i in range(tries):
        try: L=look(make,seed+10*i,log=log,**k); cost+=L.cost; good=L.new[0]<want
        except Exception as e: log(f"  (this look failed: {e!r})"[:120]); good=False; L=None; cost+=k.get("sec",60)
        if good: L.cost=cost; L.tries=i+1; return L
    return L
