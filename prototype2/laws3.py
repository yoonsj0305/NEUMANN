"""Twelve more, chosen after version 2.1 was fixed. python3 laws3.py <neumann|p1|operon> <seconds> <seed> <lane> <of>"""
import sys,os; H0=os.path.dirname(os.path.abspath(__file__)); M=sys.argv[1] if __name__=="__main__" else ""
if M=="p1": sys.path=[H0+"/../discovery"]+[p for p in sys.path if p not in("",H0)]+[H0]
from core import *; s,c,q,e,l,pi=np.sin,np.cos,np.sqrt,np.exp,np.log,np.pi
LAWS=[("flow between two pipes","dp mu L R r",[(1,10),(.5,3),(1,10),(2,4),(.3,1.5)],lambda p,m,L,R,r:pi*p/(8*m*L)*(R**4-r**4-(R*R-r*r)**2/l(R/r))),
("temperature of a planet","S a eps",[(100,3000),(.05,.8),(.4,1)],lambda S,a,E:(S*(1-a)/(4*5.67e-8*E))**.25/100),
("cooling of a small body","T0 Ta h A t m cp",[(300,500),(250,290),(5,50),(.1,1),(10,500),(.5,3),(400,1000)],lambda a,b,h,A,t,m,C:(b+(a-b)*e(-h*A*t/(m*C)))/100),
("two gases on one surface","q K1 p1 K2 p2",[(1,5),(.2,3),(.1,5),(.2,3),(.1,5)],lambda Q,a,p,b,r:Q*a*p/(1+a*p+b*r)),
("driven damped swing","F m w0 w g",[(1,5),(1,3),(1,3),(.3,4),(.2,1.5)],lambda F,m,a,w,g:F/m/q((a*a-w*w)**2+(g*w)**2)),
("kinetic energy near light speed","m v c",[(1,5),(.2,2.8),(3,5)],lambda m,v,C:m*C*C*(1/q(1-(v/C)**2)-1)),
("field on the axis of a loop","I R z",[(1,10),(.5,3),(.1,5)],lambda I,R,z:I*R*R/(2*(R*R+z*z)**1.5)),
("largest stress (Mohr)","sx sy t",[(1,10),(1,10),(.5,8)],lambda a,b,t:(a+b)/2+q(((a-b)/2)**2+t*t)),
("gas leaving a nozzle","g R T pr",[(1.1,1.67),(180,500),(300,1500),(.05,.9)],lambda g,R,T,p:q(2*g*R*T/(g-1)*(1-p**((g-1)/g)))/1e3),
("solar cell","IL I0 V n T",[(3,9),(.001,.05),(.1,.6),(1,2),(280,350)],lambda a,b,V,n,T:a-b*(e(V*11604/(n*T*8))-1)),
("falling body at its limit","g d rp rf Cd",[(2,12),(.1,2),(1500,8000),(1,1200),(.3,1.2)],lambda g,d,a,b,C:q(4*g*d*(a-b)/(3*C*b))/10),
("drug given steadily","R CL V t",[(1,10),(.5,5),(5,40),(.5,24)],lambda R,C,V,t:R/C*(1-e(-C*t/V)))]
if __name__=="__main__":
    import laws2; laws2.LAWS=LAWS; draw=laws2.draw; sec,seed,lane,of=float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); tag=os.environ.get("TAG","")
    for i,(nm,v,R,f) in enumerate(LAWS):
        F=f"{H0}/run/law3_{M}{tag}_{int(sec)}_{seed}_{i}.json"
        if i%of!=lane or os.path.exists(F): continue
        X,Y=draw(i,seed,2000); XT,YT=draw(i,seed+500,2000); vs=None
        if M=="operon": from operon import run; P,tx,cp=run(X,Y,sec,seed)
        else: from neumann import solve; z=solve(X,Y,v.split(),sec=sec,seed=seed,log=lambda t:None); P,tx,cp=z["predict"],z["text"],z["cpu"]; vs=z.get("variables")
        a=nmse(P(XT),YT); json.dump(dict(law=nm,i=i,method=M+tag,test=a,cpu=cp,text=tx,variables=vs),open(F,"w")); print(f"{M:8s} {nm:38s} unseen {a:.1e} cpu {cp:.0f}  {vs}  {tx[:110]}",flush=True)
