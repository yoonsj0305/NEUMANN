import sys; sys.path.insert(0,'/home/claude/neumann/stage3/neural')
from net import *
kind,cpu,out=sys.argv[1],float(sys.argv[2]),sys.argv[3]; whole=kind=='whole'; M=15 if whole else 7
set_lib([]); p=init(0,M); p,c,n,l=train(p,cpu,11 if whole else 7,int(whole),3 if not whole else 2,7,M,log=1000); pickle.dump({'p':jax.tree.map(np.asarray,p),'cpu':c,'steps':n,'loss':l},open(out,'wb')); print('done',c,n,l,flush=True)
