"""What was understood once is a thing to do, not only a thing to know: its form, with the numbers left open, is laid on what is seen now, and in a twentieth of a thousandth of a second it is known whether it fits. Every law leaves its whole form and the forms of its parts that stand apart, all said in one way (sayings.summed), so that a part of a table of rates and a term in the change of a cell are the same thing met twice.
What takes many numbers to say may only be a way of drawing one curve: it is not laid on others before it was met twice.
A form keeps how often it was met and where, and how large its quantities were then, so that its numbers can be carried over to other sizes and other units."""
import math,itertools,numpy as np
from core import value,fit
from store import num
from sayings import summed,pieces,blank,said,loose
def own(e): return sum(1 for t in e.split() if num.match(t) and t not in("1.0","-1.0"))
def named(e,to): return " ".join(to[int(t[1:])] if t[0]=="x" and t[1:].isdigit() else t for t in e.split())
def told(P): return " ".join(f"{said(m)} {float(c)!r} *"+(" +" if i else "") for i,(m,c) in enumerate(P.items()))
def key(P,Q):
    """the same for everything of this form, and the order of quantities in which it is so"""
    o=[]
    for a in itertools.permutations(range(len(Q))):
        to=dict(zip(Q,a)); o.append((str(sorted(str(sorted((repr(b),tuple(to[v] for v in n)) for b,n in map(blank,pieces(m)))) for m in P)),a))
    k,a=min(o); return k,[q for _,q in sorted(zip(a,Q))]
def forms(e,held=None):
    """a law's own form, and those of its terms and of what in them stands apart -> [(key, formula of x0.., which quantity is which)]"""
    P={m:c for m,c in summed(e).items() if abs(c)>0 and np.isfinite(c)}; o={}; G=[P]+[{m:c} for m,c in P.items() if len(P)>1]+[{p:1.} for m in P for p in pieces(m)]
    for p in G:
        Q=sorted({t for t in told(p).split() if t[0]=="x" and t[1:].isdigit()},key=lambda v:int(v[1:]))
        if not 0<len(Q)<5 or len(p)>8 or not any(not isinstance(b,str) for m in p for b,_ in m) and len(p)<2 and len(Q)<2 and p is not P: continue
        k,q=key(p,Q); to=[None]*9
        for i,v in enumerate(q): to[int(v[1:])]=f"x{i}"
        if k not in o: o[k]=(k,named(told(p),to),[int(v[1:]) for v in q])
        if len(Q)>1 and len(p)==1 and held is not None: # and for whoever holds one of its quantities still
            for v in Q:
                for k_,f_,q_ in forms(" ".join(repr(held[int(v[1:])]) if t==v else t for t in told(p).split()),held): o.setdefault(k_,(k_,f_,q_))
    return list(o.values())
def keep(store,e,X,frm):
    """a law that proved itself leaves its forms"""
    F=store.facts.setdefault("forms",{})
    try: L=forms(e,[float(np.median(X[:,j])) for j in range(X.shape[1])])
    except Exception: return
    for k,f,q in L:
        z=F.setdefault(k,dict(e=f,d=len(q),k=own(f),at=[float(np.median(np.abs(X[:,j])))+1e-300 for j in q],seen=[]))
        if frm not in z["seen"]: z["seen"].append(frm)
def recall(X,Y,w,store,price,free=False,limit=400):
    """every form of as many quantities that was ever met, laid on these rows. price: (mean square missed, formula, how often met) -> what it costs to believe it -> [(price, mean square missed, formula, form)], the cheapest first. free: what stands apart from it is open as well"""
    d=X.shape[1]; F=[(k,z) for k,z in (store.facts.get("forms",{}) if store else {}).items() if z["d"]==d and (z["k"]<4 or len(z["seen"])>1)]; F.sort(key=lambda z:-len(z[1]["seen"])); o=[]; i=np.unique(np.linspace(0,len(Y)-1,min(len(Y),160)).astype(int)); X_,Y_,w_=X[i],Y[i],w[i]; med=np.median(np.abs(X),0)+1e-300; n=0
    for k,z in F:
        best=None
        for a in itertools.permutations(range(d)):
            if n>limit*6: break
            s=np.array(z["at"])/med[list(a)]; U=X_[:,list(a)]*s # quantity i of the form is quantity a[i] here, in the size it had then
            for e0 in (z["e"],) if z["k"]<2 else (z["e"]," ".join(repr(float(t)*3) if num.match(t) and t not in("1.0","-1.0") else t for t in z["e"].split())):
                n+=1; v=value(U,e0)
                if not np.all(np.isfinite(v)): continue
                if free: b=np.linalg.lstsq(np.stack([v*w_,w_],1),Y_*w_,rcond=None)[0]; f,e=fit(U,Y_,f"{e0} {float(b[0])!r} * {float(b[1])!r} +",40,w_)
                else: c=float((v*w_*w_)@Y_/((v*w_)@(v*w_)+1e-300)); f,e=fit(U,Y_,f"{e0} {c!r} *",40,w_)
                if np.isfinite(f) and (best is None or f<best[0]): best=(f,e,a,s)
        if best: o.append((price(best[0],best[1],len(z["seen"])),best,k,z))
    o.sort(key=lambda z:z[0]); out=[]
    for f,(_,e,a,s),k,z in o[:5]:
        to=[f"x{j} {float(q)!r} *" for j,q in zip(a,s)]; e=named(e,to)
        try: e=told(summed(e))
        except Exception: pass
        f,e=fit(X,Y,e,60,w); p=value(X,e)
        if np.all(np.isfinite(p)): f=float(np.mean(((p-Y)*w)**2)); out.append((price(f,e,len(z["seen"])),f,e,z))
    return sorted(out,key=lambda z:z[0])
