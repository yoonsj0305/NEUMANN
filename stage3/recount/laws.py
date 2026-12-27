"""An interpreter for the laws printed by mid1.cpp, written from the contract and the printed form only, to re-run every answer without trusting the program that gave it."""
import re
CAP=10**6; bad=-1
def op(o,a,b=0):
    if a<0 or b<0: return bad
    if o in("div","mod") and b==0: return bad
    v={"inc":lambda:a+1,"dec":lambda:max(a-1,0),"dbl":lambda:2*a,"half":lambda:a//2,"sq":lambda:a*a,"add":lambda:a+b,"sub":lambda:max(a-b,0),"mul":lambda:a*b,"div":lambda:a//b,"mod":lambda:a%b,"max":lambda:max(a,b),"min":lambda:min(a,b),"eq":lambda:int(a==b),"gt":lambda:int(a>b)}[o]()
    return bad if v>CAP else v
def rotl(a,b): return a[1:]+a[:1]
L={"rev":lambda a,b:a[::-1],"sort":lambda a,b:sorted(a),"tail":lambda a,b:a[1:],"init":lambda a,b:a[:-1],"evens":lambda a,b:a[::2],"odds":lambda a,b:a[1::2],"rotl":rotl,"rotr":lambda a,b:a[-1:]+a[:-1],"dup":lambda a,b:[t for t in a for _ in(0,1)],"dedup":lambda a,b:list(dict.fromkeys(a)),"head":lambda a,b:a[:1],"last":lambda a,b:a[-1:],"cat":lambda a,b:a+b,
   "il":lambda a,b:[t for i in range(max(len(a),len(b))) for t in a[i:i+1]+b[i:i+1]]}
class P:
    def __init__(s,t): s.t=re.findall(r"scan[01]|[A-Za-z]+|\d+|\+\+|->|[()\[\]<>,@]",t); s.i=0
    def pk(s): return s.t[s.i] if s.i<len(s.t) else None
    def nx(s,w=None):
        x=s.t[s.i]; s.i+=1; assert w is None or x==w,(w,x,s.t); return x
    def lst(s):
        n=s.nx()
        if n=="xs": return("xs",)
        s.nx("("); a=s.lst(); b=None
        if s.pk()==",": s.nx(); b=s.lst()
        s.nx(")"); return(n,a,b)
    def ex(s):
        n=s.nx()
        if n in("x","u"): return(n,)
        if n.isdigit(): return("c",int(n))
        if n[:4]=="scan": s.nx("["); a=s.ex(); s.nx("]"); return("s",int(n[4]),a)
        if n in("F","L"):
            q=("xs",)
            if s.pk()=="@": s.nx(); q=s.lst()
            s.nx("<"); a=s.ex(); s.nx(">"); return(n,q,a)
        s.nx("("); a=s.ex(); b=None
        if s.pk()==",": s.nx(); b=s.ex()
        s.nx(")"); return("o",n,a,b)
    def frame(s):
        o=[]
        while True:
            w=s.pk()
            if w=="keep":
                s.nx(); q=s.lst(); v=("x",)
                if s.pk()=="value": s.nx(); v=s.ex()
                s.nx("where"); o.append(("K",q,v,s.ex()))
            elif w=="each":
                s.nx(); s.nx("of"); q=s.lst(); s.nx("->"); e=[]
                while s.pk() not in(None,"++"): e.append(s.ex())
                o.append(("M",q,e))
            elif w=="answer": 
                for z in("answer","of","length"): s.nx(z)
                n=s.ex()
                for z in("at","each","place"): s.nx(z)
                o.append(("A",n,s.ex()))
            elif w=="[": s.nx(); e=s.ex(); s.nx("]"); o.append(("S",e))
            else: o.append(("Q",s.lst()))
            if s.pk() is None: return o
            s.nx("++")
def lst(t,x): return list(x) if t[0]=="xs" else L[t[0]](lst(t[1],x),lst(t[2],x) if t[2] else None)
def free(e): return e[0]=="u" or (e[0]=="o" and (free(e[2]) or (e[3] is not None and free(e[3]))))      # reads its own previous row
def col(e,rows,x):
    k=e[0]; n=len(rows)
    if k=="x": return rows
    if k=="c": return [e[1]]*n
    if k=="o": a=col(e[2],rows,x); b=col(e[3],rows,x) if e[3] else [0]*n; return [op(e[1],p,q) for p,q in zip(a,b)]
    if k=="s":
        u=e[1]; o=[]; memo={}
        def at(f,r,u):
            if f[0]=="u": return u
            if not free(f):
                if id(f) not in memo: memo[id(f)]=col(f,rows,x)
                return memo[id(f)][r]
            return op(f[1],at(f[2],r,u),at(f[3],r,u) if f[3] else 0)
        for r in range(n): u=at(e[2],r,u); o.append(u)
        return o
    a=col(e[2],lst(e[1],x),x); w=(e[2][1] if k=="L" and e[2][0]=="s" else 0) if not a else a[0] if k=="F" else a[-1]; return [w]*n
def run(f,x):
    """None when some value does not exist"""
    o=[]
    for p in f:
        if p[0]=="Q": o+=lst(p[1],x)
        elif p[0]=="S": o+=col(p[1],[-1],x)
        elif p[0]=="K":
            r=lst(p[1],x); w=col(p[2],r,x); k=col(p[3],r,x)
            if any(a<0 or b<0 for a,b in zip(w,k)): return None
            o+=[a for a,b in zip(w,k) if b]
        elif p[0]=="M": r=lst(p[1],x); o+=[v for z in zip(*[col(e,r,x) for e in p[2]]) for v in z]
        else:
            n=col(p[1],[-1],x)[0]
            if not 0<=n<=300: return None
            o+=col(p[2],[-1]*n,x)
    return None if any(v<0 for v in o) else o
def parts(f): return [e for p in f for e in({"Q":[],"S":p[1:2],"K":p[2:4],"M":p[2] if p[0]=="M" else [],"A":p[1:3]}[p[0]])]
def subs(e):
    yield e
    for a in e[1:]:
        if isinstance(a,tuple) and a and a[0] in("x","u","c","o","s","F","L"): yield from subs(a)
def ops(e): return sum(s[0] in("o","F","L") for s in subs(e))
def skel(e):
    """the law with its constants and list sources left open"""
    k=e[0]; return "#" if k=="c" else k if k in "xu" else f"s[{skel(e[2])}]" if k=="s" else f"{k}<{skel(e[2])}>" if k in "FL" else f"{e[1]}({skel(e[2])}"+(","+skel(e[3]) if e[3] else "")+")"
