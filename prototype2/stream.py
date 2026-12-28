"""Does what was learned help the next problem? Ten rate laws from biology and engineering, one after another. Several share a shape (a warm limit, a best acidity, a saturation), never the same numbers or names. The forms are published ones, put together and turned into tables by us.
python3 stream.py <memory 0|1> <seconds each> <seed>"""
from core import *; from memory import Memory; from neumann import solve
e,l=np.exp,np.log; tm=lambda T,k,o,c,d:np.tanh(k*(T-o))/(1+c*(T-d)**4); ph=lambda p,b,a,z:e(-np.abs(p-b))*np.sin((p-a)*np.pi/(z-a))**2; cpm=lambda p,a,o,z:(p-a)*(p-z)/((p-a)*(p-z)-(p-o)**2); hot=lambda T,k,r,o:e(k*(T-20))/(1+e(r*(T-o)))
S=[("sugar uptake","S T",[(.1,9),(3,40)],lambda S,T:2*S/(1.2+S)*tm(T,.3,1,4e-4,31)),
("enzyme by acidity","E p",[(.1,4),(3,10)],lambda E,p:3*E*ph(p,6.4,2.4,10.8)),
("bacteria","B S T p",[(1,5),(.2,8),(2,42),(2.6,10.4)],lambda B,S,T,p:.7*B*S/(.9+S)*tm(T,.25,.5,3e-4,34)*ph(p,6.8,2.,11.2)),
("yeast with alcohol","S A T",[(.2,20),(0.1,8),(4,38)],lambda S,A,T:S/(1.5+S+S*S/25)*(1-A/10)**1.4*tm(T,.28,2,5e-4,30)),
("algae","I T p",[(40,1400),(4,40),(4.,10.5)],lambda I,T,p:I/500*e(1-I/500)*tm(T,.22,1.5,3.5e-4,29)*ph(p,7.6,3.2,11.5)),
("soil breath","T W O",[(2,44),(.05,.6),(.5,20)],lambda T,W,O:hot(T,.08,.35,37)*W/(.12+W)*O/(3+O)),
("leaf","I T C",[(30,1600),(4,44),(80,900)],lambda I,T,C:I/(300+I)*hot(T,.06,.32,38)*C/(210+C)),
("milk souring","B T p",[(.5,6),(5,44),(4.2,8.6)],lambda B,T,p:1.4*B*hot(T,.09,.4,39)*cpm(p,3.8,6.3,9.1)),
("waste water","S O T p",[(1,60),(.1,6),(6,43),(5.2,9.4)],lambda S,O,T,p:S/(12+S)*O/(.5+O)*hot(T,.07,.38,36)*cpm(p,4.7,7.3,9.9)),
("fermenter","S A T p",[(.3,30),(.1,7),(5,43),(3.6,8.8)],lambda S,A,T,p:S/(2+S+S*S/40)*(1-A/9)**1.6*tm(T,.26,1,4.5e-4,33)*ph(p,5.8,2.6,9.6))]
def draw(i,n,seed,wide=0): r=np.random.default_rng(seed*100+i); nm,v,R,f=S[i]; X=np.stack([r.uniform(a-(b-a)*0,b+(b-a)*wide,n) for a,b in R],1); return X,f(*X.T)
if __name__=="__main__":
    M,sec,seed=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); order=list(np.random.default_rng(seed).permutation(len(S))) if seed else list(range(len(S))); mem=Memory(); R=[]
    for i in order:
        X,Y=draw(i,3000,seed+1); X2,Y2=draw(i,3000,seed+50); 
        if not M: mem=Memory()
        k=len(mem.curves); z=solve(X,Y,S[i][1].split(),mem=mem,sec=sec,seed=seed+1,name=S[i][0],log=(lambda t:print(t,flush=True)) if os.environ.get("V") else (lambda t:None)); a=nmse(z["predict"](X2),Y2); R.append(dict(problem=S[i][0],memory=M,test=a,cpu=z["cpu"],by=z["by"],known=k,learned=z.get("learned"),text=z["text"])); print(f"{'memory' if M else 'alone ':7s} {S[i][0]:20s} known shapes {k:3d}  unseen {a:.1e}  cpu {z['cpu']:.0f}  {z['by']}  new {z.get('learned',(0,[]))[0]}, used again {len(z.get('learned',(0,[]))[1])}",flush=True)
    json.dump(R,open(f"run/stream_{M}_{int(sec)}_{seed}.json","w"))
