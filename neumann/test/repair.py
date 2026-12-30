"""A law found in a narrow place is met by rows from a wider one: is it corrected, and is it still used where it holds?  python3 test/repair.py out.json"""
import sys,os,json; T_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[T_+"/..",T_]
from neumann import *; O=[]
C=[("push","m v",[(1,5),(.005,.05)],[(1,5),(.1,.9)],lambda m,v:m*v/np.sqrt(1-v*v)),("swing","L A",[(.5,3),(.02,.15)],[(.5,3),(.1,2.)],lambda L,A:2.006*np.sqrt(L)*(1+A*A/16+11*A**4/3072)),("gas","n V",[(.1,1),(30,60)],[(.5,2),(.3,3)],lambda n,V:24.8*n/(V-.04*n)),("drag","r v",[(1,3),(.001,.02)],[(1,3),(.1,8)],lambda r,v:6*r*v*(1+.15*(r*v)**.687)),("light","I d",[(1,9),(5,20)],[(1,9),(.05,3)],lambda I,d:I/(d*d+.01)),("spring","k x",[(2,9),(.01,.1)],[(2,9),(.1,3)],lambda k,x:k*np.sinh(x))]
def rows(R,f,s,n=1500,sc=.01): r=np.random.default_rng(s); X=np.stack([r.uniform(a,b,n) for a,b in R],1); Y=f(*X.T); return X,Y+sc*np.std(Y)*r.normal(size=n),Y
for i,(nm,v,A,B,f) in enumerate(C):
    n=Neumann(""); X,Y,_=rows(A,f,i); a=n.see(X,Y,v.split(),frm=nm+", narrow"); X,Y,T=rows(B,f,50+i); b=n.see(X,Y,v.split(),frm=nm+", wide"); L=[l for D in n.store.laws.values() for l in D]; few=rows(B,f,90+i,30); c=n.see(few[0],few[1],v.split(),frm=nm+", few rows",keep=False); Xt,_,Yt=rows(B,f,130+i)
    o=dict(what=nm,narrow=a.text,wide=b.text,wide_law=bool(b.law),miss_wide=float(nmse(b(Xt),Yt)),noted=[h for h in b.how if "only there" in h or "contradicts" in h],few=c.text[:100],miss_few=float(nmse(c(Xt),Yt)),old_law_there=float(nmse(a.ask(Xt),Yt)) if a.law else None); O.append(o); print(o,flush=True)
json.dump(O,open(sys.argv[1],"w"),indent=0)
