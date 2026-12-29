"""Laws for one phenomenon under many conditions: what is common, what differs, and how sure that is."""
import ctypes as ct,numpy as np,os,time,math,re; H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/many.so"); D=ct.c_double; DP=ct.POINTER(D); IP=ct.POINTER(ct.c_int); I=ct.c_int; S_=ct.c_char_p
L.many_search.restype=ct.c_long; L.many_search.argtypes=[I,I,I,DP,DP,DP,IP,I,DP,DP,DP,IP,IP,I,S_,S_,D,I,I,I,D,I,S_,I]
L.many_fit.restype=D; L.many_fit.argtypes=[I,I,I,DP,DP,DP,IP,S_,I,I,DP,DP,S_,I,DP]; L.many_value.argtypes=[I,I,I,DP,IP,S_,DP]
UN=["sq","sqrt","exp","log","tanh","inv","sin","cos"]; OPS=["sq","sqrt","exp","log","tanh","inv"]; BI=["+","*","/","^","min","max"]
f_=lambda a:np.ascontiguousarray(a,dtype=np.float64); i_=lambda a:np.ascontiguousarray(a,dtype=np.int32); p=lambda a:None if a is None else a.ctypes.data_as(DP); q=lambda a:None if a is None else a.ctypes.data_as(IP)
def search(x,y,c,xv,yv,cv,G,sec,ops=OPS,seeds=(),parts=(),w=None,wv=None,maxl=34,kmax=4,region=True,noise=0.,seed=0):
    x,y,xv,yv=map(f_,(x,y,xv,yv)); c,cv=i_(c),i_(cv); w=None if w is None else f_(w); wv=None if wv is None else f_(wv); o=i_([10+UN.index(k) for k in ops]); cap=1<<22; b=ct.create_string_buffer(cap)
    n=L.many_search(len(y),x.shape[1],G,p(x),p(y),p(w),q(c),len(yv),p(xv),p(yv),p(wv),q(cv),q(o),len(o),"\n".join(seeds).encode(),"\n".join(parts).encode(),sec,maxl,kmax,int(region),noise,seed,b,cap); F=[]
    for l in b.value.decode().splitlines(): a=l.split("\t"); F.append(dict(n=int(a[0]),f=float(a[1]),v=float(a[2]),s=float(a[3]),e=a[4].strip()))
    return F,n
def fit(x,y,c,G,e,its=100,w=None,mu=None,pr=None,cov=False):
    x,y,c=f_(x),f_(y),i_(c); w=None if w is None else f_(w); b=ct.create_string_buffer(1<<20); k=0 if mu is None else len(mu); mu=None if mu is None else f_(mu); pr=None if pr is None else f_(pr); C=np.zeros(400) if cov else None
    f=L.many_fit(len(y),x.shape[1],G,p(x),p(y),p(w),q(c),e.encode(),its,k,p(mu),p(pr),b,1<<20,p(C)); e=b.value.decode().strip(); return (f,e,C) if cov else (f,e)
def value(x,c,G,e): x,c=f_(x),i_(c); o=np.zeros(len(x)); return o if not len(x) or L.many_value(len(x),x.shape[1],G,p(x),q(c),e.encode(),p(o)) else np.full(len(x),np.nan)
def nmse(a,b): a=np.where(np.isfinite(a),a,1e6); return float(np.mean((a-b)**2)/np.var(b))
isn=lambda t:t[0]=="{" or t[0]=="?" or bool(re.match(r"^-?[\d.]",t))
def shape(e): return " ".join(("?" if t[0] in "{?" else "#") if isn(t) else t for t in e.split())
def varying(e): return np.array([[float(z) for z in t[1:-1].split(",")] for t in e.split() if t[0]=="{"]) # numbers that differ x conditions
def with_(e,V): V=iter(V); return " ".join("{"+",".join(f"{z:.9g}" for z in next(V))+"}" if t[0]=="{" else t for t in e.split())
def regroup(e,G,mu=None): # the same law for another set of conditions
    V=varying(e); mu=iter((V.mean(1) if len(V) else ()) if mu is None else mu); return " ".join(f"?{next(mu):.9g}" if t[0] in "{?" else t for t in e.split())
def tree(e):
    s=[]
    for t in e.split():
        if t in BI: b=s.pop(); a=s.pop(); s.append((t,a,b))
        elif t in UN: s.append((t,s.pop()))
        else: s.append(t)
    return s[0]
def post(t): return t if isinstance(t,str) else " ".join(post(c) for c in t[1:])+" "+t[0]
def say(e,names,sx=None,lab="abcdefghijklmnopqrstuvw"):
    """common numbers are written out; what differs per condition is a letter"""
    k=[0]
    def go(t):
        if isinstance(t,str):
            if t[0]=="x": j=int(t[1:]); return names[j] if sx is None else f"({names[j]}/{sx[j]:.4g})"
            if t[0] in "{?": k[0]+=1; return f"{lab[k[0]-1]}ᵢ"
            return f"{float(t):.4g}"
        a=[go(c) for c in t[1:]]; o=t[0]
        return f"({a[0]} + {a[1]})" if o=="+" else f"{a[0]}·{a[1]}" if o=="*" else f"{a[0]}/({a[1]})" if o=="/" else f"({a[0]})^({a[1]})" if o=="^" else f"{o}({a[0]}, {a[1]})" if o in("min","max") else f"({a[0]})²" if o=="sq" else f"1/({a[0]})" if o=="inv" else f"{o}({a[0]})"
    return go(tree(e))
