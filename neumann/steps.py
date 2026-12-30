"""A process that goes step by step in whole numbers: what is done at each step, when is it done otherwise, and when does it stop?
The same question as for a record in time, with a step in place of a moment: every quantity's next value is a law of the present ones, perhaps one of two, and something about the present state says which. What was read from a few small runs then runs on numbers of any size.
And a process that is known may come back in other clothes: where the old one adds, the new one multiplies. Then it is not learned but recognised, from a run or two."""
import itertools,time,json,numpy as np
OPS={"+":lambda a,b:a+b,"-":lambda a,b:a-b,"*":lambda a,b:a*b,"//":lambda a,b:a//b,"%":lambda a,b:a%b,"**":lambda a,b:a**b}
def ask(e,s):
    """an expression worked out in whole numbers of any size"""
    if isinstance(e,int): return e
    if isinstance(e,str): return s[int(e[1:])]
    a,b=ask(e[1],s),ask(e[2],s)
    if e[0] in("<","==","<="): return a<b if e[0]=="<" else a<=b if e[0]=="<=" else a==b
    if e[0] in("//","%") and b==0: raise ZeroDivisionError
    return OPS[e[0]](a,b)
def said(e,names): return str(e) if isinstance(e,int) else names[int(e[1:])] if isinstance(e,str) else f"({said(e[1],names)} {e[0]} {said(e[2],names)})"
size=lambda e:1 if not isinstance(e,tuple) else 1+size(e[1])+size(e[2])
def values(S,deep=2,most=60000):
    """everything that can be said of a state in a few operations, each different thing once, the plainest way -> [(expression, its value at every row)]"""
    d=S.shape[1]; base=[(f"x{j}",S[:,j]) for j in range(d)]+[(k,np.full(len(S),k)) for k in(0,1,2,3)]; seen={}; out=[]
    def put(e,v):
        v=np.asarray(v,np.int64); k=v.tobytes()
        if k in seen: return False
        seen[k]=e; out.append((e,v)); return True
    [put(*b) for b in base]; last=list(out)
    for _ in range(deep):
        new=[]
        for (a,u),(b,v) in itertools.chain(itertools.product(last,base),itertools.product(base,last)):
            for o in ("+","-","*","//","%"):
                if o in("+","*") and str(a)>str(b) and size(a)==size(b): continue
                with np.errstate(all="ignore"):
                    if o in("//","%"):
                        if np.any(v<=0): 
                            if not np.any(v>0) or not isinstance(b,str): continue
                            w=np.where(v>0,OPS[o](u,np.where(v>0,v,1)),-10**9) # said only where it can be done
                        else: w=OPS[o](u,v)
                    else: w=OPS[o](u,v)
                if np.abs(w).max()<2**50 and put((o,a,b),w): new.append(out[-1])
            if len(out)>most: return out
        last=new
    return out
def conditions(V,limit=70):
    """what may be true or false of a state"""
    W=sorted(V,key=lambda e:size(e[0]))[:limit]; o=[]
    for (a,u),(b,v) in itertools.permutations(W,2):
        if size(a)+size(b)>4: continue
        o+=[(size(a)+size(b),("<",a,b),u<v),(size(a)+size(b)+.5,("<=",a,b),u<=v)]
        if str(a)<str(b): o.append((size(a)+size(b),("==",a,b),u==v))
    return sorted(o,key=lambda c:c[0])
class Process:
    def __init__(s,names,laws,stop,how): s.names,s.laws,s.stop,s.how=names,laws,stop,how # laws: for each quantity (expression, None) or (expression, condition, other expression)
    def step(s,x): return [ask(l[0],x) if l[1] is None or ask(l[1],x) else ask(l[2],x) for l in s.laws]
    def run(s,x,most=10**6):
        x=[int(v) for v in x]; n=0
        while not ask(s.stop,x):
            x=s.step(x); n+=1
            if n>=most: return None
        return x
    def __str__(s): return "until "+said(s.stop,s.names)+": "+"; ".join(f"{n} becomes {said(l[0],s.names)}"+("" if l[1] is None else f" if {said(l[1],s.names)}, else {said(l[2],s.names)}") for n,l in zip(s.names,s.laws))
    def holds(s,runs):
        try: return all(all([int(v) for v in b]==s.step([int(v) for v in a]) and not ask(s.stop,[int(v) for v in a]) for a,b in zip(R[:-1],R[1:])) and ask(s.stop,[int(v) for v in R[-1]]) for R in runs)
        except ZeroDivisionError: return False
def learn(runs,names):
    """runs: states one after another, the last one is where it stopped -> Process or None"""
    w=len(names); A=np.concatenate([np.asarray(R[:-1],np.int64).reshape(-1,w) for R in runs]); B=np.concatenate([np.asarray(R[1:],np.int64).reshape(-1,w) for R in runs]); E=np.stack([np.asarray(R[-1],np.int64) for R in runs]); V=values(A); C=None; laws=[]; d=A.shape[1]; open_=[]
    for j in range(d):
        hit=[(size(e),str(e),e) for e,v in V if np.array_equal(v,B[:,j])]
        if not hit: # one operation more, looked at only for this answer
            for (a,u) in V:
                for (b,v) in V[:d+4]:
                    for o_ in "+ - * // %".split():
                        if o_ in("//","%") and np.any(v<=0): continue
                        if size(a)>2 and np.array_equal(OPS[o_](u,v),B[:,j]): hit.append((size(a)+size(b)+1,str(a),(o_,a,b)))
                if hit: break
        laws.append((min(hit)[2],None) if hit else None); open_+=[] if hit else [j]
    if open_: # one of two: whichever condition serves for all of them at once with the least said
        C=[c for c in conditions(V) if 0<c[2].sum()<len(A)]; best=None; one={j:[(e,v==B[:,j]) for e,v in V if size(e)<6] for j in open_}; one={j:sorted([z for z in L if z[1].any()],key=lambda z:size(z[0])) for j,L in one.items()}
        for c,e,t in C:
            cost=c; pick=[]
            for j in open_:
                a=next((z for z,k in one[j] if k[t].all()),None); b=next((z for z,k in one[j] if k[~t].all()),None)
                if a is None or b is None: break
                cost+=size(a)+size(b); pick.append((j,a,b))
            else:
                if best is None or cost<best[0]: best=(cost,e,pick)
            if best and c>best[0]: break
        if best is None: return None
        for j,a,b in best[2]: laws[j]=(a,best[1],b)
    Z=np.concatenate([A,E]); last=np.r_[np.zeros(len(A),bool),np.ones(len(E),bool)]; W=[(e,v) for e,v in values(Z,1)]; stop=next((e for _,e,t in conditions(W) if np.array_equal(t,last)),None)
    if stop is None: return None
    p=Process(names,laws,stop,"learned"); return p if p.holds(runs) else None
def dressed(e,up,mod=None):
    """the same expression where the quantities in `up` are no longer added but multiplied: a sum becomes a product, a double a square, nothing becomes one"""
    def kind(e): return isinstance(e,str) and int(e[1:]) in up or isinstance(e,tuple) and (kind(e[1]) or kind(e[2]))
    cut=lambda z:("%",z,mod) if mod else z
    def go(e):
        if not kind(e): return e
        if isinstance(e,str): return e
        a,b=e[1],e[2]
        if e[0]=="+" and kind(a) and kind(b): return cut(("*",go(a),go(b)))
        if e[0]=="*" and kind(b) and isinstance(a,int): a,b=b,a
        if e[0]=="*" and isinstance(b,int) and b>0: z=go(a); o=z; [o:=("*",o,z) for _ in range(b-1)]; return cut(o)
        if e[0]=="*" and not kind(b): return cut(("**",go(a),b)) # as often as something else says
        if e[0]=="*" and not kind(a): return cut(("**",go(b),a))
        raise ValueError
    return go(e)
def recognise(runs,names,known):
    """a run or two of something new: is it a process that is known, under other names, in another order, or with another way of putting things together?"""
    d=len(names)
    for p in known:
        n=len(p.names)
        for m in itertools.permutations(range(d),n): # quantity i of the known one is quantity m[i] here; one that stays the same may be what is counted around
            rest=[j for j in range(d) if j not in m]
            if len(rest)>1 or rest and any(int(R[0][rest[0]])!=int(r[rest[0]]) for R in runs for r in R): continue
            for k in range(n+1):
                for up in itertools.combinations(range(n),k):
                    if rest and not up: continue
                    try: L=[tuple(None if e is None else dressed(e,set(up),f"x{n}" if rest else None) if q!=1 else e for q,e in enumerate(l)) for l in p.laws]; [None for l in p.laws if len(l)>2 and l[1] is not None and up and dressed(l[1],set())]
                    except ValueError: continue
                    move=lambda e:e if isinstance(e,int) or e is None else (f"x{m[int(e[1:])]}" if int(e[1:])<n else f"x{rest[0]}") if isinstance(e,str) else (e[0],move(e[1]),move(e[2]))
                    laws=[None]*d
                    for i,l in enumerate(L): laws[m[i]]=tuple(move(e) for e in l)
                    for j in rest: laws[j]=(f"x{j}",None)
                    q=Process(names,laws,move(p.stop),f"known: {p.how if p.how!='learned' else 'the process of '+', '.join(p.names)}"+(f", where {', '.join(names[m[i]] for i in up)} {'are' if len(up)>1 else 'is'} multiplied instead of added" if up else ""))
                    if q.holds(runs): return q
    return None
def kept(p): return dict(names=p.names,laws=p.laws,stop=p.stop,how=p.how)
def again(z):
    t=lambda e:tuple(t(v) for v in e) if isinstance(e,list) else e; return Process(z["names"],[t(l) for l in z["laws"]],t(z["stop"]),z["how"])
