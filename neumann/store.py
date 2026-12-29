"""What NEUMANN knows, in one place and one form. A principle says something that can be carried out, where it was seen to hold, how often it held and failed, and what it cost to find.
curves  shapes of one quantity, kept without their clothes (units, powers in front): many laws share them. They lie on a map (bank.py), so finding one does not take longer when there are more
laws    whole relations, filed under what they keep when units change: the same law with other names and other units lies in the same drawer
facts   anything else that proved itself: laws of parts, the law of changes, learned habits (files), with their record"""
import os,json,time,math,re,numpy as np
from eye import *
from core import value,fit,search,tree,post,say
from bank import Bank,dream,pw as pw1
OPS="sq cube sqrt exp log sin cos tanh abs inv".split()
def nmse(a,b): return float(np.mean((a-b)**2)/(np.var(b)+1e-300))
def larger(e,k):
    """the same formula k times as large, without one more number"""
    t=e.split(); n=lambda i:len(t)>=-i and (t[i][-1].isdigit())and t[i][0]!="x"
    if t[-1]=="*" and n(-2): t[-2]=repr(float(t[-2])*k)
    elif t[-1]=="+" and n(-2) and len(t)>4 and t[-3]=="*" and n(-4): t[-2],t[-4]=repr(float(t[-2])*k),repr(float(t[-4])*k)
    else: t+=[repr(float(k)),"*"]
    return " ".join(t)
def within(e,k):
    """the same formula for a variable measured in another unit, without more numbers where that is possible"""
    t=e.split(); o=[]; i=0; n=lambda j:j<len(t) and t[j][-1].isdigit() and t[j][0]!="x"
    while i<len(t):
        if t[i]!="x0" or k==1: o.append(t[i]); i+=1; continue
        j=i+1; p=1.
        if j<len(t) and t[j] in("inv","sq","cube","sqrt"): p={"inv":-1,"sq":2,"cube":3,"sqrt":.5}[t[j]]; j+=1
        elif n(j) and j+1<len(t) and t[j+1]=="^": p=float(t[j]); j+=2
        if n(j) and j+1<len(t) and t[j+1]=="*": o+=t[i:j]+[repr(float(t[j])*k**p),"*"]; i=j+2
        elif n(j) and t[j+1:j+3]==["+","abs"] and n(j+3) and t[j+4]=="^" and n(j+5) and t[j+6]=="*": a=float(t[j+3]); o+=t[i:j]+[repr(float(t[j])/k),"+","abs",t[j+3],"^",repr(float(t[j+5])*k**a),"*"]; i=j+7 # |k x + b|^a c
        else: o+=["x0",repr(float(k)),"*"]; i+=1
    return " ".join(o)
def put(e,arg): return " ".join(arg if t=="x0" else t for t in e.split())
class Store:
    def __init__(s,path=None,dreams=2,cache=None):
        """dreams: how deep operations are put into each other before the first problem (0: not at all). cache: a file for the map, which can always be made again"""
        s.path=path; s.curves={}; s.laws={}; s.facts={}; s.log=[]; s.cost=0.; t=time.process_time(); s.bank=Bank(cache)
        if not s.bank.e and dreams: dream(s.bank,levels=dreams); s.bank.save(cache) if cache else None
        if path and os.path.exists(path):
            d=json.load(open(path)); s.laws,s.facts,s.log=d["laws"],d["facts"],d["log"]
            for c in d["curves"]: s.curves[s.bank.add(c["e"])[0]]=c
        s.cost=time.process_time()-t
    def save(s): 
        if s.path: json.dump(dict(curves=list(s.curves.values()),laws=s.laws,facts=s.facts,log=s.log[-500:]),open(s.path,"w"))
    def useful(s,n=14):
        """the curves that helped most often; before there is experience, the plainest compositions"""
        o=[i for i,c in sorted(s.curves.items(),key=lambda c:-c[1]["held"]) if c["on"] and i is not None][:n]; return o+[i for i in range(min(len(s.bank.e),24)) if i not in o][:n-len(o)]
    def often(s,n): return [c["e"] for c in sorted((c for c in s.curves.values() if c["on"]),key=lambda c:-c["held"])[:n]]
    # ------------------------------------------------------------ is it one I know?
    def recognise(s,q,A,tol,wide=True,top=3):
        """-> [(miss, formula of q, number of the curve or None if it is too plain to need one)]"""
        o=np.argsort(q); q,A=q[o],A[o]; k=np.r_[True,np.diff(q)>1e-12*(np.abs(q[1:])+1e-300)]; q,A=q[k],A[k]
        if len(q)<8 or np.std(A)==0: return []
        i=np.linspace(0,len(q)-1,min(1600,len(q))).astype(int); k=float(np.std(A)); u=float(np.exp(np.mean(np.log(np.abs(q)+1e-300)))) if np.all(q!=0) else float(np.std(q)); q,A=q[i]/u,A[i]/k; o=s.bank.ask(q,A,tol,top,wide,s.useful())
        if not o and wide and tol<=1e-6 and np.all(q!=0): # another choice of units puts another power in front
            for p in (2,-2,1,-1,3,-3)+((.5,-.5) if q[0]>0 else ()):
                o=[(v,f"{e} {pw1('x0',-p)} *",n) for v,e,n in s.bank.ask(q,A*q**p,tol,1,False)]
                if o: break
        if wide and A.min()*A.max()<0 and not(o and o[0][0]<1e-3*tol): # it changes sign: what is seen on one side has to hold on the other
            z=np.r_[0,np.where(np.diff(np.sign(A))!=0)[0]+1,len(A)]; j=int(np.argmax(np.diff(z))); a,b=z[j],z[j+1]
            if b-a>max(12,.3*len(A)):
                for v,e,n in s.bank.ask(q[a:b],A[a:b],tol,top,True,s.useful()):
                    f,e=fit(q[:,None],A,e,60); v=nmse(value(q[:,None],e),A)
                    if v<tol: o.insert(0,(v,e,n))
        return [(v,larger(within(e,1/u),k),n) for v,e,n in o]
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
    def keep(s,e,node,X,frm,cost):
        key,P=pattern(node.lat); L=dict(e=e,pattern=P.tolist(),free=[int(j) for j in node.rest],size=[float(v) for v in np.median(np.abs(X),0)],on=True,held=1,failed=0,seen=[frm],cost=float(cost)); s.laws.setdefault(key,[]).append(L); return L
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
    def read(s,q,A,tol,wide=True,sec=3.,led=None,rough=0.):
        t=time.process_time(); o=s.recognise(q,A,tol,wide); t1=time.process_time()-t; how="plain" if o and o[0][2] is None else "known" if o and o[0][2] in s.curves else "dreamt"
        if not o and rough>tol: o=s.recognise(q,A,rough,wide); t1=time.process_time()-t; how="roughly known" # nearly right and plain is worth a try before a search
        if not o and sec>0: o=s.seek(q,A,tol,sec); how="found"
        if led is not None: led.append((how if o else "unnamed",t1,time.process_time()-t-t1))
        return o,how
    def learn(s,e,number,lo,hi,frm,cost):
        """a curve that proved itself is kept: the one it already is, or a new one"""
        if number is None:
            x=np.geomspace(lo,hi,120) if lo>0 else np.linspace(lo,hi,120); y=value(x[:,None],e)
            if not np.all(np.isfinite(y)) or np.std(y)<1e-12*np.abs(y).max(): return None
            o=s.recognise(x,y,1e-13); 
            if o and o[0][2] is None: return None # too plain to be kept
            if o: number=o[0][2]
            else:
                from neumann2 import trim; e2=trim(x[:,None],y,e,1.03,1e-22*np.var(y),1.); y2=value(x[:,None],e2); e=e2 if np.all(np.isfinite(y2)) and nmse(y2,y)<1e-18 else e; number,new=s.bank.add(e)
                if number is None: return None
        c=s.curves.setdefault(number,dict(e=s.bank.e[number],on=True,held=0,failed=0,seen=[],lo=float(lo),hi=float(hi),cost=float(cost))); c["held"]+=1; c["seen"]=(c["seen"]+[frm])[-40:]; c["lo"],c["hi"]=min(c["lo"],float(lo)),max(c["hi"],float(hi)); return c
