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
def same(X,D,store,table,most=120):
    """has just this been met before, numbers and all? D: the answer, or the change of each quantity -> [(mean share missed, laws)], the nearest first; the laws of as many quantities, in the order they had (two in either)"""
    o=[]; d=X.shape[1]; i=np.unique(np.linspace(0,len(X)-1,min(len(X),most)).astype(int)); X,D=X[i],D[i]; v=D.var(0)+1e-300
    for z in (store.facts.get("sayings",[]) if store else []):
        L=[e for e in z["laws"] if e]
        if bool(z.get("table"))!=table or (z["table"]!=d if table else len(L)!=d or len(z["laws"])!=d) or any(" F" in e for e in L): continue
        for a in itertools.permutations(range(d)) if d<3 else [tuple(range(d))]:
            f=0.
            for j,e in enumerate(L): # quantity j of then is quantity a[j] now
                p=value(X[:,list(a)],e); t=0 if table else a[j]; f+=float(np.mean((p-D[:,t])**2)/v[t])/len(L) if np.all(np.isfinite(p)) else 9.
                if f>.5: break
            else:
                n=[named(e,[f"x{k}" for k in a]) for e in L]; o.append((f,n if table else [n[a.index(j)] for j in range(d)]))
    return sorted(o,key=lambda z:z[0])[:3]
def recall(X,Y,w,store,price,free=False,limit=400,fewer=False,best_=5,only=None):
    """every form of as many quantities that was ever met, laid on these rows. price: (mean square missed, formula, how often met) -> what it costs to believe it -> [(price, mean square missed, formula, form)], the cheapest first. free: what stands apart from it is open as well. fewer: the law of a change need not hold all quantities"""
    d=X.shape[1]; F=[(k,z) for k,z in (store.facts.get("forms",{}) if store else {}).items() if (only is None or k in only) and (z["d"]==d or fewer and z["d"]<d) and (z["k"]<4 or len(z["seen"])>1)]; F.sort(key=lambda z:-len(z[1]["seen"])); o=[]; i=np.unique(np.linspace(0,len(Y)-1,min(len(Y),160)).astype(int)); X_,Y_,w_=X[i],Y[i],w[i]; med=np.median(np.abs(X),0)+1e-300; n=0
    Q=[] # first as they are, only their size open; the nearest of them are then bent to fit, and the best of those once more
    one=np.ones(len(Y_)); yw=Y_*w_; y0=yw-w_*(w_@yw)/(w_@w_); ww=w_/np.linalg.norm(w_)
    for m,(k,z) in enumerate(F):
        t=z["e"].split(); E0=(z["e"],) if z["k"]<2 else (z["e"]," ".join(repr(float(u)*3) if num.match(u) and u not in("1.0","-1.0") else u for u in t))
        for a in itertools.permutations(range(d),z["d"]):
            if n>limit*12: break
            s=np.array(z["at"])/med[list(a)]; U=X_[:,list(a)]*s # quantity i of the form is quantity a[i] here, in the size it had then
            for e0 in E0:
                n+=1; v=value(U,e0)*w_
                if not np.all(np.isfinite(v)): continue
                v_=v-ww*(ww@v) if free else v; q=float(v_@v_); r=(y0 if free else yw); c=float(v_@r)/(q+1e-300); f=float(np.mean((r-c*v_)**2)) if q>0 else np.inf
                if np.isfinite(f): Q.append((f,m,a,s,e0,c,float((w_@(yw-c*v))/(w_@w_)) if free else 0.))
    Q.sort(key=lambda z:z[0]); B={}
    def bend(z,its):
        f,m,a,s,e0,c,b=z; f,e=fit(X_[:,list(a)]*s,Y_,(f"{e0} {c!r} * {b!r} +" if free else f"{e0} {c!r} *") if its<20 else e0,its,w_); return (f,m,a,s,e)
    G=[z for z in Q if F[z[1]][1]["k"]<1 and not free][:6]+Q[:90]; G=sorted((g for g in (bend(z,8) for z in G) if np.isfinite(g[0])),key=lambda g:price(g[0],g[4],len(F[g[1]][1]["seen"])))
    for g in G[:16]:
        f,m,a,s,e=bend(g+(0.,0.),40); k,z=F[m]
        if np.isfinite(f) and (m not in B or f<B[m][0]): B[m]=(f,e,a,s)
    o=[(price(b[0],b[1],len(F[m][1]["seen"])),b,F[m][0],F[m][1]) for m,b in B.items()]
    o.sort(key=lambda z:z[0]); out=[]
    for f,(_,e,a,s),k,z in o[:best_]:
        to=[f"x{j} {float(q)!r} *" for j,q in zip(a,s)]; e=named(e,to)
        try: e=told(summed(e))
        except Exception: pass
        f,e=fit(X,Y,e,60,w); p=value(X,e)
        if np.all(np.isfinite(p)): f=float(np.mean(((p-Y)*w)**2)); out.append((price(f,e,len(z["seen"])),f,e,z))
    return sorted(out,key=lambda z:z[0])
def changes(X,D,store,most=3):
    """the law of each change, recalled: D: the changes as a smooth look has them, which is worth little where the look bends most; so this only says what is worth putting to work -> for each [(term, how much)] of a few laws"""
    o=[]
    if not store or not store.facts.get("forms"): return [[] for _ in range(D.shape[1])]
    i=np.unique(np.linspace(0,len(X)-1,min(len(X),600)).astype(int)); m=len(store.facts["forms"])
    for y in D.T:
        y=y[i]; w=np.full(len(i),1/(np.std(y)+1e-300)); L=recall(X[i],y,w,store,lambda f,e,k:40*math.log(f+3e-4)+3.8*own(e)+math.log(1+m/k),limit=60,fewer=True,best_=most); c=[]
        for _,f,e,_ in L:
            try: c+=[[(said(m_),float(b)) for m_,b in summed(e).items()]] if f<.3 else []
            except Exception: pass
        o.append(c)
    return o
# ---------------------------------------------------------------- what was seen, and what is thought of it now
def whole(e):
    """the key of a law's own form"""
    try: P={m:c for m,c in summed(e).items() if abs(c)>0 and np.isfinite(c)}; return key(P,sorted({t for t in told(P).split() if t[0]=="x" and t[1:].isdigit()},key=lambda v:int(v[1:])))[0]
    except Exception: return None
def given(store,frm,e):
    """from whom its forms were: those who had each of them first"""
    F=store.facts.get("forms",{})
    try: return sorted({F[k]["seen"][0] for k,_,_ in forms(e) if k in F and F[k]["seen"][0]!=frm})
    except Exception: return []
def trace(store,frm,X,Y,sg,e,most=400):
    """a few of the rows stay with what was thought of them, until another has said the same: so a thought can be taken back. e: the law, or None"""
    T=store.facts.setdefault("traces",[]); T[:]=[z for z in T if z["frm"]!=frm]; i=np.random.default_rng(0).permutation(len(Y))[:most]
    T.append(dict(frm=frm,X=np.round(X[i],9).tolist(),Y=Y[i].tolist(),sg=float(sg),e=e,by=given(store,frm,e) if e else [],met=0 if e is None else len(store.facts.get("forms",{}))))
def forget(store,frm,but=()):
    """a law is no longer believed: what only it had taught goes with it -> the forms that are gone"""
    F=store.facts.get("forms",{}); gone=[]
    for k in list(F):
        if frm in F[k]["seen"] and k not in but: F[k]["seen"].remove(frm); gone+=[] if F[k]["seen"] else [k]
    for k in gone: del F[k]
    return gone
def reread(store):
    """what was learned since is laid on what was seen before -> [(trace, what it now seems to be or None if it is not even what was thought, misses per row)]. Each form is laid on each trace once"""
    F=store.facts.get("forms",{}); K=list(F); T=store.facts.get("traces",[]); o=[]; keep_=[]
    for z in T:
        X,Y=np.array(z["X"]),np.array(z["Y"]); n=len(Y); w=np.full(n,1/z["sg"]); ln=.75*math.log(3*n); k_=whole(z["e"]) if z["e"] else None
        price=lambda f,e,k:n*(.5*f if f<=1 else .5*(1+math.log(f)))+ln*own(e)+math.log(1+len(F)/k); off=lambda e:(lambda p:float(np.mean(((p-Y)*w)**2)) if np.all(np.isfinite(p)) else np.inf)(value(X,e)); f0=off(z["e"]) if z["e"] else np.inf
        if f0<2.5 and k_ in F and len(F[k_]["seen"])>1: continue # another says the same, and so do its rows: it needs no witness any more
        keep_.append(z)
        new=set(K[min(z["met"],len(K)):]); z["met"]=len(K); L=recall(X,Y,w,store,price,only=new) if new else []
        if L and L[0][1]<1.5 and L[0][0]<(price(f0,z["e"],1)-3 if z["e"] else np.inf): o.append((z,L[0][2],L[0][1]))
        elif z["e"] and f0>2.5: o.append((z,None,f0))
    T[:]=keep_; return o
