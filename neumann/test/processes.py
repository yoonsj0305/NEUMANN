"""Processes read from a few small runs, then run on numbers a million times larger.  python3 test/processes.py out.json"""
import sys,os,json,time,math; T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]; import numpy as np
from steps import *
def trace(f,stop,x): R=[x]; [R.append(f(R[-1])) for _ in iter(lambda:stop(R[-1]),True)]; return R
P=[("greatest common measure, by remainders","a b",lambda s:[s[1],s[0]%s[1]],lambda s:s[1]==0,lambda r,k:[int(v) for v in r.integers(1,k,2)]),
("greatest common measure, by taking away","a b",lambda s:[s[0]-s[1],s[1]] if s[1]<s[0] else [s[0],s[1]-s[0]],lambda s:s[0]==s[1],lambda r,k:[int(v) for v in r.integers(1,min(k,3000),2)]),
("product by halving and doubling","a n t",lambda s:[2*s[0],s[1]//2,s[2]+s[0]*(s[1]%2)],lambda s:s[1]==0,lambda r,k:[int(v) for v in r.integers(1,k,2)]+[0]),
("sharing out","r d q",lambda s:[s[0]-s[1],s[1],s[2]+1],lambda s:s[0]<s[1],lambda r,k:[int(r.integers(1,min(k,10**5))),int(r.integers(2,12)),0]),
("root by going back and forth","n x",lambda s:[s[0],(s[1]+s[0]//s[1])//2],lambda s:s[1]*s[1]<=s[0],lambda r,k:(lambda n:[n,n])(int(r.integers(5,k)))),
("halve or triple","n",lambda s:[s[0]//2 if s[0]%2==0 else 3*s[0]+1],lambda s:s[0]==1,lambda r,k:[int(r.integers(2,k))]),
("factorial","n t",lambda s:[s[0]-1,s[1]*s[0]],lambda s:s[0]==0,lambda r,k:[int(r.integers(1,12 if k<1000 else 300)),1]),
("rabbits","n a b",lambda s:[s[0]-1,s[2],s[1]+s[2]],lambda s:s[0]==0,lambda r,k:[int(r.integers(1,20 if k<1000 else 900)),0,1]),
("counting digits in twos","n c",lambda s:[s[0]//2,s[1]+1],lambda s:s[0]==0,lambda r,k:[int(r.integers(1,k)),0]),
("turning a number round","n m",lambda s:[s[0]//2,2*s[1]+s[0]%2],lambda s:s[0]==0,lambda r,k:[int(r.integers(1,k)),0])]
NEW=[("power by halving and squaring","t b e",lambda s:[s[0]*s[1] if s[2]%2 else s[0],s[1]*s[1],s[2]//2],lambda s:s[2]==0,lambda r,k:[1,int(r.integers(2,5)),int(r.integers(2,9 if k<1000 else 3000))]),
("power around a clock","m b e t",lambda s:[s[0],s[1]*s[1]%s[0],s[2]//2,s[3]*s[1]%s[0] if s[2]%2 else s[3]],lambda s:s[2]==0,lambda r,k:(lambda m:[m,int(r.integers(2,m)),int(r.integers(2,k)),1])(int(r.integers(50,max(k,60))))),
("product, other names and order","left sum each",lambda s:[s[0]//2,s[1]+s[2]*(s[0]%2),2*s[2]],lambda s:s[0]==0,lambda r,k:[int(r.integers(1,k)),0,int(r.integers(1,k))])]
if __name__=="__main__":
    O=[]; known=[]
    for part,L in(("learned",P),("new",NEW)):
        for i,(nm,v,f,stop,start) in enumerate(L):
            r=np.random.default_rng(i); names=v.split(); far=[start(r,10**8) for _ in range(20)]; o=dict(what=nm)
            for how,runs in ((("from 12 runs",[trace(f,stop,start(r,60)) for _ in range(12)]),) if part=="learned" else (("recognised from 2 runs",[trace(f,stop,start(r,60)) for _ in range(2)]),("learned from the same 2 runs",None),("learned from 12 runs",[trace(f,stop,start(r,60)) for _ in range(12)]))):
                runs=runs or two; two=runs; t=time.process_time(); p=recognise(runs,names,known) if "recog" in how else learn(runs,names); t=time.process_time()-t; ok=sum(p is not None and p.run(x)==trace(f,stop,x)[-1] for x in far); o[how]=dict(said=str(p),far=ok,cpu=t); print(f"{nm[:42]:42s} {how:28s} right on {ok} of 20 far larger {t:5.1f} s | {p} {'('+p.how+')' if p and p.how!='learned' else ''}",flush=True)
                if part=="learned" and p: known.append(p)
            O.append(o)
    json.dump(O,open(sys.argv[1],"w"),indent=0)
