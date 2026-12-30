"""Does what happens between problems help with later ones? Curves that no formula says (Bessel, Lambert, Airy, error function, elliptic, sine integral) are met plainly, once each; later they stand inside other relations, and are asked for where they were not seen.
python3 test/idle.py out.json        four lives: fresh; met them, not slept; met them and slept; asked first, met them later, then slept"""
import sys,os,json,time; T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
import numpy as np; from scipy.special import j0,erf,ellipk,lambertw,sici,airy; W=lambda x:lambertw(x).real; K=lambda k:ellipk(k*k); Ai=lambda x:airy(x)[0]; Si=lambda x:sici(x)[0]
MET=[("drum","a r",[(1,3),(.3,7)],lambda a,r:a*j0(r)),("smear","a x",[(1,3),(.05,2.2)],lambda a,x:a*erf(x)),("delay","a x",[(1,3),(.2,6)],lambda a,x:a*W(x)),("wall","a z",[(1,3),(-6,2)],lambda a,z:a*Ai(z)),("swing","a k",[(1,3),(.05,.9)],lambda a,k:a*K(k)),("ringing","a x",[(1,3),(.2,7)],lambda a,x:a*Si(x))]
ASK=[("two drums","p q r s",[(1,3),(1,3),(.5,3),(.5,6)],lambda p,q,r,s:np.sqrt(p*p+q*q+2*p*q*j0(r*s))),
("share that is smeared","p u v",[(1,4),(.2,.9),(.1,2)],lambda p,u,v:p*(1-u*erf(v))/(1+u*erf(v))),
("delay in a circuit","v r x y",[(1,4),(.5,2),(.5,4),(.5,8)],lambda v,r,x,y:v/(r+W(x*y))),
("wall behind a wall","a b z",[(1,3),(.5,2),(-9,1)],lambda a,b,z:a/(b+Ai(z))),
("swing with a load","m k l",[(1,3),(.1,.95),(.5,2)],lambda m,k,l:np.sqrt(m*m+l*K(k))),
("ringing pair","a b x y",[(1,3),(1,3),(1,5),(1,5)],lambda a,b,x,y:(a+b*Si(x*y))/(b+a*Si(x*y))),
("drum far out","a b r",[(1,3),(2,4),(8,40)],lambda a,b,r:a*a/(b+j0(r))),
("delay far out","a b x",[(1,3),(1,3),(10,50)],lambda a,b,x:np.sqrt(a*a+b*b*W(x)))]
def rows(R,f,seed,n=1500): r=np.random.default_rng(seed); X=np.stack([r.uniform(a,b,n) for a,b in R],1); return X,f(*X.T)
def look(n,L,seed,keep=True,sec=20.):
    o=[]
    for i,(nm,v,R,f) in enumerate(L):
        X,Y=rows(R,f,seed+i); U,V=rows(R,f,seed+500+i); t=time.process_time(); a=n.see(X,Y,v.split(),frm=nm,keep=keep,sec=sec); p=a(U); o.append(dict(what=nm,law=bool(a.law),miss=float(np.mean((p-V)**2)/np.var(V)),cpu=time.process_time()-t,text=a.text[:160])); print("   ",nm,"law" if a.law else "look",f"{o[-1]['miss']:.0e} {o[-1]['cpu']:.1f} s",a.text[:110],flush=True)
    return o
if __name__=="__main__":
    from neumann import Neumann; O={}; S=lambda o:(sum(z["law"] and z["miss"]<1e-10 for z in o),round(sum(z["cpu"] for z in o),1))
    print("fresh"); O["fresh"]=look(Neumann(""),ASK,40,False)
    n=Neumann(""); print("met"); O["met"]=look(n,MET,10); print("asked, not slept"); O["awake"]=look(n,ASK,40,False)
    n=Neumann(""); look(n,MET,10); t=time.process_time(); new,done=n.sleep(); O["asleep"]=time.process_time()-t; print("slept",round(O["asleep"],1),"s"); [print("    new:",z) for z in new]; O["slept"]=look(n,ASK,40,False)
    n=Neumann(""); print("asked first"); O["first"]=look(n,ASK,40); look(n,MET,10); t=time.process_time(); new,done=n.sleep(); O["asleep2"]=time.process_time()-t; O["understood in sleep"]=[(q,a.text[:150],a.miss) for q,a in done]; [print("    in sleep:",q,"=",a.text[:110],f"{a.miss:.0e}") for q,a in done]
    json.dump(O,open(sys.argv[1],"w"),indent=0); print({k:S(O[k]) for k in("fresh","met","awake","slept","first")},"slept",round(O["asleep"]),round(O["asleep2"]),"s; understood in sleep",len(done))
