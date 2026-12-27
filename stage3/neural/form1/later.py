"""later problems: 16 terms are shown, 14 are to be told. A principle is a set of states with values, a law of change that reads the observation, and a gate it has passed; the
frozen loop solves with the state as one more quantity, trying every state it could have started in. Without a principle the loop is NS-0's structural search (frequency order)"""
import ctypes,os,re,math,time,numpy as np
from phen import UN,BN
L=ctypes.CDLL(os.environ.get("LAT","/tmp/f1/lat.so")); L.init_((os.path.dirname(os.path.abspath(__file__))+"/../../results/L3/nf1/weights/F.txt").encode()); P_=lambda a:a.ctypes.data_as(ctypes.c_void_p)
def parse(s):
    tok=re.findall(r"[a-z0-9#]+|[(),]",s); i=0
    def t():
        nonlocal i
        f=tok[i]; i+=1
        if i<len(tok) and tok[i]=="(":
            a=[]
            while tok[i]!=")": i+=1; a.append(t())
            i+=1; return (f,*a)
        return f
    return t()
def ev(t,e):
    if isinstance(t,str): return e[t]
    a=ev(t[1],e)
    if a is None: return None
    if t[0] in UN: v=UN[t[0]](a)
    else:
        b=ev(t[2],e)
        if b is None: return None
        v=BN[t[0]](a,b)
    return v if v is None or v<=10**15 else None
def nops(t): return 0 if isinstance(t,str) else 1+sum(map(nops,t[1:]))
def nleaf(t): return 1 if isinstance(t,str) else sum(map(nleaf,t[1:]))
def uses(t): return t=="#0" if isinstance(t,str) else any(map(uses,t[1:]))
def code(res):
    s=set(); b=0
    for x in res: b+=1 if x in s else 2*math.log2(1+abs(x))+1+(x!=0); s.add(x)
    return b
def evidence(v):
    r=range(3,16); return min(code([v[i]-q[i-3] for i in r]) for q in ([0]*13,[v[i-1] for i in r],[2*v[i-1]-v[i-2] for i in r],[3*v[i-1]-3*v[i-2]+v[i-3] for i in r],[v[i-2] for i in r],[v[i-3] for i in r],[2*v[i-1] for i in r],[v[i-1]*v[i-1]//max(1,v[i-2]) for i in r]))
def solve1(v,lat,K,B):
    b=ctypes.create_string_buffer(1000); la=ctypes.c_int(); t=ctypes.c_double(); a=np.array(v[:16],float); l=None if lat is None else np.array(lat,float); L.solve_.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p,ctypes.c_int,ctypes.c_double,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_void_p]
    n=L.solve_(P_(a),0,None if l is None else P_(l),K,B,b,ctypes.byref(la),ctypes.byref(t)); return (parse(b.value.decode()),la.value) if n else None
class Principle:
    """val[s]: the value of a state; tab[s][q]: the next state after an observation with y mod m = q"""
    def __init__(s,val,tab,m): s.val,s.tab,s.m=list(val),[list(t) for t in tab],m
    def column(s,st,y,n0=3):
        """states of terms n0.. when term n0 is in state st"""
        o=[st]
        for i in range(n0+1,len(y)): o.append(s.tab[o[-1]][y[i-1]%s.m])
        return o
    def starts(s,y):
        """the distinguishable beginnings"""
        seen={}; 
        for st in range(len(s.val)): seen.setdefault(tuple(s.val[k] for k in s.column(st,y)),st)
        return [(st,c) for c,st in seen.items()]
def predict(sol,p,st,y,n=30):
    """terms 16.. from the law; st: state of term 3"""
    t,la=sol; v=list(y[:16]); d=[0]+[v[i]-v[i-1] for i in range(1,16)]; s=p.column(st,v)[-1] if p else None
    for i in range(16,n):
        e={"x":i}
        if p: s=p.tab[s][v[-1]%p.m]; e["#0"]=p.val[s]
        w=d if la else v; e.update(r1=w[-1],r2=w[-2],r3=w[-3]); r=ev(t,e)
        if r is None: return None
        if la: d.append(r); r+=v[-1]
        else: d.append(r-v[-1])
        v.append(r)
    return v[16:]
def answer(y,ps=(),budget=2.):
    """(prediction or None, law, silent?, seconds). Every known principle and every beginning gets the same treatment; the shortest law wins inside a stage"""
    t0=time.process_time(); y=y[:16]; cand=[(p,st,[0,0,0]+list(c)) for p in ps for st,c in p.starts(y)]; best=None
    for K,share in ((2,.2),(3,.8)):
        J=[(None,None,None)]+cand; 
        for p,st,lat in J:
            left=budget-(time.process_time()-t0)
            if left<=0: break
            r=solve1(y,lat,K,min(left,share*budget/len(J)))
            if r:
                z=nops(r[0])*3.585+nleaf(r[0])*(2 if p is None else math.log2(5))+(math.log2(len(cand)) if p and len(cand)>1 else 0)
                if best is None or z<best[0]: best=(z,r,p,st)
        if best: break
    dt=time.process_time()-t0
    if not best: return None,None,False,dt
    z,r,p,st=best
    if evidence(y)-z<-10: return None,r,True,dt
    return predict(r,p,st,y),r,False,dt
def score(tasks,ps=(),budget=2.):
    o={"right":0,"wrong":0,"silent":0,"none":0,"cpu":0.}; w=[]
    for q in tasks:
        a,r,s,dt=answer(q["y"],ps,budget); o["cpu"]+=dt; k="silent" if s else "none" if a is None else "right" if a==q["y"][16:30] else "wrong"; o[k]+=1; w.append((k,r and r[0]))
    return o,w
