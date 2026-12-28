"""Rate laws from biology and engineering that were not looked at while the method was made. Published forms, numbers of ours, tables made from the formula. python3 rates.py <i> <neumann|exact|operon> <seconds> <seed>"""
from core import *
e,l=np.exp,np.log
RATES=[("microbial growth: Haldane, Ratkowsky, cardinal pH, oxygen","S T pH O2",[(.1,20),(12,38),(4.6,8.8),(.1,8)],[(.1,30),(8,41),(4.3,9.2),(.05,12)],lambda S,T,p,O:.9*S/(.8+S+S*S/12)*(.035*(T-5)*(1-e(.21*(T-44))))**2*(p-4)*(p-9.5)/((p-4)*(p-9.5)-(p-7)**2)*O/(.6+O)),
("photosynthesis: Steele light, warm limit, CO2, dry air","I T C D",[(50,1500),(5,35),(100,900),(.2,3)],[(20,2200),(2,40),(60,1300),(.1,4)],lambda I,T,C,D:28*(I/600)*e(1-I/600)*e(.07*(T-20))/(1+e(.3*(T-36)))*C/(270+C)/(1+D/1.6)),
("metal under load: Johnson-Cook","strain rate T",[(.01,.5),(.01,1000),(300,700)],[(.005,.8),(.001,3000),(295,800)],lambda s,r,T:(324+114*s**.42)*(1+.015*l(r))*(1-((T-293)/(925-293))**1.34)/100),
("film deposition: Arrhenius, two gases on one surface","T p q",[(600,1000),(.1,5),(.1,5)],[(550,1100),(.05,8),(.05,8)],lambda T,p,q:4e4*e(-7200/T)*p/(1+.7*p)*q**.5/(1+1.3*q**.5)**2)]
def draw(i,n,seed,wide=False): r=np.random.default_rng(seed*100+i); nm,v,A,B,f=RATES[i]; X=np.stack([r.uniform(a,b,n) for a,b in(B if wide else A)],1); return X,f(*X.T)
if __name__=="__main__":
    i,M,sec,seed=int(sys.argv[1]),sys.argv[2],float(sys.argv[3]),int(sys.argv[4]); nm,v=RATES[i][:2]; X,Y=draw(i,7500,seed)
    if M=="operon": from operon import run; P,tx,cp=run(X,Y,sec,seed); by=""
    else: from neumann import solve; z=solve(X,Y,v.split(),sec=sec,seed=seed,use_net=M=="neumann",log=lambda t:print(t,flush=True)); P,tx,cp,by=z["predict"],z["text"],z["cpu"],z["by"]
    a,b=[nmse(P(q[0]),q[1]) for q in(draw(i,3000,seed+50),draw(i,3000,seed+60,True))]; json.dump(dict(rate=nm,i=i,method=M,id=a,ood=b,cpu=cp,by=by,text=tx),open(f"run/rate_{M}_{i}_{seed}.json","w")); print(f"{M} {nm}: ID {a:.1e} OOD {b:.1e} cpu {cp:.0f} {by}\n   {tx[:300]}",flush=True)
