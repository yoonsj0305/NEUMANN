"""Problems in which several hidden operations stand together with known ones: programs of the old generator, four operations long. The learner gets questions and answers only, not which operation stands in which problem, nor how many there are."""
import ctypes as ct,random,os,json,sys; H=os.path.dirname(os.path.abspath(__file__)); L=ct.CDLL(H+"/cas.so"); IP=ct.POINTER(ct.c_int); D=ct.c_double
for f in "grad_ test_ cpu_ joint_ settle_ asis_ rank_ null_".split(): getattr(L,f).restype=D
L.joint_.argtypes=[ct.c_int,D,ct.c_int,ct.c_int,D,D]; L.settle_.argtypes=[D,IP,ct.c_int,ct.c_int,ct.c_int,ct.c_void_p]; L.asis_.argtypes=[ct.c_void_p]; L.add_.argtypes=[ct.c_int,IP]; L.tell_.argtypes=[ct.c_int,IP]; L.plain_.argtypes=[ct.c_int,IP]; L.solve_.argtypes=[ct.c_int,ct.c_int,IP,IP,ct.c_char_p,ct.c_int]; L.mrun.argtypes=[ct.c_void_p,ct.c_int,IP,IP]; L.set_.argtypes=[ct.c_int,ct.c_int,ct.c_int,D]; L.get_.argtypes=[ct.c_int,ct.c_void_p]; L.give_.argtypes=[ct.c_void_p]; L.how_.argtypes=[ct.c_int,ct.c_char_p,ct.c_int]; L.rank_.argtypes=[ct.c_int,ct.c_int,ct.c_void_p]
L.again_.argtypes=[ct.c_int,D,IP]; cpu=L.cpu_; UN="rev sort tail init evens odds rotl rotr dup dedup head last inc".split(); MSZ=L.machsz()
def ints(v): return (ct.c_int*max(1,len(v)))(*v)
def flat(*ls): a=[]; [a.extend((len(x),*x)) for l in ls for x in l]; return ints(a)
def one(o,x):
    n=len(x); return {"rev":lambda:x[::-1],"sort":lambda:tuple(sorted(x)),"tail":lambda:x[1:],"init":lambda:x[:-1],"evens":lambda:x[::2],"odds":lambda:x[1::2],"rotl":lambda:x[1:]+x[:1],"rotr":lambda:x[-1:]+x[:-1],"dup":lambda:tuple(a for a in x for _ in(0,1)),"dedup":lambda:tuple(dict.fromkeys(x)),"head":lambda:x[:1],"last":lambda:x[-1:],"inc":lambda:tuple((a+1)%4 for a in x)}[o]()
def il(a,b): return tuple(z for i in range(max(len(a),len(b))) for q in(a,b) for z in q[i:i+1])
class Mc:
    def __init__(s,h): s.b=bytes.fromhex(h) if isinstance(h,str) else bytes(h); s.c=(ct.c_char*len(s.b)).from_buffer_copy(s.b)
    def __call__(s,x): o=(ct.c_int*8192)(); n=L.mrun(ct.byref(s.c),len(x),ints(x),o); return None if n<0 else tuple(o[:n])
def machines(fam):
    P=dict(h=H+"/../neural/deep/worlds",s=H+"/../self/worlds",c=H+"/../circle/worlds"); out=[]
    for f in fam:
        for k in range(1,21):
            p=f"{P[f]}/{f}{k}.json"
            if os.path.exists(p): out+=[(f"{f}{k}.{i}",Mc(m["machine"])) for i,m in enumerate(json.load(open(p))["machines"])]
    return out
# a program: "x" | (name, p) | (cat/il, p, q); hidden operations are the numbers 0,1,2...
def run(p,x,M):
    if p=="x": return x
    a=run(p[1],x,M)
    if a is None: return None
    if len(p)==2: return M[p[0]](a) if isinstance(p[0],int) else one(p[0],a)
    b=run(p[2],x,M); return None if b is None else a+b if p[0]=="cat" else il(a,b)
def say(p): return "x" if p=="x" else f"{'M%d'%p[0] if isinstance(p[0],int) else p[0]}({','.join(say(c) for c in p[1:])})"
def drop(p,k): return p if p=="x" else drop(p[1],k) if p[0]==k else (p[0],*(drop(c,k) for c in p[1:]))
def prog(r,sz,need):
    need=list(need); r.shuffle(need)
    while True:
        def gen(n):
            if n==0: return "x"
            if r.random()<.2 and n>=2: k=r.randint(0,n-2); return (r.choice(["cat","il"]),gen(k),gen(n-1-k))
            return ("?",gen(n-1))
        p=gen(sz); q=say(p).count("?")
        if q<len(need): continue
        at=set(r.sample(range(q),len(need))); it=iter(need); c=[-1]
        def fill(p):
            if p=="x": return p
            if p[0]=="?": c[0]+=1; o=next(it) if c[0] in at else r.choice(UN); return (o,fill(p[1]))
            return (p[0],fill(p[1]),fill(p[2]))
        return fill(p)
def lst(r,a,b): return tuple(r.randrange(4) for _ in range(r.randint(a,b)))
def case(r,M,need,nq,sz=4,a=3,b=7):
    """at least 20 different answers on 40 lists, not sayable with three known operations, and every hidden operation in it matters"""
    while True:
        p=prog(r,sz,need); X=[lst(r,3,9) for _ in range(40)]; Y=[run(p,x,M) for x in X]
        if None in Y or len(set(Y))<20 or max(map(len,Y))>40 or L.plain_(40,flat(X,Y))>=0: continue
        if any([run(drop(p,k),x,M) for x in X]==Y for k in need): continue
        X=[]
        while len(X)<nq:
            x=lst(r,a,b)
            if x not in X: X.append(x)
        return dict(p=p,need=sorted(need),x=X,y=[run(p,x,M) for x in X])
def exam(r,M,needs,q=16):
    out=[]
    for nd in needs: c=case(r,M,nd,q); c["long"]=[lst(r,10,40) for _ in range(20)]; c["key"]=[run(c["p"],x,M) for x in c["long"]]; out.append(c)
    return out
def answers(X,Y,Z,most=4):
    out=(ct.c_int*(900*len(Z)+10))(); t=ct.create_string_buffer(400); k=L.solve_(len(X),len(Z),flat(X,Y,Z),out,t,most)
    if k<0: return None,None,-1
    u=0; A=[]
    for _ in Z: l=out[u]; u+=1; A.append(None if l<0 else tuple(out[u:u+l])); u+=max(l,0)
    return A,t.value.decode(),k
def right(E): return [(lambda a:a[0]==c["key"])(answers(c["x"],c["y"],c["long"])) for c in E]
def sayable(m,most=3,seed=0):
    """can the present vocabulary say the hidden operation, with at most `most` operations in all? 24 lists to find how, 200 longer ones to check"""
    r=random.Random(f"same {seed}"); X=[lst(r,2,9) for _ in range(24)]; Z=[lst(r,3,40) for _ in range(200)]; A,t,k=answers(X,[m(x) for x in X],Z,most); return t if A and A==[m(x) for x in Z] else None
