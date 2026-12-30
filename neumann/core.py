"""What everything here stands on: tables, the exact side, how a law is judged and said."""
import ctypes as ct,numpy as np,os,json,sys,time,math; H=os.path.dirname(os.path.abspath(__file__)); os.path.exists(H+"/exact.so") or os.system("bash "+H+"/build.sh"); L=ct.CDLL(H+"/exact.so"); D=ct.c_double; DP=ct.POINTER(D)
L.cpu_.restype=D; L.search.restype=ct.c_long; L.fit.restype=D; L.concept_add.argtypes=[D,D,ct.c_int,DP,DP]
L.search.argtypes=[ct.c_int,ct.c_int,DP,DP,DP,ct.c_int,DP,DP,DP,ct.POINTER(ct.c_int),ct.c_int,ct.c_char_p,ct.c_char_p,D,D,ct.c_int,ct.c_int,ct.c_char_p,ct.c_int]
L.fit.argtypes=[ct.c_int,ct.c_int,DP,DP,DP,ct.c_char_p,ct.c_int,ct.c_char_p,ct.c_int]; L.value.argtypes=[ct.c_int,ct.c_int,DP,ct.c_char_p,DP]
L.walk.argtypes=[ct.c_int]*6+[DP]*3+[ct.c_char_p,ct.c_int,DP,ct.c_int,DP]
OPS=dict(sq=10,cube=11,sqrt=12,exp=13,log=14,sin=15,cos=16,tanh=17,abs=18,inv=19); CAP=1<<20
def arr(a): return np.ascontiguousarray(a,dtype=np.float64)
def p(a): return None if a is None else a.ctypes.data_as(DP)
def ids(ops): return [OPS[o] if o in OPS else 30+int(o[1:]) for o in ops]
def search(x,y,xv,yv,ops,sec,seeds=(),parts=(),w=None,wv=None,floor=1e-20,maxl=36,seed=0):
    x,y,xv,yv=map(arr,(x,y,xv,yv)); w=None if w is None else arr(w); wv=None if wv is None else arr(wv); o=ids(ops); b=ct.create_string_buffer(CAP)
    n=L.search(len(y),x.shape[1],p(x),p(y),p(w),len(yv),p(xv),p(yv),p(wv),(ct.c_int*len(o))(*o),len(o),"\n".join(seeds).encode(),"\n".join(parts).encode(),sec,floor,maxl,seed,b,CAP)
    F=[]
    for l in b.value.decode().splitlines(): a=l.split("\t"); F.append(dict(n=int(a[0]),f=float(a[1]),v=float(a[2]),e=a[3].strip()))
    return F,n
def fit(x,y,e,its=100,w=None): x,y=arr(x),arr(y); w=None if w is None else arr(w); b=ct.create_string_buffer(CAP); f=L.fit(len(y),x.shape[1],p(x),p(y),p(w),e.encode(),its,b,CAP); return f,b.value.decode().strip()
def value(x,e): x=arr(x); o=np.zeros(len(x)); return o if L.value(len(x),x.shape[1],p(x),e.encode(),p(o)) else np.full(len(x),np.nan)
def walk(F,U0,th,h,sub=1,j=None,S=None):
    """laws F put to work on many rows at once -> (rows, moments, quantities)"""
    n,d=U0.shape; m=h.shape[1]+1; h,U0,th=arr(h),arr(U0),arr(th.reshape(n,-1)); S=None if S is None else arr(S); o=np.zeros((n,m,d)); return o if L.walk(n,d,th.shape[1],m,sub,len(h),p(h),p(U0),p(th),"\n".join(F).encode(),-1 if j is None else j,p(S),0 if S is None else S.shape[2],p(o)) else np.full((n,m,d),1e9)
def nmse(a,b): return float(np.mean((a-b)**2)/np.var(b))
U1=set(OPS)
def tree(e):
    s=[]
    for t in e.split():
        if t in "+*/^": b=s.pop(); a=s.pop(); s.append((t,a,b))
        elif t in U1 or (t[0]=="F" and t[1:].isdigit()): s.append((t,s.pop()))
        elif t[0]=="x" and t[1:].isdigit(): s.append(t)
        else: s.append(float(t))
    return s[0]
def post(t): return t if isinstance(t,str) else repr(t) if isinstance(t,float) else " ".join(post(c) for c in t[1:])+" "+t[0]
def say(t,names,d=4):
    if isinstance(t,str) and t[0]!="(": t=tree(t) if " " in t or t[0]!="x" else t
    if isinstance(t,str): return names[int(t[1:])]
    if isinstance(t,float): return f"{t:.{d}g}"
    a=[say(c,names,d) if not isinstance(c,str) else names[int(c[1:])] for c in t[1:]]
    if t[0]=="+": return f"({a[0]} + {a[1]})"
    if t[0]=="^": return f"({a[0]})^{a[1]}"
    if t[0] in "*/": return f"{a[0]}{'·' if t[0]=='*' else '/'}{a[1] if t[0]=='*' or not isinstance(t[2],tuple) or t[2][0] not in '*/' else '('+a[1]+')'}"
    return {"sq":f"({a[0]})²","cube":f"({a[0]})³","inv":f"1/({a[0]})","abs":f"|{a[0]}|"}.get(t[0],f"{t[0]}({a[0]})")
def calm(e):
    """turns inside sin and cos are only told up to a full circle"""
    def go(t):
        if not isinstance(t,tuple): return t
        t=(t[0],)+tuple(go(c) for c in t[1:])
        if t[0] in("sin","cos") and isinstance(t[1],tuple) and t[1][0]=="+":
            a,b=t[1][1:]; 
            if isinstance(a,float): a=math.remainder(a,2*math.pi)
            if isinstance(b,float): b=math.remainder(b,2*math.pi)
            return (t[0],("+",a,b))
        return t
    return post(go(tree(e)))
def strain(e):
    """a number far from one, in variables measured by their own size, has to be known very exactly: that is said too"""
    return sum(max(0.,math.log10(abs(float(t))/15)) for t in e.split() if t[-1].isdigit() and t[0] not in "xF" and float(t)!=0)
def bits(F,n): # shorter is better unless the fit pays for it: one choice from a front
    return min(F,key=lambda r:.5*n*math.log(r["f"]+1e-18)+1.2*r["n"]*math.log(2)*2)
def official(d):
    R=os.environ.get("LLMSR","/home/claude/deep-symbolic-mathematics/llm-sr/data"); o={}
    for f in("train","test_id","test_ood"): a=np.genfromtxt(f"{R}/{d}/{f}.csv",delimiter=",",names=True); N=a.dtype.names; o[f]=(np.stack([a[n] for n in N[:-1]],1),a[N[-1]])
    return o,list(N[:-1]),N[-1]
