"""Twenty more laws of physics and engineering, chosen after the program was fixed and not looked at before. Textbook forms, tables of ours. python3 laws2.py <neumann|p1|operon> <seconds> <seed> <lane> <of>"""
import sys,os; H0=os.path.dirname(os.path.abspath(__file__)); M=sys.argv[1] if __name__=="__main__" else ""
if M=="p1": sys.path=[H0+"/../discovery"]+[p for p in sys.path if p not in("",H0)]
from core import *; s,c,q,e,l,pi=np.sin,np.cos,np.sqrt,np.exp,np.log,np.pi
LAWS=[("open channel flow (Manning)","n A P S",[(.01,.05),(1,20),(3,15),(.001,.02)],lambda n,A,P,S:A/n*(A/P)**(2/3)*q(S)/100),
("pressure lost in a pipe","f L D rho v",[(.01,.05),(10,100),(.1,.5),(800,1200),(.5,4)],lambda f,L,D,r,v:f*L/D*r*v*v/2/1e4),
("buckling of a column","E d L",[(50,210),(.02,.1),(1,4)],lambda E,d,L:pi**3*E*d**4/(64*L*L)*1e6),
("vapour pressure (Antoine)","A B C T",[(7,9),(1300,1800),(200,240),(10,110)],lambda A,B,C,T:10**(A-B/(C+T))/100),
("flow through a venturi","d1 d2 dp rho",[(.1,.2),(.03,.08),(1e3,5e4),(800,1200)],lambda a,b,p,r:pi/4*b*b*q(2*p/(r*(1-(b/a)**4)))*1e3),
("settling sphere (Stokes)","d rp rf mu",[(1,5),(1500,4000),(800,1200),(.5,3)],lambda d,a,b,m:(a-b)*9.81*d*d/(18*m)/1e3),
("cell voltage (Nernst)","E0 T n co cr",[(.2,1.5),(280,360),(1,3),(.01,2),(.01,2)],lambda E,T,n,a,b:E-8.314*T/(n*96.485)*l(b/a)/10),
("electrode current (Butler-Volmer)","i0 a eta T",[(.1,2),(.3,.7),(-.1,.1),(280,360)],lambda i,a,h,T:i*(e(a*11604*h/T)-e(-(1-a)*11604*h/T))),
("real gas (van der Waals)","n T V a b",[(1,3),(250,500),(5,20),(1,6),(.03,.1)],lambda n,T,V,a,b:n*.08206*T/(V-n*b)-a*n*n/V**2),
("black body, one colour","T lam",[(1500,6000),(.4,3)],lambda T,L:1/(L**5*(e(14388/(L*T))-1))),
("scattered photon (Compton)","lam th",[(.01,.2),(.1,3.1)],lambda L,t:L+.02426*(1-c(t))),
("rocket","ve m0 mf g t",[(2,4.5),(50,100),(5,30),(0,.01),(50,300)],lambda v,a,b,g,t:v*l(a/b)-g*t),
("impedance of a series circuit","R L C w",[(1,20),(.5,5),(.05,.5),(.5,5)],lambda R,L,C,w:q(R*R+(w*L-1/(w*C))**2)),
("enzyme with two inhibitors' effects","V S K I Ki Ks",[(1,5),(.1,10),(.5,3),(0,5),(.5,3),(2,10)],lambda V,S,K,I,a,b:V*S/(K*(1+I/a)+S*(1+I/b))),
("beam under its load","w L E b h",[(1,10),(2,8),(100,210),(.1,.3),(.2,.6)],lambda w,L,E,b,h:5*w*L**4/(384*E*b*h**3/12)/10),
("friction in turbulent flow (Haaland)","Re k",[(1e4,1e6),(1e-4,.03)],lambda R,k:100/(-1.8*np.log10((k/3.7)**1.11+6.9/R))**2),
("energy of a fast particle","p m c",[(1,5),(1,5),(1,3)],lambda p,m,C:q(p*p*C*C+m*m*C**4)),
("screening length (Debye)","eps T n z",[(1,80),(250,400),(.1,10),(1,3)],lambda a,T,n,z:q(a*T/(n*z*z))/10),
("heat through a finned wall","h k P A L",[(5,100),(20,200),(.1,.5),(.001,.01),(.02,.2)],lambda h,k,P,A,L:q(h*P*k*A)*np.tanh(q(h*P/(k*A))*L)),
("orbit speed (vis-viva)","mu r a",[(1,5),(1,3),(2,6)],lambda m,r,a:q(m*(2/r-1/a)))]
def draw(i,seed,n): r=np.random.default_rng(1000*seed+i); nm,v,R,f=LAWS[i]; X=np.stack([r.uniform(a,b,n) for a,b in R],1); return X,f(*X.T)
if __name__=="__main__":
    sec,seed,lane,of=float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
    for i,(nm,v,R,f) in enumerate(LAWS):
        F=f"{H0}/run/law2_{M}_{int(sec)}_{seed}_{i}.json"
        if i%of!=lane or os.path.exists(F): continue
        X,Y=draw(i,seed,2000); XT,YT=draw(i,seed+500,2000); vs=None
        if M=="operon": from operon import run; P,tx,cp=run(X,Y,sec,seed)
        else: from neumann import solve; z=solve(X,Y,v.split(),sec=sec,seed=seed,log=lambda t:None); P,tx,cp=z["predict"],z["text"],z["cpu"]; vs=z.get("variables")
        a=nmse(P(XT),YT); json.dump(dict(law=nm,i=i,method=M,test=a,cpu=cp,text=tx,variables=vs),open(F,"w")); print(f"{M:8s} {nm:38s} unseen {a:.1e} cpu {cp:.0f}  {vs}  {tx[:110]}",flush=True)
