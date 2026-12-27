import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from sense import *
set_lib([]); p=init(0); p,c,n,l=train(p,float(sys.argv[1]),3,log=1000); pickle.dump({'p':[np.asarray(a) for a in p],'cpu':c,'steps':n,'loss':l},open(sys.argv[2],'wb')); x,y=lessons(4242,20000,2,7); s=np.asarray(fwd(p,x)); o=np.argsort(s); r=np.empty(len(s)); r[o]=np.arange(len(s)); a=(r[y>0].mean()-(y>0).sum()/2)/(y==0).sum(); print('cpu',round(c),'steps',n,'loss',round(l,4),'AUC',round(a,4),'positives',y.mean())
# C and JAX agree
load(p); rng=np.random.RandomState(0); 
