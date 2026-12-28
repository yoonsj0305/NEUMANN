"""Known physics turned round: the usual law solved for another of its quantities, as LLM-SRBench's LSR-Transform does. These are OURS, made the same way because the official set is behind a form; not the official problems.
python3 laws.py <method: neumann|exact|operon> <seconds> <seed> <lane> <of>"""
from core import *; import numpy as np
s,c,q,e,l=np.sin,np.cos,np.sqrt,np.exp,np.log
LAWS=[("speed from moving mass","c m0 m",[(1,5),(1,2),(3,6)],lambda C,a,m:C*q(1-(a/m)**2)),("Snell, first index","n2 t2 t1",[(1,5),(.2,1.4),(.2,1.4)],lambda n,b,a:n*s(b)/s(a)),("image distance","n f d",[(1,3),(1,2),(3,6)],lambda n,f,d:n*f*d/(d-f)),("third side","a b t",[(1,5),(1,5),(.3,3)],lambda a,b,t:q(a*a+b*b-2*a*b*c(t))),
("distance from force","G m1 m2 F",[(1,5)]*4,lambda G,a,b,F:q(G*a*b/F)),("start radius from work","G m1 m2 r2 E",[(1,2),(1,2),(1,2),(1,2),(.05,.25)],lambda G,a,b,r,E:1/(1/r-E/(G*a*b))),("amplitude of a driven oscillator","E m w w0",[(1,5)]*4,lambda E,m,w,v:q(4*E/(m*(w*w+v*v)))),("temperature of an atmosphere","m g x n0 n",[(1,5),(1,5),(1,5),(4,8),(1,3)],lambda m,g,x,a,b:m*g*x/l(a/b)),
("velocity in the other frame","w v c",[(3,5),(1,2),(6,10)],lambda w,v,C:(w-v)/(1-v*w/C**2)),("speed from momentum","p m c",[(1,5)]*3,lambda p,m,C:p*C/q(p*p+m*m*C*C)),("source brightness from a grating","I d n",[(1,5),(.5,2),(1.2,1.5)],lambda I,d,n:I*s(d/2)**2/s(n*d/2)**2),("field from the Lorentz force","F q E v t",[(5,9),(1,2),(1,2),(1,5),(.3,1.4)],lambda F,Q,E,v,t:(F/Q-E)/(v*s(t))),
("polarizability","eps n",[(1.5,5),(1,5)],lambda a,n:3*(a-1)/(n*(a+2))),("temperature from an oscillator's energy","h w E",[(1,3),(1,3),(1,5)],lambda h,w,E:h*w/l(1+h*w/E)),("magnetization","n m B T",[(1,5),(1,3),(1,3),(1,5)],lambda n,m,B,T:n*m*np.tanh(m*B/T)),("Fermi occupation","E mu T",[(1,5),(1,5),(1,3)],lambda E,m,T:1/(e((E-m)/T)+1)),
("place on a bell curve","th sg f",[(1,3),(1,2),(.02,.15)],lambda t,g,f:t+g*q(-2*l(f*g*q(2*np.pi)))),("two waves together","a b d",[(1,5),(1,5),(0,3)],lambda a,b,d:a+b+2*q(a*b)*c(d)),("frequency of a moving source","w v c t",[(1,5),(1,2),(3,6),(0,3)],lambda w,v,C,t:w*(1+v/C*c(t))/q(1-(v/C)**2)),("diode voltage","I I0 n T",[(1,5),(.1,1),(1,2),(1,3)],lambda I,a,n,T:n*T*l(1+I/a)),
("lens power","n R1 R2 d",[(1.3,2),(1,5),(1,5),(.1,.5)],lambda n,a,b,d:(n-1)*(1/a-1/b+(n-1)*d/(n*a*b))),("reduced frequency with damping","k m g",[(5,9),(1,3),(.2,2)],lambda k,m,g:q(k/m-(g/(2*m))**2)),("charge left on a leaky capacitor","V C R t",[(1,5),(1,3),(1,3),(.5,5)],lambda V,C,R,t:V*C*e(-t/(R*C))),("work of a changing volume","P1 V1 V2 g",[(1,5),(1,2),(2.5,5),(1.2,1.8)],lambda P,a,b,g:P*a*(1-(a/b)**(g-1))/(g-1))]
def draw(i,seed,n,wide=1.):
    r=np.random.default_rng(1000*seed+i); nm,v,R,f=LAWS[i]; X=np.stack([r.uniform(a,b,n) for a,b in R],1); return X,f(*X.T)
if __name__=="__main__":
    M,sec,seed,lane,of=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
    for i,(nm,v,R,f) in enumerate(LAWS):
        F=f"run/law_{M}_{int(sec)}_{seed}_{i}.json"
        if i%of!=lane or os.path.exists(F): continue
        X,Y=draw(i,seed,2000); XT,YT=draw(i,seed+500,2000)
        if M=="operon": from operon import run; P,tx,cp=run(X,Y,sec,seed)
        else: from neumann import solve; z=solve(X,Y,v.split(),sec=sec,seed=seed,use_net=M=="neumann",log=lambda t:None); P,tx,cp=z["predict"],z["text"],z["cpu"]
        a=nmse(P(XT),YT); json.dump(dict(law=nm,i=i,method=M,test=a,cpu=cp,text=tx),open(F,"w")); print(f"{M:8s} {nm:40s} unseen {a:.1e} cpu {cp:.0f}  {tx[:140]}",flush=True)
