"""What NEUMANN knows, in one place and one form. A principle says something that can be carried out, where it was seen to hold, how often it held and failed, and what it cost to find.
curves  shapes of one quantity, kept without their clothes (units, powers in front): many laws share them. They lie on a map (bank.py), so finding one does not take longer when there are more
laws    whole relations, filed under what they keep when units change: the same law with other names and other units lies in the same drawer
facts   anything else that proved itself: laws of parts, the law of changes, learned habits (files), with their record"""
import os,json,time,math,re,numpy as np
from eye import *
import core
from core import value,fit,search,tree,post,say
from bank import Bank,dream,U1,pw as pw1
OPS="sq cube sqrt exp log sin cos tanh abs inv".split()
num=re.compile(r"^-?(\d|\.\d|inf|nan)")
HOME=os.environ.get("KNOWLEDGE") or os.path.join(os.path.dirname(os.path.abspath(__file__)),"knowledge")
def fact(name): # one fact, without opening the whole store
    f=HOME+"/store.json"; r=json.load(open(f))["facts"].get(name) if os.path.exists(f) else None; return r if r and r.get("on",True) else None
def nmse(a,b): return float(np.mean((a-b)**2)/(np.var(b)+1e-300))
def larger(e,k):
    """the same formula k times as large, without one more number"""
    t=e.split(); n=lambda i:len(t)>=-i and (t[i][-1].isdigit())and t[i][0] not in "xF"
    if t[-1]=="*" and n(-2): t[-2]=repr(float(t[-2])*k)
    elif t[-1]=="+" and n(-2) and len(t)>4 and t[-3]=="*" and n(-4): t[-2],t[-4]=repr(float(t[-2])*k),repr(float(t[-4])*k)
    else: t+=[repr(float(k)),"*"]
    return " ".join(t)
def within(e,k):
    """the same formula for a variable measured in another unit, without more numbers where that is possible"""
    t=e.split(); o=[]; i=0; n=lambda j:j<len(t) and t[j][-1].isdigit() and t[j][0] not in "xF"
    while i<len(t):
        if t[i]!="x0" or k==1: o.append(t[i]); i+=1; continue
        j=i+1; p=1.
        if j<len(t) and t[j] in("inv","sq","cube","sqrt"): p={"inv":-1,"sq":2,"cube":3,"sqrt":.5}[t[j]]; j+=1
        elif n(j) and j+1<len(t) and t[j+1]=="^": p=float(t[j]); j+=2
        if abs(p*math.log(abs(k)+1e-300))>300: o+=["x0",repr(float(k)),"*"]; i+=1; continue
        if n(j) and j+1<len(t) and t[j+1]=="*" and 1e-25<abs(float(t[j])*k**p)<1e25: o+=t[i:j]+[repr(float(t[j])*k**p),"*"]; i=j+2
        elif n(j) and t[j+1:j+3]==["+","abs"] and n(j+3) and t[j+4]=="^" and n(j+5) and t[j+6]=="*": a=float(t[j+3]); o+=t[i:j]+[repr(float(t[j])/k),"+","abs",t[j+3],"^",repr(float(t[j+5])*k**a),"*"]; i=j+7 # |k x + b|^a c
        else: o+=["x0",repr(float(k)),"*"]; i+=1
    return " ".join(o)
def inside(e,X,shapes):
    """rows for which every curve without a formula is asked only where it has been seen"""
    ok=np.ones(len(X),bool); st=[]
    for t in e.split():
        if t[0]=="x" and t[1:].isdigit() or num.match(t): st.append(t)
        elif t in("+","*","^","-","/"): b=st.pop(); st.append(f"{st.pop()} {b} {t}")
        else:
            if t[0]=="F" and int(t[1:]) in shapes: q=value(X,st[-1]); v=shapes[int(t[1:])]; m=1e-9*(v["hi"]-v["lo"]); ok&=(q>=v["lo"]-m)&(q<=v["hi"]+m)
            st[-1]+=" "+t
    return ok
def put(e,arg): return " ".join(arg if t=="x0" else t for t in e.split())
def tied(X,Y,order):
    """sums of a few products of place, size and steepness that come to nothing along a curve, small families first -> formulas for the highest slope"""
    V=np.c_[X,Y]; m=order+1; P=[(i,)+tuple(int(j==k) for k in range(1,m+1)) for i in range(4 if order==2 else 3) for j in range(m+1)]; Q={1:[(i,f,d) for i in(0,1) for f in(0,1,2) for d in(0,1)],2:[(0,f,d,0) for f in range(4) for d in(0,1,2) if f+d<4]+[(0,f,0,1) for f in(0,1)],3:[]}[order]
    for fam in (P,Q):
        if not fam: continue
        A=np.stack([np.prod(V**np.array(e),1) for e in fam],1); A=A/(np.abs(A).max(1)[:,None]+1e-300); k=list(range(len(fam))); z=np.linalg.norm(A,axis=0)+1e-300; A=A/z; low=lambda k:(lambda s:s[-1]/s[0])(np.linalg.svd(A[:,k],compute_uv=False)); s0=low(k)
        if s0>3e-9: continue
        for lim in (max(30*s0,1e-13),max(1e3*s0,1e-12),max(3e4*s0,1e-11)):
          k=list(range(len(fam)))
          for i in sorted(k,key=lambda i:-sum(fam[i]))+sorted(k,key=lambda i:-sum(fam[i])): # what is not needed goes, the higher products first
              if i in k and len(k)>2 and any(fam[j][-1] for j in k if j!=i) and low([j for j in k if j!=i])<lim: k.remove(i)
          v=np.linalg.svd(A[:,k])[2][-1]; small=[i for i,c in zip(k,v) if abs(c)<1e-7*np.abs(v).max()]; k=[i for i in k if i not in small]; v=np.linalg.svd(A[:,k])[2][-1]/z[k]; v=v/np.abs(v).max(); say_=lambda T:" ".join(f"{c!r} "+" ".join(f"x{j} *" for j,p in enumerate(e) for _ in range(p))+(" +" if i else "") for i,(c,e) in enumerate(T)) if T else "0.0"
          top=[(float(c),fam[i][:-1]) for c,i in zip(v,k) if fam[i][-1]]; rest=[(-float(c),fam[i][:-1]) for c,i in zip(v,k) if not fam[i][-1]]
          if top and rest and len(k)<8: yield f"{say_(rest)} {say_(top)} inv *"
class Store:
    def __init__(s,path=None,dreams=2,cache=None):
        """dreams: how deep operations are put into each other before the first problem (0: not at all). cache: a file for the map, which can always be made again"""
        s.path=path; s.shapes={}; s.curves={}; s.laws={}; s.facts={}; s.log=[]; s.cost=0.; t=time.process_time(); s.bank=Bank(cache)
        if not s.bank.e and dreams: dream(s.bank,levels=dreams); s.bank.save(cache) if cache else None
        if path and os.path.exists(path):
            d=json.load(open(path)); to={int(k):s.shape(v) for k,v in d.get("shapes",{}).items()}; new=lambda e:re.sub(r"\bF(\d+)\b",lambda m:f"F{to[int(m[1])]}",e); s.laws,s.facts,s.log=d["laws"],d["facts"],d["log"]
            for l in s.laws.values(): [L.update(e=new(L["e"])) for L in l]
            for c in d["curves"]: c["e"],c["met"]=new(c["e"]),new(c.get("met",c["e"])); k=s.bank.add(c["e"],*(c["known"] if "known" in c else ()))[0]; s.curves[k]=c
        s.cost=time.process_time()-t
    def save(s): 
        used={int(m) for e in [c["e"] for c in s.curves.values()]+[c["met"] for c in s.curves.values()]+[L["e"] for l in s.laws.values() for L in l] for m in re.findall(r"\bF(\d+)\b",e)}
        if s.path: json.dump(dict(shapes={k:v for k,v in s.shapes.items() if k in used},curves=list(s.curves.values()),laws=s.laws,facts=s.facts,log=s.log[-500:]),open(s.path,"w"))
    def sleep(s,most=60,sec=20.):
        """between problems: what was learned lately is put into what is known, and the other way round, and what comes out is put on the map before anybody asks for it"""
        t=time.process_time(); n=0; done=set(s.facts.setdefault("dreamt",[]))
        for c in sorted(s.curves.values(),key=lambda c:-c["held"]):
            k=c["seen"][0]+" "+re.sub(r"F\d+","F",re.sub(r"-?\d[\d.e+-]*","",c["e"]))[:40]
            if not c["on"] or k in done or time.process_time()-t>sec: continue
            e=c["met"]; g=c.get("known",()); s.facts["dreamt"].append(k); inner=[] if g else [put(e,f"x0 {u}") for u in ("sq","inv","exp","sqrt")] # as it was met: its own numbers belong to it once something is done with it
            for z in ([f"{e} {u}" for u in U1]+[f"{e} x0 *",f"{e} x0 /",f"{e} x0 +",f"{e} 1.0 + inv",f"{e} -1.0 * 1.0 +",f"{e} -1.0 * 1.0 + inv"]+inner)[:most]: n+=bool(s.bank.add(z,*g)[1])
        return n
    def useful(s,n=14):
        """the curves that helped most often; before there is experience, the plainest compositions"""
        o=[i for i,c in sorted(s.curves.items(),key=lambda c:-c[1]["held"]) if c["on"] and i is not None][:n]; return o+[i for i in range(min(len(s.bank.e),24)) if i not in o][:n-len(o)]
    # ------------------------------------------------------------ a curve without a formula is a curve all the same
    def shape(s,v):
        """give the engine a curve that is only known by its numbers -> its number there"""
        C=np.polynomial.chebyshev; n=2000; w=(v["hi"]-v["lo"])/2; b=1+min(.05,24/len(v["c"])**2); z=np.linspace(-b,b,n); y=np.ascontiguousarray(C.chebval(z,v["c"])); d=np.ascontiguousarray(C.chebval(z,C.chebder(v["c"]))/w) # a little beyond its ends it still goes on as it did
        k=core.L.concept_add(v["lo"]-(b-1)*w,2*b*w/(n-1),n,core.p(y),core.p(d)); s.shapes[k]=v; return k
    def coin(s,q,A,good=1e-7,instead=None):
        """what was met exactly but says nothing that is known becomes a word of its own: a new operation, known where it was seen -> (miss, formula, number) or None"""
        C=np.polynomial.chebyshev; best=None; k=np.arange(len(q))%5==2; m,sd=float(A.mean()),float(A.std())+1e-300
        if len(q)<80: return None
        for how in ("log","lin") if q.min()>0 and q.max()/q.min()>1.5 else ("lin",):
            z=np.log(q) if how=="log" else q; lo,hi=float(z.min()),float(z.max()); t=(2*z-lo-hi)/(hi-lo)
            for K in (10,16,24,36,54,76):
                if (~k).sum()<3*K: break
                c=C.chebfit(t[~k],(A[~k]-m)/sd,K); e=float(np.sqrt(np.mean((C.chebval(t[k],c)-(A[k]-m)/sd)**2)))
                if best is None or e<.7*best[0]: best=(e,how,lo,hi,c)
                if e<1e-12: break
        e,how,lo,hi,c=best
        if e>good: return None
        i=s.shape(dict(lo=lo,hi=hi,c=[float(v) for v in c])); e_=f"x0 log F{i}" if how=="log" else f"x0 F{i}"; g=(math.exp(lo),math.exp(hi)) if how=="log" else (lo,hi)
        if instead is not None: s.bank.e[instead]=e_; s.coined[instead]=g; return e*e,f"{e_} {sd!r} * {m!r} +",instead # the same word, now known over a wider range
        n,new=s.bank.add(e_,*g)
        if n is None: return None
        if new: s.coined=getattr(s,"coined",{}); s.coined[n]=g
        return e*e,f"{e_} {sd!r} * {m!r} +",n
    def words(s,n=8):
        """what may be said about a quantity inside a relation: the plain words, what helped most often since, and curves that have no formula but proved themselves"""
        from words import PLAIN; P=[t for _,t in PLAIN]; o=[]
        for c in sorted((c for c in s.curves.values() if c["on"]),key=lambda c:-c["held"]):
            e=put(c["e"],"{}"); 
            if e not in P+o and len(e.split())<9 and e.split()[0]=="{}" and len(e.split())>1 and ("known" in c or any(t in ("exp","log","sin","cos","tanh") for t in e.split())): o.append(e)
        return P+o[:n]
    def rule(s,n,wide=12.):
        """a curve without a formula may still obey a law of its own: how it bends told by where it is, how large it is and how steep. Then it is known far beyond the places where it was seen -> (the rule, new range) or None"""
        from scipy.integrate import solve_ivp; c=s.curves[n]; t=c["e"].split(); m=[z for z in t if z[0]=="F"]
        if "known" not in c or c.get("rule") or len(m)!=1 or t not in(["x0",m[0]],["x0","log",m[0]]): return None
        k=int(m[0][1:]); v=s.shapes[k]; C=np.polynomial.chebyshev; lg="log" in t; w=(v["hi"]-v["lo"])/2; z=np.cos(np.pi*(np.arange(400)+.5)/400)*.96; q=v["lo"]+w*(z+1); x=np.exp(q) if lg else q; co=np.array(v["c"]); co=co[:max(4,int(np.max(np.flatnonzero(np.abs(co)>3e-14*np.abs(co).max())))+1)]; F=C.chebval(z,co); D=C.chebval(z,C.chebder(co))/w; B=C.chebval(z,C.chebder(co,2))/w**2
        T=C.chebval(z,C.chebder(co,3))/w**3
        if lg: T=(T-3*B+2*D)/x**3; B=(B-D)/x**2; D=D/x
        u=float(np.median(np.abs(x))); o=np.random.default_rng(0).permutation(400)
        for X,Y,order in ((np.c_[x/u,F],D*u,1),(np.c_[x/u,F,D*u],B*u*u,2),(np.c_[x/u,F,D*u,B*u*u],T*u**3,3)):
            for e in tied(X[o],Y[o],order):
                g=lambda x_,y:[value(np.array([[x_/u,y[0]]]),e)[0]/u] if order==1 else [y[1],value(np.array([[x_/u,y[0],y[1]*u]]),e)[0]/u**2] if order==2 else [y[1],y[2],value(np.array([[x_/u,y[0],y[1]*u,y[2]*u*u]]),e)[0]/u**3]
                calls=[0]; g_=g
                def g(x_,y,g_=g_,calls=calls):
                    calls[0]+=1
                    if calls[0]>9000: raise ValueError # runs away
                    return g_(x_,y)
                i=int(np.argmin(np.abs(x-u))); y0=[F[i],D[i],B[i]][:order]
                for wide_ in (wide,3.,1.25):
                  calls[0]=0; lo,hi=(x.min()/wide_,x.max()*wide_) if x.min()>0 else (x.min()-wide_/4*np.ptp(x),x.max()+wide_/4*np.ptp(x)); top=30*np.abs(F).max()+30
                  stop=lambda x_,y:top-abs(y[0]); stop.terminal=True; R=[]
                  try:
                    for end in (lo,hi): R.append(solve_ivp(g,(x[i],end),y0,rtol=1e-11,atol=1e-12,method="DOP853",dense_output=True,events=stop,max_step=abs(end-x[i])/60) if order==2 or True else None)
                  except (ValueError,FloatingPointError): R=[]
                  if len(R)==2: break
                if len(R)<2: continue
                at=lambda p:np.where(p<x[i],R[0].sol(np.clip(p,R[0].t[-1],x[i]))[0],R[1].sol(np.clip(p,x[i],R[1].t[-1]))[0])
                if nmse(at(x),F)>1e-13: continue # put to work it has to give the curve back
                a_,b_=R[0].t[-1],R[1].t[-1]; pad=.002*(b_-a_); a_,b_=(a_*1.02 if a_>0 else a_+pad),b_-pad; 
                l2=a_>0 and b_/a_>3; p=np.geomspace(a_,b_,6000) if l2 else np.linspace(a_,b_,6000); K=min(400,60+int(8*np.sum(np.diff(np.sign(np.diff(at(p))))!=0))); y=np.log(p) if l2 else p; zz=2*(y-y[0])/(y[-1]-y[0])-1; ch=C.chebfit(zz,at(p),K)
                if np.std(C.chebval(zz,ch)-at(p))>1e-8*(np.std(at(p))+1e-300): continue
                k2=s.shape(dict(lo=float(y[0]),hi=float(y[-1]),c=[float(h) for h in ch])); e2=f"x0 log F{k2}" if l2 else f"x0 F{k2}"; s.bank.e[n]=e2; c.update(e=e2,met=e2,known=(float(a_),float(b_)),rule=dict(e=e,unit=u,order=order,seen=(float(x.min()),float(x.max())))); getattr(s,"coined",{}).update({n:(float(a_),float(b_))}); s.begin=None; return say(e,["x","F","F'","F''"]),(float(a_),float(b_))
        return None
    def merge(s):
        """does one word without a formula say another? Then it is one word less -> how many were explained"""
        from words import spoken; W=[(n,c) for n,c in s.curves.items() if "known" in c and c["on"] and not c.get("said")]; done=0
        for n,c in sorted(W,key=lambda w:-w[1]["held"])[::-1]:
            a,b=c["known"]; x=np.geomspace(a*1.001,b*.999,500) if a>0 else np.linspace(a,b,500)[1:-1]; y=value(x[:,None],c["e"]); O=[put(d["e"],"{}") for m,d in W if m!=n and not d.get("said")]
            if not O: break
            X=np.c_[x]; r=np.random.default_rng(1).permutation(len(x)); e=spoken(X[r],y[r],O,2.,1e-9,own_places=[("x0",x[r]),("x0 sq",x[r]**2),("x0 inv",1/x[r])]+([("x0 abs sqrt",np.sqrt(x[r]))] if a>0 else []))
            if e and nmse(value(x[:,None],e),y)<1e-14: c["said"]=e; c["e"]=e; c["met"]=e; s.bank.e[n]=e; done+=1
        return done
    def fresh(s,n): return n in getattr(s,"coined",{}) and n not in s.curves # a word made a moment ago, never used yet
    def often(s,n): return [c["e"] for c in sorted((c for c in s.curves.values() if c["on"] and "known" not in c),key=lambda c:-c["held"])[:n]]
    # ------------------------------------------------------------ is it one I know?
    def recognise(s,q,A,tol,wide=True,top=3):
        """-> [(miss, formula of q, number of the curve or None if it is too plain to need one)]"""
        o=np.argsort(q); q,A=q[o],A[o]; k=np.r_[True,np.diff(q)>1e-12*(np.abs(q[1:])+1e-300)]; q,A=q[k],A[k]
        if len(q)<8 or np.std(A)==0: return []
        i=np.linspace(0,len(q)-1,min(1600,len(q))).astype(int); k=float(np.std(A)); u=float(np.exp(np.mean(np.log(np.abs(q)+1e-300)))) if np.all(q!=0) else float(np.std(q))
        if not 1e-40<u<1e40: return [] # not a quantity anyone measures
        q,A=q[i]/u,A[i]/k; o=s.bank.ask(q,A,tol,top,wide,s.useful())
        if not o and wide and tol<=1e-6 and np.all(q!=0): # another choice of units puts another power in front
            for p in (2,-2,1,-1,3,-3)+((.5,-.5) if q[0]>0 else ()):
                for v,e,n in s.bank.ask(q,A*q**p,tol,1,False): # what is almost nothing there may be much here: judged on the curve itself
                    f,e=fit(q[:,None],A,f"{e} {pw1('x0',-p)} *",60); v=nmse(value(q[:,None],e),A)
                    if v<tol: o=[(v,e,n)]
                if o: break
        if wide and A.min()*A.max()<0 and not(o and o[0][0]<1e-3*tol): # it changes sign: what is seen on one side has to hold on the other
            z=np.r_[0,np.where(np.diff(np.sign(A))!=0)[0]+1,len(A)]; j=int(np.argmax(np.diff(z))); a,b=z[j],z[j+1]
            if b-a>max(12,.3*len(A)):
                for v,e,n in s.bank.ask(q[a:b],A[a:b],tol,top,True,s.useful()):
                    f,e=fit(q[:,None],A,e,60); v=nmse(value(q[:,None],e),A)
                    if v<tol: o.insert(0,(v,e,n))
        return [(v,larger(within(e,1/u),k),n) for v,e,n in o]
    def asis(s,q,A,tol,most=140):
        """a number without a unit has its own size: then the curves are tried as they stand, also where one of them is almost a straight line and the map cannot tell it from others"""
        i=np.linspace(0,len(q)-1,min(200,len(q))).astype(int); x,y=q[i][:,None],A[i]; ly=np.log(np.abs(y)) if np.all(y>0) or np.all(y<0) else None; o=[]
        E=getattr(s,"short",None)
        if E is None: E=s.short=sorted((e for e in s.bank.e if "F" not in e and not any(num.match(t) and t not in("1.0","-1.0") for t in e.split())),key=lambda e:len(e.split()))[:most]
        for e in E:
            f=value(x,e)
            if not np.all(np.isfinite(f)): continue
            for how,a,b in (("aff",f,y),("pow",np.log(np.abs(f)+1e-300),ly)):
                if b is None or how=="pow" and not(np.all(f>0) or np.all(f<0)) or np.std(a)<1e-12*(np.abs(a).max()+1e-300): continue
                z=a-a.mean(); k=(z@b)/(z@z); v=float(np.mean((b-b.mean()-k*z)**2)/np.var(b))
                if v<tol: o.append((v,f"{e} {float(k)!r} * {float(b.mean()-k*a.mean())!r} +" if how=="aff" else f"{e} abs {float(k)!r} ^ {float(np.sign(y[0])*np.exp(b.mean()-k*a.mean()))!r} *",s.bank.e.index(e)))
        return sorted(o,key=lambda o:(len(o[1].split()),o[0]))[:3]
    # ------------------------------------------------------------ is the whole law one I know, under other names and in other units?
    def recall(s,e,X,Y,few,hi,exact,led=None):
        """e: the stretches seen. Laws with the same pattern lie in one drawer; there only the scales are open -> (miss, formula, entry)"""
        t=time.process_time(); key,P=pattern(e); d=X.shape[1]; best=None; vy=np.var(Y[hi])+1e-300
        for L in sorted([l for l in s.laws.get(key,[]) if l["on"]],key=lambda l:-l["held"])[:12]:
            for m in matches(np.array(L["pattern"]),P): # quantity i of the known law is quantity m[i] here
                f=L["free"]; Z=X[few]; g=[1.,.1,10.,.01,100.] if len(f)==1 else [1.,.1,10.] if len(f)==2 else [1.]
                body=" ".join(f"x{m[int(t_[1:])]}" if t_[0]=="x" and t_[1:].isdigit() else t_ for t_ in L["e"].split()); S=np.array([np.median(np.abs(X[few][:,m[j]]))/L["size"][j] for j in range(d)])
                for a in itertools.product(g,repeat=len(f)):
                    b=body
                    for j,q in zip(f,a): b=" ".join(f"x{m[j]} {float(q/S[j])!r} *" if t_==f"x{m[j]}" else t_ for t_ in b.split())
                    v=value(Z,b); 
                    if not np.all(np.isfinite(v)) or not np.any(v): continue
                    c=(v@Y[few])/(v@v); r,b=fit(Z[:120],Y[few][:120],f"{b} {float(c)!r} *",40); w=value(X[hi],b); q=float(np.mean((w-Y[hi])**2)/vy) if np.all(np.isfinite(w)) else 9.
                    if best is None or q<best[0]: best=(q,b,L)
                    if q<exact: break
                if best and best[0]<exact: break
            if best and best[0]<exact: break
        if led is not None and key in s.laws: led.append(("law known" if best and best[0]<exact else "law not the same",time.process_time()-t,0.))
        return best if best and best[0]<exact else None
    def product(s,e,X,frm,cost,names=()):
        """one product of powers: read at once wherever it comes up in a table, but inside a whole, where the parts cannot be seen, it is worth knowing"""
        Z=np.abs(X[:200]); a=value(Z,e); d=X.shape[1]; G=np.stack([np.log(np.abs(value(Z*np.where(np.arange(d)==j,1.1,1.),e)/a))/math.log(1.1) for j in range(d)],1)
        if not np.all(np.isfinite(G)) or G.std(0).max()>1e-4: return None
        p=G.mean(0); D=s.laws.setdefault(f"product:{d}",[])
        for L in D:
            if np.abs(np.array(L["powers"])-p).max()<1e-3: L["held"]+=1; L["seen"]=(L["seen"]+[frm])[-40:]; return L
        D.append(dict(e=" ".join(["1.0"]+[w for j in range(d) if abs(p[j])>1e-6 for w in (f"x{j}",repr(round(float(p[j]),9)),"^","*")]+[repr(float(np.median(value(Z,e)/np.prod(Z**p,1)))),"*"]),pattern=None,powers=p.tolist(),free=[],size=[float(v) for v in np.median(np.abs(X),0)],names=list(names),on=True,held=1,failed=0,seen=[frm],cost=float(cost),lo=[float(v) for v in np.quantile(X,.01,0)],hi=[float(v) for v in np.quantile(X,.99,0)])); return D[-1]
    def keep(s,e,node,X,frm,cost,names=()):
        key,P=pattern(node.lat); L=dict(e=e,pattern=P.tolist(),free=[int(j) for j in node.rest],size=[float(v) for v in np.median(np.abs(X),0)],names=list(names),on=True,held=1,failed=0,seen=[frm],cost=float(cost),lo=[float(v) for v in np.quantile(X,.01,0)],hi=[float(v) for v in np.quantile(X,.99,0)]); s.laws.setdefault(key,[]).append(L); return L
    # ------------------------------------------------------------ if not: look for it
    def seek(s,q,A,tol,sec=3.,seed=0,top=3):
        """a formula for one curve, built from plain operations and, first of all, from the curves that have proved most useful"""
        r=np.random.default_rng(seed); n=len(q); i=r.permutation(n)[:min(n,400)]; k=len(i)*2//3; sx=np.sqrt(np.mean(q**2))+1e-300; sy=np.std(A)+1e-300; x,y=(q/sx)[:,None],A/sy; o=[]; forms=[("{}",y,.4)]; t0=time.process_time()
        if np.all(y>0) or np.all(y<0): forms.append(("{} exp",np.log(np.abs(y)),.25))
        for back,z_,part in forms+[("{}",y,1.)]:
            F,m=search(x[i[:k]],z_[i[:k]],x[i[k:]],z_[i[k:]],OPS,min(part*sec,max(.05,sec-(time.process_time()-t0))),parts=s.often(8),seed=seed+(part==1.),floor=1e-20 if tol<1e-9 else tol*1e-2)
            for z in F:
                e=put(back.format(z["e"]),f"x0 {float(1/sx)!r} *"); f,e=fit(q[:,None],A,f"{e} {float(sy if back=='{}' or y[0]>0 else -sy)!r} *",60); v=nmse(value(q[:,None],e),A)
                if v<tol: o.append((v,e,None))
            if o or time.process_time()-t0>.9*sec: break
        return sorted(o,key=lambda o:math.log10(o[0]+1e-25)*(1 if tol<1e-9 else .3)+.12*len(o[1].split()))[:top]
    def surface(s,U,A,tol,sec=4.,seed=0):
        """a law of two or more quantities that cannot be taken apart"""
        r=np.random.default_rng(seed); n,k=U.shape; i=r.permutation(n)[:500]; c=330; sx=np.sqrt(np.mean(U**2,0))+1e-300; sy=np.std(A)+1e-300; Z,y=U/sx,A/sy; parts=[put(e,f"x{j}") for e in s.often(6) for j in range(k)]; o=[]
        F,m=search(Z[i[:c]],y[i[:c]],Z[i[c:]],y[i[c:]],OPS,sec,parts=parts,seed=seed,floor=1e-20,maxl=40)
        for z in F:
            e=" ".join(f"{t} {float(1/sx[int(t[1:])])!r} *" if t[0]=="x" and t[1:].isdigit() else t for t in z["e"].split()); f,e=fit(U[i],A[i],f"{e} {float(sy)!r} *",60); v=nmse(value(U,e),A)
            if v<tol: o.append((v,e,None))
        return sorted(o,key=lambda o:math.log10(o[0]+1e-25)+.12*len(o[1].split()))[:3]
    def read(s,q,A,tol,wide=True,sec=3.,led=None,rough=0.,coin=False):
        t=time.process_time(); o=s.recognise(q,A,tol,wide); o=[z for z in s.asis(q,A,tol) if not o or z[0]<.01*min(p[0] for p in o)]+o; t1=time.process_time()-t; how="plain" if o and o[0][2] is None else "known" if o and o[0][2] in s.curves else "dreamt"
        if not o and rough>tol: o=s.recognise(q,A,rough,wide); t1=time.process_time()-t; how="roughly known" # nearly right and plain is worth a try before a search
        if not o and sec>0: o=s.seek(q,A,tol,sec); how="found"
        if coin and sec>0 and (not o or how=="roughly known" or how=="found" and min(len(z[1].split()) for z in o)>20): # a long formula is a description, not a law: then the curve itself is the plainer thing to keep
            z=s.coin(q,A,max(1e-7,math.sqrt(tol)))
            if z: o=o+[z] if how=="roughly known" else [z]+o; how="new curve"
        if led is not None: led.append((how if o else "unnamed",t1,time.process_time()-t-t1))
        return o,how
    def learn(s,e,number,lo,hi,frm,cost):
        """a curve that proved itself is kept: the one it already is, or a new one"""
        met=e
        if number is None:
            x=np.geomspace(lo,hi,120) if lo>0 else np.linspace(lo,hi,120); y=value(x[:,None],e)
            if not np.all(np.isfinite(y)) or np.std(y)<1e-12*np.abs(y).max(): return None
            o=s.recognise(x,y,1e-13); 
            if o and o[0][2] is None: return None # too plain to be kept
            if o: number=o[0][2]
            else:
                from neumann2 import trim; e2=trim(x[:,None],y,e,1.03,1e-22*np.var(y),1.); y2=value(x[:,None],e2); e=e2 if np.all(np.isfinite(y2)) and nmse(y2,y)<1e-18 else e; number,new=s.bank.add(e)
                if number is None: return None
        g=getattr(s,"coined",{}).get(number); c=s.curves.setdefault(number,dict(**({"known":g} if g else {}),e=s.bank.e[number],met=met,on=True,held=0,failed=0,seen=[],lo=float(lo),hi=float(hi),cost=float(cost))); c["held"]+=1; c["seen"]=(c["seen"]+[frm])[-40:]; c["lo"],c["hi"]=min(c["lo"],float(lo)),max(c["hi"],float(hi)); return c
