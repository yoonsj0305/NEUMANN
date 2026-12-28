"""one-variable reading: how often is a hard curve read exactly in ten seconds?"""
from core import *
r=np.random.default_rng(0); T=np.sort(r.uniform(1,40,480)); H=np.sort(r.uniform(2,12,480)); C=[("T",T,np.tanh(.4*(T-20))/(1+.0005*(T-35)**4)),("pH",H,np.exp(-np.abs(H-7))*np.sin((H-2)*np.pi/10)**2),("ratk",T,(.035*(T-5)*(1-np.exp(.21*(T-44))))**2)]
OPS_="sq cube sqrt exp log sin cos tanh abs inv".split(); S=float(sys.argv[1])
for n,x,y in C:
    x=x/np.sqrt(np.mean(x*x)); y=y/y.std(); o=[]
    for s in range(6):
        q=np.random.default_rng(s).permutation(480); z=y+1e-4*np.random.default_rng(s).normal(size=480)*float(sys.argv[2]); a,b=q[:240],q[240:]; F,k=search(x[a][:,None],z[a],x[b][:,None],z[b],OPS_,S,seed=s,maxl=26,parts=[] if len(sys.argv)<4 else open(sys.argv[3]).read().splitlines()); o.append(min(f["v"] for f in F))
    print(n,"sec",S,[f"{v:.0e}" for v in o],flush=True)
