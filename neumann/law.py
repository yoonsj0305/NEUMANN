"""The law of changes as a piece of knowledge: found once by asking small wholes, kept with everything else that is known, used by everything else (design, faults, diagnosis, sparing its own solves).
It is tried on a whole of the kind at hand before it is relied on; if it fails there, it is put out of use and looked for again."""
import re,time,numpy as np
from store import fact,Store
def clean(e,names,near=1e-5):
    """a found formula written with names, its numbers made simple where the rows cannot tell the difference"""
    import sympy as sp; V={n:sp.Symbol(n) for n in names}; st=[]; one=dict(neg=lambda a:-a,inv=lambda a:1/a,sq=lambda a:a**2,cube=lambda a:a**3,sqrt=sp.sqrt,exp=sp.exp,log=sp.log,sin=sp.sin,cos=sp.cos,tanh=sp.tanh,abs=sp.Abs)
    for t in e.split():
        if re.match(r"^x\d+$",t): st.append(V[names[int(t[1:])]])
        elif t in("+","-","*","/","^"):
            b=st.pop(); a=st.pop()
            if t=="^" and b.is_number and abs(b-round(2*float(b))/2)<near: b=sp.Rational(round(2*float(b)),2)
            st.append(a+b if t=="+" else a-b if t=="-" else a*b if t=="*" else a/b if t=="/" else a**b)
        elif t in one: st.append(one[t](st.pop()))
        else: v=float(t); st.append(sp.Integer(round(v)) if abs(v-round(v))<near*max(1,abs(v)) and round(v) else sp.Float(v))
    e=st[0].replace(lambda q:isinstance(q,sp.Abs),lambda q:q.args[0]) if not st[0].has(sp.log) else st[0]; n,d=sp.fraction(sp.together(sp.expand_mul(e))); n,d=sp.expand(n),sp.expand(d); c=d.as_coefficients_dict(); k0=c.get(sp.S.One,None) or max(c.values(),key=abs); top=max(abs(float(v/k0)) for v in list(c.values())+list(n.as_coefficients_dict().values()))
    R=lambda q:sp.Add(*[(sp.Integer(round(float(v/k0))) if abs(float(v/k0)-np.round(float(v/k0)))<near else sp.Float(float(v/k0),8))*m for m,v in q.as_coefficients_dict().items() if abs(float(v/k0))>max(1e-6,.1*near)*top]); return sp.factor(R(n)/R(d))
class Law:
    def __init__(s,text,used,cost=0.): s.text,s.used,s.cost=text,used,cost; s.f=eval(f"lambda {','.join(used)}: {text}",{"np":np,**{k:getattr(np,k) for k in("sqrt","exp","log","sin","cos","tanh")},"Abs":np.abs})
    def __call__(me,**v): return me.f(*[v[k] for k in me.used])
    def check(me,make,seed,wholes=40):
        """-> usual relative miss on wholes it has not seen"""
        from changes import table,NAMES; X,Y,_=table(make,seed,wholes); p=me(**{n:X[:,j] for j,n in enumerate(NAMES)}); return float(np.median(np.abs(p-Y)/(np.abs(Y)+1e-12)))
def known(store=None): r=store.facts.get("changes") if store else fact("changes"); return Law(r["text"],r["used"],r["cost"]) if r and r["on"] else None
def look(make,store,seed=1,wholes=100,sec=20.,log=print):
    """small wholes are asked: first everything of one kind is turned at once, to see what can only enter together; the rest is read like any other table"""
    from relation import understand,obeys; from changes import table,together,units,bare,NAMES; import sympy as sp
    t=time.process_time(); piv,E=units(together(make,seed)); X,Y,G=table(make,seed,wholes); Z,T,rest=bare(X,Y,piv,E); g=np.all(np.isfinite(Z),1)&np.isfinite(T)&(np.abs(X[:,3])>1e-9)&(np.abs(X[:,2])>1e-9); g&=np.abs(T)<1e4*np.quantile(np.abs(T[g]),.9); un=lambda j:"*".join([f"{NAMES[p]}**({E[j][i]:g})" for i,p in enumerate(piv) if E[j][i]]) or "1"
    names=["q%d"%i for i in range(len(rest))]; o=np.random.default_rng(seed).permutation(int(g.sum()))[:400]; best=None
    for see in (lambda:dict(e=obeys(Z[g][o],T[g][o],4,1e-7),how=[("a relation",)]),lambda:understand(Z[g],T[g],names,store,sec=sec,seed=seed)): # seen at once, or else looked at like any other table
        t1=time.process_time(); r=see(); r["cpu"]=time.process_time()-t1
        for near in (1e-2,1e-3,1e-5) if r["e"] else (): # numbers within reach of a plain one are tried as plain; other wholes say whether that is right
            text=str(clean(r["e"],names,near))
            for i,j in enumerate(rest): text=re.sub(rf"\b{names[i]}\b",f"({NAMES[j]}/({un(j)}))",text)
            text=str(sp.factor(sp.simplify(sp.sympify(f"({un(X.shape[1])})*({text})")))); L=Law(text,sorted(str(v) for v in sp.sympify(text).free_symbols)); L.new=L.check(make,seed+1000,20); best=L if best is None or L.new<best.new else best
            if best.new<1e-9: break
        if best and best.new<1e-6: break
    L=best; L.new=L.check(make,seed+2000); L.cost=time.process_time()-t; L.rows=len(Y); log(f"  units: {', '.join(NAMES[p] for p in piv)}; read in {r['cpu']:.1f} s ({', '.join(h[0] for h in r['how'])}): change = {L.text[:90]}   missed on new wholes by {L.new:.0e}"); return L
def find(make,store,frm="small wholes",seed=1,tries=6,want=1e-6,log=print):
    """look again with other wholes until what was found holds on wholes it did not see; what the failures cost is counted -> Law or None (then every change is solved in full)"""
    t=time.process_time()
    for i in range(tries):
        try: L=look(make,store,seed+10*i,log=log)
        except Exception as e: log(f"  (this look failed: {e!r})"[:120]); continue
        if L.new<want: L.cost,L.tries=time.process_time()-t,i+1; store.facts["changes"]=dict(text=L.text,used=L.used,cost=L.cost,on=True,held=1,failed=0,seen=[frm],rows=L.rows); return L
def trust(make,store,frm="small wholes",log=print):
    """the law, after it has been tried on a few wholes of this kind -> Law or None"""
    L=known(store)
    if L:
        m=L.check(make,77,6); r=store.facts["changes"]
        if m<1e-6: r["held"]+=1; r["seen"]=(r["seen"]+[frm])[-40:]; return L
        r["failed"]+=1; r["on"]=False; log(f"  the law of changes that was known misses by {m:.0e} here: put out of use")
    return find(make,store,frm,log=log)
