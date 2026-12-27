"""Problems of the old generator (loop2.make_world: rand_prog), with the hidden operation standing exactly once. The learner gets questions and answers only."""
import ctypes as ct,random,os,json; H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/un.so"); IP=ct.POINTER(ct.c_int); L.cpu_.restype=ct.c_double; L.joint_.restype=ct.c_double; L.joint_.argtypes=[ct.c_int,ct.c_double,ct.c_int,ct.c_int,ct.c_double,ct.c_double]; L.settle_.argtypes=[ct.c_double,IP,ct.c_int,ct.c_int,ct.c_void_p,IP,ct.c_void_p]; L.add_.argtypes=[ct.c_int,IP]; L.tell_.argtypes=[ct.c_int,IP]; L.plain_.argtypes=[ct.c_int,IP]; L.use_.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,IP,IP,ct.c_char_p]; L.mrun.argtypes=[ct.c_void_p,ct.c_int,IP,IP]; L.rank_.restype=ct.c_double; L.rank_.argtypes=[ct.c_int,ct.c_int,ct.c_void_p]; L.belief_.restype=ct.c_double; L.cand_.argtypes=[ct.c_int,ct.c_int,ct.c_char_p,ct.c_int]
cpu=L.cpu_; UN="rev sort tail init evens odds rotl rotr dup dedup head last inc".split()
def ints(v): return (ct.c_int*max(1,len(v)))(*v)
def flat(*ls): a=[]; [a.extend((len(x),*x)) for l in ls for x in l]; return ints(a)
def one(o,x):
    n=len(x); return {"rev":lambda:x[::-1],"sort":lambda:tuple(sorted(x)),"tail":lambda:x[1:],"init":lambda:x[:-1],"evens":lambda:x[::2],"odds":lambda:x[1::2],"rotl":lambda:x[1:]+x[:1],"rotr":lambda:x[-1:]+x[:-1],"dup":lambda:tuple(a for a in x for _ in(0,1)),"dedup":lambda:tuple(dict.fromkeys(x)),"head":lambda:x[:1],"last":lambda:x[-1:],"inc":lambda:tuple((a+1)%4 for a in x)}[o]()
def il(a,b): return tuple(z for i in range(max(len(a),len(b))) for q in(a,b) for z in q[i:i+1])
class M:
    """a hidden operation, stored by the earlier studies"""
    def __init__(s,h): s.b=bytes.fromhex(h) if isinstance(h,str) else bytes(h); s.c=(ct.c_char*len(s.b)).from_buffer_copy(s.b)
    def __call__(s,x): o=(ct.c_int*8192)(); n=L.mrun(ct.byref(s.c),len(x),ints(x),o); return None if n<0 else tuple(o[:n])
def machines(fam):
    D=dict(h=H+"/../neural/deep/worlds",s=H+"/../self/worlds",c=H+"/../circle/worlds"); out=[]
    for f in fam:
        for k in range(1,21):
            p=f"{D[f]}/{f}{k}.json"
            if os.path.exists(p): out+=[(f"{f}{k}.{i}",M(m["machine"])) for i,m in enumerate(json.load(open(p))["machines"])]
    return out
def run(p,x,m): return x if p=="x" else m(run(p[1],x,m)) if p[0]=="M" else one(p[0],run(p[1],x,m)) if len(p)==2 else (lambda a,b:a+b if p[0]=="cat" else il(a,b))(run(p[1],x,m),run(p[2],x,m))
def prog(r,sz):
    def gen(n,need):
        if n==0: return "x"
        if need and (n==1 or r.random()<.5): return ("M",gen(n-1,False))
        if r.random()<.2 and n>=2:
            k=r.randint(0,n-2); op=r.choice(["cat","il"]); left=need if need and k>0 and r.random()<.5 else False; return (op,gen(k,left),gen(n-1-k,False if left else need))
        return (r.choice(UN),gen(n-1,need))
    return gen(sz,True)
def lst(r,a,b): return tuple(r.randrange(4) for _ in range(r.randint(a,b)))
def say(p): return "x" if p=="x" else f"{p[0]}({','.join(say(c) for c in p[1:])})"
def inner(p,x,m):
    """what the hidden operation reads and writes on x (for the control and the judge)"""
    if p=="x": return None
    if p[0]=="M": u=run(p[1],x,m); return u,m(u)
    return next((z for z in (inner(c,x,m) for c in p[1:]) if z),None)
def case(r,m,sz,nq,a=3,b=7):
    """as in the old generator: at least 20 different answers on 40 lists, not the identity; and not sayable with three known operations"""
    while True:
        p=prog(r,sz); X=[lst(r,3,9) for _ in range(40)]; Y=[run(p,x,m) for x in X]
        if len(set(Y))<20 or all(x==y for x,y in zip(X,Y)) or max(map(len,Y))>40 or L.plain_(40,flat(X,Y))>=0: continue
        X=[]; 
        while len(X)<nq:
            x=lst(r,a,b)
            if x not in X: X.append(x)
        return dict(p=p,x=X,y=[run(p,x,m) for x in X],m=m)
def load(cs):
    L.clear_(); return [L.add_(len(c["x"]),flat(c["x"],c["y"])) for c in cs]
def truth(i,c):
    """which candidate is the real one, or -1 when the surrounding cannot be undone"""
    t=[inner(c["p"],x,c["m"]) for x in c["x"]]; return L.tell_(i,flat([u for u,_ in t],[z for _,z in t]))
